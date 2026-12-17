#!/usr/bin/env python3
"""Capture Playwright Chrome 1440x900 screenshots of the TaoBazaar workbench and assert zero errors."""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import shutil
import socketserver
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
DEMO_DIR = DOCS_DIR / "demo"


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Capture Playwright Chrome 1440x900 screenshots (and optional live interaction video).")
    parser.add_argument("--record-video", default="", help="Optional output path for recorded .webm browser interaction video.")
    args = parser.parse_args(argv)

    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    handler = functools.partial(_QuietHandler, directory=str(DOCS_DIR))
    console_errors: list[str] = []
    page_errors: list[str] = []

    with socketserver.TCPServer(("127.0.0.1", 0), handler) as httpd:
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        base_url = f"http://127.0.0.1:{port}"

        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            if args.record_video:
                with tempfile.TemporaryDirectory(prefix="taobazaar_rec_") as rec_tmp:
                    context = browser.new_context(
                        viewport={"width": 1440, "height": 900},
                        device_scale_factor=1,
                        record_video_dir=rec_tmp,
                        record_video_size={"width": 1440, "height": 900},
                    )
                    page = context.new_page()
                    page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                    page.on("pageerror", lambda err: page_errors.append(str(err)))

                    page.goto(f"{base_url}/index.html", wait_until="networkidle", timeout=25000)
                    page.wait_for_function(
                        "() => document.getElementById('verify-status')?.textContent === 'WEBCRYPTO SHA-256 VERIFIED'",
                        timeout=10000,
                    )
                    page.wait_for_timeout(1600)

                    # Interactive step 1: 250 TAO across all 8 subnets
                    page.fill("#budget-input", "250")
                    page.click("#route-btn")
                    page.wait_for_timeout(2000)

                    # Interactive step 2: Autonomous AI Agent Stack (100 TAO)
                    page.fill("#budget-input", "100")
                    page.select_option("#strategy-select", "agent_pipeline")
                    page.click("#route-btn")
                    page.wait_for_timeout(2200)

                    # Interactive step 3: Frontier Quant, Vision & Robotics (150 TAO)
                    page.fill("#budget-input", "150")
                    page.select_option("#strategy-select", "embodied_quant_frontier")
                    page.click("#route-btn")
                    page.wait_for_timeout(2000)

                    # Interactive step 4: Back to balanced 8-subnet stack & scroll to WebCrypto SHA-256 proof
                    page.fill("#budget-input", "25")
                    page.select_option("#strategy-select", "balanced_ai_stack")
                    page.click("#route-btn")
                    page.wait_for_timeout(1200)
                    page.locator(".proof-box").scroll_into_view_if_needed()
                    page.wait_for_timeout(2400)

                    video_path = page.video.path() if page.video else None
                    context.close()
                    browser.close()
                    httpd.shutdown()

                    assert len(console_errors) == 0, f"console_errors={console_errors}"
                    assert len(page_errors) == 0, f"page_errors={page_errors}"
                    if not video_path or not Path(video_path).exists():
                        raise RuntimeError("Playwright failed to save interaction video.")
                    out_rec = Path(args.record_video).resolve()
                    out_rec.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(video_path, out_rec)
                    print(json.dumps({"ok": True, "recorded_video": str(out_rec), "bytes": out_rec.stat().st_size}))
                    return 0

            page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
            page.on(
                "console",
                lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
            )
            page.on("pageerror", lambda err: page_errors.append(str(err)))

            page.goto(f"{base_url}/index.html", wait_until="networkidle", timeout=25000)
            page.wait_for_function(
                "() => document.getElementById('verify-status')?.textContent === 'WEBCRYPTO SHA-256 VERIFIED'",
                timeout=10000,
            )
            page.wait_for_timeout(300)

            verify_text = page.locator("#verify-status").inner_text().strip()
            expected_digest = page.locator("#expected-digest").inner_text().strip()
            actual_digest = page.locator("#actual-digest").inner_text().strip()
            assert verify_text == "WEBCRYPTO SHA-256 VERIFIED", f"Unexpected verify status: {verify_text}"
            assert expected_digest == actual_digest, f"Digest mismatch: {expected_digest} != {actual_digest}"
            assert page.locator("#m-subnets").inner_text().strip() == "8"

            # 1. Full-page capture of default 8-subnet workbench
            full_path = DEMO_DIR / "taobazaar_workbench_full.png"
            page.screenshot(path=str(full_path), full_page=True)

            # 2. Main 1440x900 above-the-fold interface + 8-subnet routing table
            main_path = DEMO_DIR / "workbench_main.png"
            page.screenshot(path=str(main_path), full_page=False)

            # 3. Scroll down to WebCrypto SHA-256 verification panel
            proof_box = page.locator(".proof-box")
            proof_box.scroll_into_view_if_needed()
            page.wait_for_timeout(200)
            proof_path = DEMO_DIR / "webcrypto_verification.png"
            page.screenshot(path=str(proof_path), full_page=False)

            # 4. Interactive routing test: 250 TAO across all 8 subnets (balanced_ai_stack)
            page.evaluate("window.scrollTo(0, 0)")
            page.fill("#budget-input", "250")
            page.select_option("#strategy-select", "balanced_ai_stack")
            page.click("#route-btn")
            page.wait_for_timeout(250)
            assert page.locator("#m-subnets").inner_text().strip() == "8"
            assert "250.00 TAO" in page.locator("#m-budget").inner_text()
            balanced_path = DEMO_DIR / "dtao_route_8subnets_250tao.png"
            page.screenshot(path=str(balanced_path), full_page=False)

            # 5. Interactive routing test: 100 TAO agent_pipeline strategy
            page.fill("#budget-input", "100")
            page.select_option("#strategy-select", "agent_pipeline")
            page.click("#route-btn")
            page.wait_for_timeout(250)
            assert page.locator("#m-subnets").inner_text().strip() == "6"
            assert "100.00 TAO" in page.locator("#m-budget").inner_text()
            agent_path = DEMO_DIR / "dtao_route_agent_100tao.png"
            page.screenshot(path=str(agent_path), full_page=False)

            browser.close()
        httpd.shutdown()

    assert len(console_errors) == 0, f"console_errors={console_errors}"
    assert len(page_errors) == 0, f"page_errors={page_errors}"

    summary = {
        "ok": True,
        "viewport": "1440x900",
        "console_errors": len(console_errors),
        "page_errors": len(page_errors),
        "verify_status": verify_text,
        "canonical_sha256": actual_digest,
        "screenshots": [
            {"file": p.name, "bytes": p.stat().st_size}
            for p in [full_path, main_path, proof_path, balanced_path, agent_path]
        ],
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
