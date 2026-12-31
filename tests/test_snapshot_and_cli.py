"""Unit tests for canonical SHA-256 snapshot sealing, tamper detection, CLI & HTML workbench."""

from __future__ import annotations

import json
from pathlib import Path

from taobazaar import SCHEMA_VERSION
from taobazaar.amm_router import COMMODITY_CATALOG, route_budget
from taobazaar.cli import main as cli_main
from taobazaar.snapshot import save_snapshot, seal_snapshot, verify_snapshot


def _make_mock_snapshot() -> dict:
    subnets = []
    for i, (nid, meta) in enumerate(COMMODITY_CATALOG.items()):
        subnets.append(
            {
                "netuid": nid,
                "subnet_name": meta["fallback_name"],
                "token_symbol": "α",
                "vertical": meta["vertical"],
                "commodity_role": meta["role"],
                "tao_in": 10_000.0 + i * 5_000.0,
                "alpha_in": 1_000_000.0,
                "emission_tao_per_block": 0.05 + i * 0.01,
                "subnet_volume_tao": 500_000.0,
                "capacity": {"total_neurons": 256, "active_neurons": 200, "active_miners_with_axon": 10},
            }
        )
    route = route_budget(subnets, budget_tao=25.0, strategy_key="balanced_ai_stack")
    return seal_snapshot(
        {
            "schema_version": SCHEMA_VERSION,
            "component_labels": {
                "onchain_data": "LIVE_FINNEY_READONLY_SNAPSHOT",
                "amm_routing": "OFFLINE_CONSTANT_PRODUCT_AMM_SIMULATION",
            },
            "captured_at_utc": "2026-12-17T12:50:00Z",
            "zero_tao_spent": True,
            "network": "finney",
            "head_block": {"block_number": 9742278, "endpoint": "mock-finney"},
            "integrated_subnet_count": len(subnets),
            "subnets": subnets,
            "sample_route": route,
        }
    )


def test_snapshot_seal_and_tamper_detection() -> None:
    snap = _make_mock_snapshot()
    ok, msg = verify_snapshot(snap)
    assert ok, msg
    assert "8 subnets" in msg

    tampered = json.loads(json.dumps(snap))
    tampered["subnets"][0]["tao_in"] += 1.0
    ok_bad, msg_bad = verify_snapshot(tampered)
    assert not ok_bad
    assert "SHA-256 mismatch" in msg_bad


def test_cli_verify_route_and_render(tmp_path: Path, capsys) -> None:
    snap_path = tmp_path / "snap.json"
    html_path = tmp_path / "index.html"
    save_snapshot(_make_mock_snapshot(), snap_path)

    assert cli_main(["verify", "--snapshot", str(snap_path)]) == 0
    assert "VERIFIED" in capsys.readouterr().out

    assert cli_main(["route", "--snapshot", str(snap_path), "--budget", "40", "--strategy", "low_slippage_yield"]) == 0
    route_out = json.loads(capsys.readouterr().out)
    assert route_out["budget_tao"] == 40.0
    assert route_out["subnets_utilized"] >= 5

    assert cli_main(["render", "--snapshot", str(snap_path), "--html", str(html_path)]) == 0
    html = html_path.read_text(encoding="utf-8")
    assert "TaoBazaar" in html
    assert "crypto.subtle.digest" in html


def test_route_json_round_trips_through_windows_pipe(tmp_path: Path, capsys) -> None:
    snapshot = _make_mock_snapshot()
    for subnet in snapshot["subnets"]:
        subnet["token_symbol"] = "ף"
    save_snapshot(seal_snapshot(snapshot), tmp_path / "snapshot.json")
    assert cli_main(["route", "--snapshot", str(tmp_path / "snapshot.json")]) == 0
    raw = capsys.readouterr().out
    decoded = json.loads(raw.encode("gbk").decode("gbk"))
    assert decoded["routes"][0]["token_symbol"] == "ף"
