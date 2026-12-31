"""Constant-product dTAO AMM simulator & multi-subnet commodity portfolio router."""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Any

# Descriptive categories for the eight sampled pools. No service calls are made.
COMMODITY_CATALOG: dict[int, dict[str, str]] = {
    64: {
        "vertical": "Compute",
        "role": "Serverless GPU & LLM Inference Execution (Chutes)",
        "fallback_name": "Chutes",
    },
    4: {
        "vertical": "Compute",
        "role": "Verified Confidential Compute Marketplace (Targon)",
        "fallback_name": "Targon",
    },
    13: {
        "vertical": "Data",
        "role": "Real-Time Social & Web Data Scraping (Data Universe)",
        "fallback_name": "Data Universe",
    },
    1: {
        "vertical": "Reasoning",
        "role": "Multi-Step Prompting & General Intelligence (Apex)",
        "fallback_name": "Apex",
    },
    114: {
        "vertical": "Agents",
        "role": "Autonomous Multi-Agent Orchestration (bitts.io)",
        "fallback_name": "bitts.io",
    },
    8: {
        "vertical": "Quant",
        "role": "Decentralized Financial & Market Signals (Vanta)",
        "fallback_name": "Vanta",
    },
    44: {
        "vertical": "Vision",
        "role": "Computer Vision & Video Intelligence (Score)",
        "fallback_name": "Score",
    },
    80: {
        "vertical": "Robotics",
        "role": "Embodied Robotics & Spatial Control Models (OpenRoboto)",
        "fallback_name": "OpenRoboto",
    },
}

STRATEGIES: dict[str, dict[str, Any]] = {
    "balanced_ai_stack": {
        "label": "Balanced Multi-Subnet AI Stack (All 8 Subnets)",
        "description": "Allocates across Compute, Data, Reasoning, Agents, Quant, Vision, and Robotics while penalizing AMM slippage.",
        "vertical_weights": {
            "Compute": 0.28,
            "Data": 0.16,
            "Reasoning": 0.14,
            "Agents": 0.14,
            "Quant": 0.12,
            "Vision": 0.08,
            "Robotics": 0.08,
        },
        "slippage_aversion": 1.0,
    },
    "agent_pipeline": {
        "label": "Autonomous AI Agent Stack (Compute + Data + Agents + Reasoning)",
        "description": "Prioritizes Chutes/Targon compute, Data Universe retrieval, Apex reasoning, and bitts.io agent coordination.",
        "vertical_weights": {
            "Compute": 0.34,
            "Data": 0.24,
            "Agents": 0.22,
            "Reasoning": 0.14,
            "Quant": 0.06,
            "Vision": 0.0,
            "Robotics": 0.0,
        },
        "slippage_aversion": 0.8,
    },
    "low_slippage_yield": {
        "label": "Deep-Liquidity dTAO Yield Allocator",
        "description": "Maximizes pool depth and 24h TAO turnover while keeping per-subnet AMM price impact minimal.",
        "vertical_weights": {
            "Compute": 0.32,
            "Quant": 0.22,
            "Vision": 0.16,
            "Data": 0.10,
            "Reasoning": 0.10,
            "Agents": 0.06,
            "Robotics": 0.04,
        },
        "slippage_aversion": 2.2,
    },
    "embodied_quant_frontier": {
        "label": "Frontier Quant, Vision & Robotics Basket",
        "description": "Focuses on specialized non-LLM digital commodities: Vanta Quant, Score Vision, OpenRoboto, plus Targon compute.",
        "vertical_weights": {
            "Quant": 0.26,
            "Vision": 0.26,
            "Robotics": 0.24,
            "Compute": 0.14,
            "Data": 0.10,
            "Reasoning": 0.0,
            "Agents": 0.0,
        },
        "slippage_aversion": 0.7,
    },
}


@dataclass(frozen=True)
class AmmQuote:
    """Result of simulating a constant-product TAO -> Alpha swap on a subnet dTAO pool."""

    netuid: int
    tao_spent: float
    alpha_received: float
    spot_price_tao: float
    effective_price_tao: float
    slippage_bps: float
    post_trade_price_tao: float


def quote_tao_to_alpha(tao_in: float, alpha_in: float, delta_tao: float) -> AmmQuote:
    """Compute exact constant-product AMM quote (`k = tao_in * alpha_in`, zero protocol fee model)."""
    if not all(isfinite(v) for v in (tao_in, alpha_in, delta_tao)):
        raise ValueError("Reserves and input must be finite")
    if delta_tao < 0:
        raise ValueError("delta_tao must be non-negative")
    if tao_in <= 0 or alpha_in <= 0:
        raise ValueError("Pool reserves must be positive")

    spot = tao_in / alpha_in
    if delta_tao == 0:
        return AmmQuote(
            netuid=0,
            tao_spent=0.0,
            alpha_received=0.0,
            spot_price_tao=round(spot, 9),
            effective_price_tao=round(spot, 9),
            slippage_bps=0.0,
            post_trade_price_tao=round(spot, 9),
        )

    # Avoid subtracting two nearly equal reserves for a small simulated input.
    new_tao = tao_in + delta_tao
    alpha_out = alpha_in * (delta_tao / new_tao)
    eff_price = new_tao / alpha_in
    slippage_bps = (delta_tao / tao_in) * 10_000.0
    post_spot = eff_price * (new_tao / tao_in)
    return AmmQuote(
        netuid=0,
        tao_spent=round(delta_tao, 6),
        alpha_received=round(alpha_out, 6),
        spot_price_tao=round(spot, 9),
        effective_price_tao=round(eff_price, 9),
        slippage_bps=round(max(0.0, slippage_bps), 2),
        post_trade_price_tao=round(post_spot, 9),
    )


def score_subnet_commodity(subnet: dict[str, Any], strategy_key: str) -> float:
    """Score a subnet for commodity utility, pool liquidity, and emission strength."""
    strat = STRATEGIES[strategy_key]
    meta = COMMODITY_CATALOG.get(subnet["netuid"], {"vertical": "Compute"})
    v_weight = strat["vertical_weights"].get(meta["vertical"], 0.0)
    if v_weight <= 0:
        return 0.0

    tao_in = max(float(subnet.get("tao_in", 0.0)), 1.0)
    vol = max(float(subnet.get("subnet_volume_tao", 0.0)), 0.0)
    emission = max(float(subnet.get("emission_tao_per_block", 0.0)), 0.0)
    cap = subnet.get("capacity", {})
    active_neurons = max(int(cap.get("active_neurons", 0)), 1)

    # Smooth log-like liquidity + turnover + capacity factors without distorting scale
    liquidity_score = (tao_in ** 0.35) / 10.0
    turnover_ratio = min(vol / tao_in, 200.0)
    turnover_score = 1.0 + (turnover_ratio ** 0.25) * 0.2
    emission_score = 1.0 + min(emission * 5.0, 2.0)
    capacity_score = 1.0 + min(active_neurons / 256.0, 1.0) * 0.25

    aversion = strat["slippage_aversion"]
    raw = v_weight * (liquidity_score ** aversion) * turnover_score * emission_score * capacity_score
    return round(raw, 6)


def route_budget(
    subnets: list[dict[str, Any]],
    budget_tao: float,
    strategy_key: str = "balanced_ai_stack",
) -> dict[str, Any]:
    """Allocate `budget_tao` across active Bittensor subnets using strategy weights & AMM slippage feedback."""
    if not isfinite(budget_tao * 1_000_000) or budget_tao < 0.000001:
        raise ValueError("budget_tao must be finite and at least one micro-TAO")
    budget_units = round(budget_tao * 1_000_000)
    budget_tao = budget_units / 1_000_000
    if strategy_key not in STRATEGIES:
        raise ValueError(f"Unknown strategy '{strategy_key}'. Choose from {sorted(STRATEGIES)}")

    eligible = [s for s in subnets if float(s.get("tao_in", 0.0)) > 0 and float(s.get("alpha_in", 0.0)) > 0]
    scored = []
    for s in eligible:
        sc = score_subnet_commodity(s, strategy_key)
        if sc > 0:
            scored.append((s, sc))

    if not scored:
        raise ValueError(f"No eligible subnets matched strategy '{strategy_key}'")

    # Iterative slippage-aware & deficit-driven allocation over 100 budget tranches
    steps = 100
    tranche = budget_tao / steps
    counts = {s["netuid"]: 0 for s, _ in scored}
    total_raw = sum(sc for _, sc in scored)
    target_share: dict[int, float] = {s["netuid"]: sc / total_raw for s, sc in scored}
    by_id: dict[int, dict[str, Any]] = {s["netuid"]: s for s, _ in scored}
    aversion = STRATEGIES[strategy_key]["slippage_aversion"]

    for _ in range(steps):
        best_nid = -1
        best_marginal = -1.0
        for nid, s in by_id.items():
            cur_alloc = counts[nid] * tranche
            cur_share = counts[nid] / steps
            q_next = quote_tao_to_alpha(s["tao_in"], s["alpha_in"], cur_alloc + tranche)
            deficit = max(target_share[nid] - cur_share, 0.0) + (target_share[nid] * 0.01)
            slip_penalty = 1.0 + (q_next.slippage_bps / 50.0) * aversion
            marginal = deficit / slip_penalty
            if marginal > best_marginal:
                best_marginal = marginal
                best_nid = nid
        counts[best_nid] += 1

    # Split whole micro-TAO by largest remainder. Resolve ties by NetUID.
    units = {nid: budget_units * count // steps for nid, count in counts.items()}
    remaining = budget_units - sum(units.values())
    ranked = sorted(counts, key=lambda nid: (-(budget_units * counts[nid] % steps), nid))
    for nid in ranked[:remaining]:
        units[nid] += 1
    routes: list[dict[str, Any]] = []
    total_alpha = 0.0
    weighted_slippage_num = 0.0
    for nid in sorted(units):
        if not units[nid]:
            continue
        s = by_id[nid]
        amt = units[nid] / 1_000_000
        q = quote_tao_to_alpha(s["tao_in"], s["alpha_in"], amt)
        meta = COMMODITY_CATALOG.get(nid, {"vertical": "General", "role": s.get("subnet_name", "")})
        total_alpha += q.alpha_received
        weighted_slippage_num += q.slippage_bps * amt
        routes.append(
            {
                "netuid": nid,
                "subnet_name": s.get("subnet_name", f"Subnet {nid}"),
                "token_symbol": s.get("token_symbol", ""),
                "vertical": meta["vertical"],
                "commodity_role": meta["role"],
                "tao_allocated": amt,
                "share_pct": round((amt / budget_tao) * 100.0, 2),
                "alpha_received": q.alpha_received,
                "spot_price_tao": q.spot_price_tao,
                "effective_price_tao": q.effective_price_tao,
                "slippage_bps": q.slippage_bps,
                "pool_tao_in": s["tao_in"],
                "pool_alpha_in": s["alpha_in"],
                "active_neurons": s.get("capacity", {}).get("active_neurons", 0),
                "active_miners_with_axon": s.get("capacity", {}).get("active_miners_with_axon", 0),
            }
        )

    routes.sort(key=lambda r: r["tao_allocated"], reverse=True)
    avg_slippage_bps = round(weighted_slippage_num / budget_tao, 2) if budget_tao > 0 else 0.0
    return {
        "mode": "OFFLINE_CONSTANT_PRODUCT_AMM_SIMULATION",
        "strategy": strategy_key,
        "strategy_label": STRATEGIES[strategy_key]["label"],
        "budget_tao": round(budget_tao, 6),
        "subnets_utilized": len(routes),
        "distinct_verticals": sorted({r["vertical"] for r in routes}),
        "total_alpha_basket": round(total_alpha, 6),
        "weighted_avg_slippage_bps": avg_slippage_bps,
        "routes": routes,
    }
