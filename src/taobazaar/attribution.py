"""Offline slippage-contribution attribution from verified Finney snapshots."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

from taobazaar.amm_router import STRATEGIES, route_budget
from taobazaar.snapshot import load_snapshot, verify_snapshot

ATTRIBUTION_SCHEMA_VERSION = "taobazaar.attribution/v1"


def _require_finite_number(value: Any, name: str, *, strictly_positive: bool = False) -> float:
    """Validate that value is a finite real number (rejecting booleans, NaN, and inf)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    num = float(value)
    if not math.isfinite(num):
        raise ValueError(f"{name} must be finite, got {value!r}")
    if strictly_positive and num <= 0.0:
        raise ValueError(f"{name} must be positive, got {num}")
    if not strictly_positive and num < 0.0:
        raise ValueError(f"{name} must be non-negative, got {num}")
    return num


def _snapshot_metadata(snapshot: dict[str, Any] | None, verification_message: str) -> dict[str, Any]:
    if snapshot is None:
        return {
            "schema_version": None,
            "network": None,
            "captured_at_utc": None,
            "head_block_number": None,
            "canonical_sha256": None,
            "verified": False,
            "verification_message": verification_message or "unverified",
        }
    head_block = snapshot.get("head_block") if isinstance(snapshot.get("head_block"), dict) else {}
    return {
        "schema_version": snapshot.get("schema_version"),
        "network": snapshot.get("network"),
        "captured_at_utc": snapshot.get("captured_at_utc"),
        "head_block_number": head_block.get("block_number"),
        "canonical_sha256": snapshot.get("canonical_sha256"),
        "verified": bool(verification_message.startswith("VERIFIED")),
        "verification_message": verification_message,
    }


def compute_slippage_attribution(
    route_result: dict[str, Any],
    snapshot: dict[str, Any] | None = None,
    verification_message: str = "",
) -> dict[str, Any]:
    """Decompose basket weighted slippage into per-pool bps contributions and percentage shares.

    Uses actual route allocations and per-pool slippage_bps from `route_budget(...)`.
    When total weighted slippage is 0 bps, percentage shares are returned as `None`
    with `contribution_share_available = False`.
    """
    if not isinstance(route_result, dict):
        raise ValueError("route_result must be a dictionary")

    budget_tao = _require_finite_number(route_result.get("budget_tao"), "budget_tao", strictly_positive=True)
    routes = route_result.get("routes")
    if not isinstance(routes, list) or not routes:
        raise ValueError("route_result.routes must be a non-empty list")

    validated_rows: list[tuple[dict[str, Any], float, float]] = []
    total_allocated = 0.0
    total_weighted_num = 0.0

    for idx, row in enumerate(routes):
        if not isinstance(row, dict):
            raise ValueError(f"routes[{idx}] must be a dictionary")
        alloc = _require_finite_number(row.get("tao_allocated"), f"routes[{idx}].tao_allocated")
        slip = _require_finite_number(row.get("slippage_bps"), f"routes[{idx}].slippage_bps")
        if "pool_tao_in" in row and row["pool_tao_in"] is not None:
            _require_finite_number(row["pool_tao_in"], f"routes[{idx}].pool_tao_in", strictly_positive=True)
        total_allocated += alloc
        total_weighted_num += alloc * slip
        validated_rows.append((row, alloc, slip))

    if not math.isfinite(total_allocated) or total_allocated <= 0.0:
        raise ValueError("Total allocated TAO across routes must be positive and finite")
    if not math.isfinite(total_weighted_num):
        raise ValueError("Total weighted slippage numerator must be finite")

    computed_weighted_bps = total_weighted_num / total_allocated
    share_available = computed_weighted_bps > 0.0

    pools: list[dict[str, Any]] = []
    for row, alloc, slip in validated_rows:
        actual_share = alloc / total_allocated
        contrib_bps = actual_share * slip
        contrib_share_pct = round((contrib_bps / computed_weighted_bps) * 100.0, 2) if share_available else None
        pools.append(
            {
                "netuid": row.get("netuid"),
                "subnet_name": row.get("subnet_name", ""),
                "token_symbol": row.get("token_symbol", ""),
                "vertical": row.get("vertical", ""),
                "pool_tao_in": row.get("pool_tao_in"),
                "tao_allocated": round(alloc, 6),
                "budget_share_pct": round(actual_share * 100.0, 2),
                "slippage_bps": round(slip, 2),
                "weighted_slippage_contribution_bps": round(contrib_bps, 6),
                "slippage_contribution_share_pct": contrib_share_pct,
            }
        )

    pools.sort(
        key=lambda p: (p["weighted_slippage_contribution_bps"], p["tao_allocated"]),
        reverse=True,
    )

    top_contributor = None
    if share_available and pools:
        top = pools[0]
        top_contributor = {
            "netuid": top["netuid"],
            "subnet_name": top["subnet_name"],
            "budget_share_pct": top["budget_share_pct"],
            "slippage_bps": top["slippage_bps"],
            "weighted_slippage_contribution_bps": top["weighted_slippage_contribution_bps"],
            "slippage_contribution_share_pct": top["slippage_contribution_share_pct"],
        }

    note = (
        "Decomposition of the current basket's weighted slippage using actual route allocations and "
        "per-pool slippage_bps; not a counterfactual simulation of removing a pool."
        if share_available
        else "Total weighted slippage is 0 bps; percentage contribution shares are undefined."
    )

    return {
        "schema_version": ATTRIBUTION_SCHEMA_VERSION,
        "mode": route_result.get("mode", "OFFLINE_CONSTANT_PRODUCT_AMM_SIMULATION"),
        "snapshot": _snapshot_metadata(snapshot, verification_message),
        "strategy": route_result.get("strategy"),
        "strategy_label": route_result.get("strategy_label", ""),
        "budget_tao": round(budget_tao, 6),
        "total_allocated_tao": round(total_allocated, 6),
        "subnets_utilized": len(pools),
        "weighted_avg_slippage_bps": route_result.get("weighted_avg_slippage_bps", round(computed_weighted_bps, 2)),
        "computed_weighted_slippage_bps": round(computed_weighted_bps, 6),
        "contribution_share_available": share_available,
        "contribution_share_note": note,
        "top_contributor": top_contributor,
        "pools": pools,
    }


def attribute_snapshot(
    snapshot: dict[str, Any],
    budget_tao: float,
    strategy_key: str = "balanced_ai_stack",
) -> dict[str, Any]:
    """Verify a Finney snapshot, run `route_budget`, and return per-pool slippage attribution."""
    if not isinstance(snapshot, dict):
        raise ValueError("Snapshot must be a JSON object")
    ok, msg = verify_snapshot(snapshot)
    if not ok:
        raise ValueError(f"Snapshot verification failed: {msg}")

    validated_budget = _require_finite_number(budget_tao, "budget_tao", strictly_positive=True)
    if strategy_key not in STRATEGIES:
        raise ValueError(f"Unknown strategy '{strategy_key}'. Choose from {sorted(STRATEGIES)}")

    subnets = snapshot.get("subnets")
    if not isinstance(subnets, list) or not subnets:
        raise ValueError("Snapshot contains no subnets")

    for idx, s in enumerate(subnets):
        if not isinstance(s, dict):
            raise ValueError(f"subnets[{idx}] must be an object")
        for field in ("tao_in", "alpha_in"):
            _require_finite_number(s.get(field), f"subnets[{idx}].{field}")

    route_result = route_budget(subnets, budget_tao=validated_budget, strategy_key=strategy_key)
    return compute_slippage_attribution(route_result, snapshot=snapshot, verification_message=msg)


def attribute_snapshot_file(
    snapshot_path: str | Path,
    budget_tao: float,
    strategy_key: str = "balanced_ai_stack",
) -> dict[str, Any]:
    """Load and verify a snapshot JSON file and compute its per-pool slippage attribution."""
    try:
        snapshot = load_snapshot(snapshot_path)
    except OSError as exc:
        raise ValueError(f"Unable to read snapshot '{snapshot_path}': {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in snapshot '{snapshot_path}': {exc}") from exc
    return attribute_snapshot(snapshot, budget_tao=budget_tao, strategy_key=strategy_key)


def _format_json(payload: dict[str, Any], *, compact: bool = False) -> str:
    """Serialize attribution JSON as pure ASCII (RFC-8259) so Windows pipes never fail on Unicode."""
    if compact:
        return json.dumps(payload, separators=(",", ":"), ensure_ascii=True, allow_nan=False)
    return json.dumps(payload, indent=2, ensure_ascii=True, allow_nan=False)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m taobazaar.attribution",
        description="Compute offline per-pool slippage attribution JSON from a verified Finney snapshot.",
    )
    parser.add_argument(
        "--snapshot",
        default="docs/live_multisubnet_snapshot.json",
        help="Path to a sealed TaoBazaar Finney snapshot JSON file.",
    )
    parser.add_argument(
        "--budget",
        type=float,
        default=150.0,
        help="Simulated TAO budget (must be finite and > 0).",
    )
    parser.add_argument(
        "--strategy",
        choices=sorted(STRATEGIES),
        default="embodied_quant_frontier",
        help="Routing strategy preset.",
    )
    parser.add_argument(
        "--compact",
        action="store_true",
        help="Emit single-line compact JSON suitable for NDJSON pipelines.",
    )

    args = parser.parse_args(argv)
    try:
        result = attribute_snapshot_file(
            args.snapshot,
            budget_tao=args.budget,
            strategy_key=args.strategy,
        )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    print(_format_json(result, compact=args.compact))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
