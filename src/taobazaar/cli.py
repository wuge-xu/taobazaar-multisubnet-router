"""CLI entry point for TaoBazaar multi-subnet AI commodity & dTAO router."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from taobazaar.amm_router import STRATEGIES, route_budget
from taobazaar.snapshot import (
    capture_live_multisubnet_snapshot,
    load_snapshot,
    save_snapshot,
    verify_snapshot,
)
from taobazaar.workbench import write_workbench


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="taobazaar",
        description="TaoBazaar — Multi-Subnet AI Commodity & dTAO Liquidity Router ($0.00 Read-Only Finney)",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_cap = sub.add_parser("capture", help="Capture live Finney multi-subnet snapshot and render workbench HTML.")
    p_cap.add_argument("--out", default="docs/live_multisubnet_snapshot.json")
    p_cap.add_argument("--html", default="docs/index.html")
    p_cap.add_argument("--budget", type=float, default=25.0)

    p_route = sub.add_parser("route", help="Compute multi-subnet AMM allocation from a captured snapshot.")
    p_route.add_argument("--snapshot", default="docs/live_multisubnet_snapshot.json")
    p_route.add_argument("--budget", type=float, default=25.0)
    p_route.add_argument("--strategy", choices=sorted(STRATEGIES), default="balanced_ai_stack")

    p_ver = sub.add_parser("verify", help="Verify canonical SHA-256 integrity of a captured snapshot.")
    p_ver.add_argument("--snapshot", default="docs/live_multisubnet_snapshot.json")

    p_ren = sub.add_parser("render", help="Render static HTML workbench from an existing snapshot.")
    p_ren.add_argument("--snapshot", default="docs/live_multisubnet_snapshot.json")
    p_ren.add_argument("--html", default="docs/index.html")

    args = parser.parse_args(argv)

    if args.cmd == "capture":
        snap = capture_live_multisubnet_snapshot(sample_budget_tao=args.budget)
        save_snapshot(snap, args.out)
        write_workbench(snap, args.html)
        print(
            json.dumps(
                {
                    "ok": True,
                    "block": snap["head_block"]["block_number"],
                    "subnets": snap["integrated_subnet_count"],
                    "canonical_sha256": snap["canonical_sha256"],
                    "out": str(Path(args.out)),
                    "html": str(Path(args.html)),
                },
                indent=2,
            )
        )
        return 0

    if args.cmd == "route":
        snap = load_snapshot(args.snapshot)
        ok, msg = verify_snapshot(snap)
        if not ok:
            print(f"Snapshot verification failed: {msg}", file=sys.stderr)
            return 2
        try:
            result = route_budget(snap["subnets"], budget_tao=args.budget, strategy_key=args.strategy)
        except ValueError as exc:
            p_route.error(str(exc))
        # A redirected stream may be GBK on Windows. JSON escapes preserve every token symbol.
        print(json.dumps(result, indent=2, ensure_ascii=True, allow_nan=False))
        return 0

    if args.cmd == "verify":
        snap = load_snapshot(args.snapshot)
        ok, msg = verify_snapshot(snap)
        print(msg)
        return 0 if ok else 1

    if args.cmd == "render":
        snap = load_snapshot(args.snapshot)
        ok, msg = verify_snapshot(snap)
        if not ok:
            print(f"Snapshot verification failed: {msg}", file=sys.stderr)
            return 2
        write_workbench(snap, args.html)
        print(f"Rendered {args.html} ({msg})")
        return 0

    return 1
