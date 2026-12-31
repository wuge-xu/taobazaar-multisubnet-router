"""Unit tests for constant-product dTAO AMM math and multi-subnet routing."""

from __future__ import annotations

import pytest

from taobazaar.amm_router import COMMODITY_CATALOG, quote_tao_to_alpha, route_budget


def _sample_subnets() -> list[dict]:
    reserves = {
        64: (180_000.0, 3_200_000.0, 5_000_000.0, 0.20),
        4: (130_000.0, 2_700_000.0, 2_500_000.0, 0.14),
        8: (93_000.0, 2_500_000.0, 1_600_000.0, 0.11),
        44: (56_000.0, 2_300_000.0, 2_500_000.0, 0.08),
        13: (15_400.0, 4_600_000.0, 900_000.0, 0.05),
        1: (19_800.0, 4_000_000.0, 800_000.0, 0.06),
        114: (10_000.0, 650_000.0, 400_000.0, 0.04),
        80: (5_300.0, 500_000.0, 250_000.0, 0.03),
    }
    out = []
    for nid, (tao_in, alpha_in, vol, em) in reserves.items():
        meta = COMMODITY_CATALOG[nid]
        out.append(
            {
                "netuid": nid,
                "subnet_name": meta["fallback_name"],
                "token_symbol": "α",
                "vertical": meta["vertical"],
                "tao_in": tao_in,
                "alpha_in": alpha_in,
                "subnet_volume_tao": vol,
                "emission_tao_per_block": em,
                "capacity": {"active_neurons": 240, "total_neurons": 256, "active_miners_with_axon": 12},
            }
        )
    return out


def test_constant_product_amm_invariants() -> None:
    tao_in, alpha_in = 10_000.0, 200_000.0
    q_small = quote_tao_to_alpha(tao_in, alpha_in, 10.0)
    q_large = quote_tao_to_alpha(tao_in, alpha_in, 1_000.0)
    assert q_small.alpha_received > 0
    assert q_large.slippage_bps > q_small.slippage_bps
    assert q_large.effective_price_tao > q_small.effective_price_tao > q_small.spot_price_tao
    # Constant product k = tao_in * alpha_in preserved
    k_before = tao_in * alpha_in
    k_after = (tao_in + q_large.tao_spent) * (alpha_in - q_large.alpha_received)
    assert k_after == pytest.approx(k_before, rel=1e-5)


def test_route_budget_conserves_tao_and_uses_multiple_subnets() -> None:
    subnets = _sample_subnets()
    plan = route_budget(subnets, budget_tao=100.0, strategy_key="balanced_ai_stack")
    assert plan["subnets_utilized"] >= 5
    assert len(plan["distinct_verticals"]) >= 5
    total_allocated = sum(r["tao_allocated"] for r in plan["routes"])
    assert total_allocated == pytest.approx(100.0, abs=1e-5)
    assert plan["weighted_avg_slippage_bps"] >= 0.0


def test_different_strategies_shift_allocations() -> None:
    subnets = _sample_subnets()
    agent_plan = route_budget(subnets, budget_tao=50.0, strategy_key="agent_pipeline")
    frontier_plan = route_budget(subnets, budget_tao=50.0, strategy_key="embodied_quant_frontier")
    agent_ids = {r["netuid"] for r in agent_plan["routes"]}
    frontier_ids = {r["netuid"] for r in frontier_plan["routes"]}
    assert 114 in agent_ids
    assert 80 in frontier_ids
    assert agent_ids != frontier_ids


def test_tiny_swaps_keep_precision_and_only_count_funded_pools() -> None:
    # In this model the exact slippage is delta_tao / tao_in in relative units.
    q = quote_tao_to_alpha(1e8, 1e9, 0.000001)
    assert q.slippage_bps == 0.0
    assert q.alpha_received == pytest.approx(0.000010)
    for micros in (1, 2, 5, 10, 31, 56, 91, 147, 190007):
        plan = route_budget(_sample_subnets(), micros / 1e6)
        rows = plan["routes"]
        assert all(row["tao_allocated"] > 0 for row in rows)
        assert sum(round(row["tao_allocated"] * 1e6) for row in rows) == micros
        assert 1 <= plan["subnets_utilized"] <= min(micros, len(_sample_subnets()))


@pytest.mark.parametrize("amount", [float("nan"), float("inf"), -1.0, 0.0, 0.00000001])
def test_unrepresentable_budget_has_a_clear_error(amount: float) -> None:
    with pytest.raises(ValueError, match="budget"):
        route_budget(_sample_subnets(), amount)
