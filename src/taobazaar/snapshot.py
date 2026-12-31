"""Live Finney multi-subnet snapshot capture and canonical SHA-256 verification."""

from __future__ import annotations

import datetime
import hashlib
import json
from pathlib import Path
from typing import Any

from taobazaar import SCHEMA_VERSION
from taobazaar.amm_router import COMMODITY_CATALOG, route_budget
from taobazaar.finney_client import FinneyReadOnlyClient

TARGET_NETUIDS = tuple(COMMODITY_CATALOG.keys())


def _normalize_canonical(val: Any) -> Any:
    """Normalize integer-valued floats so Python & JS JSON.stringify produce identical bytes."""
    if isinstance(val, dict):
        return {k: _normalize_canonical(v) for k, v in val.items()}
    if isinstance(val, list):
        return [_normalize_canonical(v) for v in val]
    if isinstance(val, float) and val.is_integer():
        return int(val)
    return val


def canonical_digest(payload_without_digest: dict[str, Any]) -> str:
    """Compute deterministic SHA-256 hex digest over sorted-key canonical JSON."""
    canonical = json.dumps(
        _normalize_canonical(payload_without_digest),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def seal_snapshot(payload: dict[str, Any]) -> dict[str, Any]:
    """Attach canonical SHA-256 integrity digest to a snapshot dictionary."""
    clean = {k: v for k, v in payload.items() if k != "canonical_sha256"}
    digest = canonical_digest(clean)
    return {**clean, "canonical_sha256": digest}


def verify_snapshot(snapshot: dict[str, Any]) -> tuple[bool, str]:
    """Verify schema version, multi-subnet count (>= 5), and canonical SHA-256 integrity."""
    if snapshot.get("schema_version") != SCHEMA_VERSION:
        return False, f"Invalid schema_version: {snapshot.get('schema_version')}"
    expected = snapshot.get("canonical_sha256", "")
    if not expected:
        return False, "Missing canonical_sha256"
    clean = {k: v for k, v in snapshot.items() if k != "canonical_sha256"}
    actual = canonical_digest(clean)
    if actual != expected:
        return False, f"SHA-256 mismatch: expected {expected}, got {actual}"
    subnets = snapshot.get("subnets", [])
    if len(subnets) < 5:
        return False, f"Expected at least 5 sampled pools for this comparison, found {len(subnets)}"
    return True, f"VERIFIED ({len(subnets)} subnets, sha256={actual})"


def capture_live_multisubnet_snapshot(
    client: FinneyReadOnlyClient | None = None,
    target_netuids: tuple[int, ...] = TARGET_NETUIDS,
    sample_budget_tao: float = 25.0,
) -> dict[str, Any]:
    """Capture a live read-only ($0.00) Finney multi-subnet snapshot across 8 distinct subnets."""
    rpc = client or FinneyReadOnlyClient()
    head = rpc.get_head_block()
    all_pools, dyn_endpoint, dyn_latency = rpc.fetch_all_dynamic_pools()
    pool_by_id = {p.netuid: p for p in all_pools}

    subnets_data: list[dict[str, Any]] = []
    for nid in target_netuids:
        pool = pool_by_id.get(nid)
        if pool is None:
            continue
        cap = rpc.fetch_neuron_capacity(nid)
        meta = COMMODITY_CATALOG[nid]
        subnets_data.append(
            {
                "netuid": nid,
                "subnet_name": pool.subnet_name,
                "token_symbol": pool.token_symbol,
                "vertical": meta["vertical"],
                "commodity_role": meta["role"],
                "tempo": pool.tempo,
                "blocks_since_last_step": pool.blocks_since_last_step,
                "emission_tao_per_block": pool.emission_tao_per_block,
                "tao_in": pool.tao_in,
                "alpha_in": pool.alpha_in,
                "alpha_out": pool.alpha_out,
                "spot_price_tao": pool.spot_price_tao,
                "moving_price": pool.moving_price,
                "subnet_volume_tao": pool.subnet_volume_tao,
                "subnet_url": pool.subnet_url,
                "github_repo": pool.github_repo,
                "description": pool.description,
                "capacity": cap,
            }
        )

    sample_route = route_budget(subnets_data, budget_tao=sample_budget_tao, strategy_key="balanced_ai_stack")
    snapshot = {
        "schema_version": SCHEMA_VERSION,
        "component_labels": {
            "onchain_data": "LIVE_FINNEY_READONLY_SNAPSHOT",
            "amm_routing": "OFFLINE_CONSTANT_PRODUCT_AMM_SIMULATION",
        },
        "captured_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "zero_tao_spent": True,
        "network": "finney",
        "head_block": head,
        "dynamic_info_rpc": {"endpoint": dyn_endpoint, "latency_ms": dyn_latency, "total_network_subnets": len(all_pools)},
        "integrated_subnet_count": len(subnets_data),
        "subnets": subnets_data,
        "sample_route": sample_route,
    }
    return seal_snapshot(snapshot)


def load_snapshot(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save_snapshot(snapshot: dict[str, Any], path: str | Path) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out
