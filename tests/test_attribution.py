"""Unit and CLI tests for offline slippage attribution from Finney snapshots."""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from pathlib import Path

import pytest

from taobazaar.attribution import (
    ATTRIBUTION_SCHEMA_VERSION,
    attribute_snapshot,
    attribute_snapshot_file,
    compute_slippage_attribution,
    main as attribution_main,
)
from taobazaar.snapshot import load_snapshot, save_snapshot

REPO_ROOT = Path(__file__).resolve().parents[1]
REAL_SNAPSHOT = REPO_ROOT / "docs" / "live_multisubnet_snapshot.json"


def test_real_snapshot_frontier_150_demo_attribution() -> None:
    res = attribute_snapshot_file(REAL_SNAPSHOT, budget_tao=150.0, strategy_key="embodied_quant_frontier")

    assert res["schema_version"] == ATTRIBUTION_SCHEMA_VERSION
    assert res["snapshot"]["verified"] is True
    assert res["snapshot"]["head_block_number"] == 9742291
    assert res["snapshot"]["captured_at_utc"] == "2026-12-17T12:52:44Z"
    assert res["snapshot"]["canonical_sha256"] == "b06663a6fa28f31741ad536ca305c0c69e2733f48b667719ba3b295bee0177c2"

    assert res["budget_tao"] == 150.0
    assert res["total_allocated_tao"] == pytest.approx(150.0, abs=1e-6)
    assert res["subnets_utilized"] == 6
    assert res["weighted_avg_slippage_bps"] == 8.19
    assert res["computed_weighted_slippage_bps"] == pytest.approx(8.1884, abs=1e-4)
    assert res["contribution_share_available"] is True

    # Contribution bps sum to exact weighted slippage; shares sum to ~100%
    sum_contrib_bps = sum(p["weighted_slippage_contribution_bps"] for p in res["pools"])
    sum_share_pct = sum(p["slippage_contribution_share_pct"] for p in res["pools"])
    assert sum_contrib_bps == pytest.approx(res["computed_weighted_slippage_bps"], abs=1e-5)
    assert sum_share_pct == pytest.approx(100.0, abs=0.05)

    # SN80 leads weighted slippage contribution (~57.65% from 13.0% of budget)
    top = res["top_contributor"]
    assert top is not None
    assert top["netuid"] == 80
    assert top["budget_share_pct"] == 13.0
    assert top["slippage_bps"] == 36.31
    assert top["weighted_slippage_contribution_bps"] == pytest.approx(4.7203, abs=1e-4)
    assert top["slippage_contribution_share_pct"] == pytest.approx(57.65, abs=0.02)


@pytest.mark.parametrize(
    ("strategy", "budget", "expected_pools", "expected_weighted_bps"),
    [
        ("balanced_ai_stack", 25.0, 8, 0.63),
        ("balanced_ai_stack", 250.0, 8, 6.25),
        ("agent_pipeline", 100.0, 6, 3.74),
        ("low_slippage_yield", 500.0, 7, 10.08),
    ],
)
def test_real_snapshot_transferability_across_budgets_and_strategies(
    strategy: str,
    budget: float,
    expected_pools: int,
    expected_weighted_bps: float,
) -> None:
    res = attribute_snapshot_file(REAL_SNAPSHOT, budget_tao=budget, strategy_key=strategy)
    assert res["subnets_utilized"] == expected_pools
    assert res["weighted_avg_slippage_bps"] == expected_weighted_bps
    assert res["contribution_share_available"] is True
    assert sum(p["tao_allocated"] for p in res["pools"]) == pytest.approx(budget, abs=1e-5)
    assert sum(p["weighted_slippage_contribution_bps"] for p in res["pools"]) == pytest.approx(
        res["computed_weighted_slippage_bps"], abs=1e-5
    )
    assert sum(p["slippage_contribution_share_pct"] for p in res["pools"]) == pytest.approx(100.0, abs=0.05)


def test_zero_slippage_handles_zero_denominator_cleanly() -> None:
    # 1. Direct zero-slippage routes
    zero_route = {
        "mode": "OFFLINE_CONSTANT_PRODUCT_AMM_SIMULATION",
        "strategy": "balanced_ai_stack",
        "strategy_label": "Balanced",
        "budget_tao": 1.0,
        "weighted_avg_slippage_bps": 0.0,
        "routes": [
            {"netuid": 64, "subnet_name": "Chutes", "tao_allocated": 0.6, "slippage_bps": 0.0},
            {"netuid": 4, "subnet_name": "Targon", "tao_allocated": 0.4, "slippage_bps": 0.0},
        ],
    }
    res = compute_slippage_attribution(zero_route)
    assert res["computed_weighted_slippage_bps"] == 0.0
    assert res["contribution_share_available"] is False
    assert res["top_contributor"] is None
    assert all(p["slippage_contribution_share_pct"] is None for p in res["pools"])
    assert all(p["weighted_slippage_contribution_bps"] == 0.0 for p in res["pools"])
    json.dumps(res, allow_nan=False)

    # 2. Tiny budget on real snapshot where all rounded pool slippages are 0.00 bps
    tiny = attribute_snapshot_file(REAL_SNAPSHOT, budget_tao=0.001, strategy_key="balanced_ai_stack")
    assert tiny["computed_weighted_slippage_bps"] == 0.0
    assert tiny["contribution_share_available"] is False
    assert tiny["top_contributor"] is None
    assert all(p["slippage_contribution_share_pct"] is None for p in tiny["pools"])


@pytest.mark.parametrize("bad_budget", [0.0, -10.0, math.nan, math.inf, -math.inf, True])
def test_non_finite_and_invalid_budget_rejected(bad_budget) -> None:
    snap = load_snapshot(REAL_SNAPSHOT)
    with pytest.raises(ValueError):
        attribute_snapshot(snap, budget_tao=bad_budget, strategy_key="embodied_quant_frontier")


@pytest.mark.parametrize("bad_val", [math.nan, math.inf, -math.inf, -1.0])
def test_non_finite_or_negative_route_values_rejected(bad_val: float) -> None:
    bad_alloc = {
        "budget_tao": 10.0,
        "routes": [{"netuid": 64, "tao_allocated": bad_val, "slippage_bps": 1.0}],
    }
    with pytest.raises(ValueError):
        compute_slippage_attribution(bad_alloc)

    bad_slip = {
        "budget_tao": 10.0,
        "routes": [{"netuid": 64, "tao_allocated": 10.0, "slippage_bps": bad_val}],
    }
    with pytest.raises(ValueError):
        compute_slippage_attribution(bad_slip)


def test_empty_routes_and_zero_total_allocation_rejected() -> None:
    with pytest.raises(ValueError):
        compute_slippage_attribution({"budget_tao": 10.0, "routes": []})
    with pytest.raises(ValueError):
        compute_slippage_attribution(
            {"budget_tao": 10.0, "routes": [{"netuid": 64, "tao_allocated": 0.0, "slippage_bps": 1.0}]}
        )


def test_bad_tampered_and_missing_snapshots_rejected(tmp_path: Path, capsys) -> None:
    # Tampered snapshot fails SHA-256 verification
    snap = load_snapshot(REAL_SNAPSHOT)
    snap["subnets"][0]["tao_in"] += 1.0
    tampered_path = tmp_path / "tampered.json"
    save_snapshot(snap, tampered_path)
    assert attribution_main(["--snapshot", str(tampered_path), "--budget", "150"]) == 2
    assert "Snapshot verification failed" in capsys.readouterr().err

    # Malformed JSON file
    broken_path = tmp_path / "broken.json"
    broken_path.write_text("{not valid json", encoding="utf-8")
    assert attribution_main(["--snapshot", str(broken_path), "--budget", "150"]) == 2
    assert "Invalid JSON" in capsys.readouterr().err

    # Missing file
    missing_path = tmp_path / "does_not_exist.json"
    assert attribution_main(["--snapshot", str(missing_path), "--budget", "150"]) == 2
    assert "Unable to read snapshot" in capsys.readouterr().err

    # Non-finite CLI budget
    assert attribution_main(["--snapshot", str(REAL_SNAPSHOT), "--budget", "nan"]) == 2
    assert "finite" in capsys.readouterr().err.lower()


def test_cli_module_windows_pipe_safe_ascii_json() -> None:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(REPO_ROOT / "src")
    env["PYTHONIOENCODING"] = "ascii"

    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "taobazaar.attribution",
            "--snapshot",
            str(REAL_SNAPSHOT),
            "--budget",
            "150",
            "--strategy",
            "embodied_quant_frontier",
        ],
        capture_output=True,
        text=True,
        encoding="ascii",
        env=env,
        cwd=str(REPO_ROOT),
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.isascii()
    parsed = json.loads(proc.stdout)
    assert parsed["top_contributor"]["netuid"] == 80
    assert parsed["top_contributor"]["slippage_contribution_share_pct"] == pytest.approx(57.65, abs=0.02)
    # Non-ASCII token symbol survives JSON round-trip cleanly even over an ASCII pipe
    sn80 = next(p for p in parsed["pools"] if p["netuid"] == 80)
    assert sn80["token_symbol"] == "ى"

    # Compact NDJSON mode
    compact_proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "taobazaar.attribution",
            "--snapshot",
            str(REAL_SNAPSHOT),
            "--budget",
            "150",
            "--strategy",
            "embodied_quant_frontier",
            "--compact",
        ],
        capture_output=True,
        text=True,
        encoding="ascii",
        env=env,
        cwd=str(REPO_ROOT),
        check=False,
    )
    assert compact_proc.returncode == 0, compact_proc.stderr
    assert len(compact_proc.stdout.strip().splitlines()) == 1
    assert json.loads(compact_proc.stdout)["subnets_utilized"] == 6
