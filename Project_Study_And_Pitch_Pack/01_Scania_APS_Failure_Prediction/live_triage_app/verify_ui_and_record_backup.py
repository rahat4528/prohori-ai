"""E2E Playwright verification + stage backup demo video capture for Scania Workshop Triage UI."""

from __future__ import annotations

import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

APP_DIR = Path(__file__).resolve().parent
PACK_DIR = APP_DIR.parent
REPO_ROOT = PACK_DIR.parent.parent
SCANIA_PY = REPO_ROOT / "scania_aps_failure_prediction" / ".venv" / "Scripts" / "python.exe"
BACKUP_DIR = APP_DIR / "backup"
PORT = 8095
BASE_URL = f"http://127.0.0.1:{PORT}"


def wait_for_health(timeout_sec: float = 25.0) -> None:
    """Poll /healthz until the local server responds HTTP 200."""
    deadline = time.perf_counter() + timeout_sec
    while time.perf_counter() < deadline:
        try:
            with urllib.request.urlopen(f"{BASE_URL}/healthz", timeout=2) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.3)
    raise RuntimeError(f"Server failed to become ready on {BASE_URL} within {timeout_sec}s")


def main() -> None:
    """Start local Scania triage server, verify all interactive flows, and save backup video."""
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    raw_video_dir = BACKUP_DIR / "_tmp_video"
    if raw_video_dir.exists():
        shutil.rmtree(raw_video_dir)
    raw_video_dir.mkdir(parents=True, exist_ok=True)

    proc = subprocess.Popen(
        [str(SCANIA_PY), str(APP_DIR / "server.py"), "--host", "127.0.0.1", "--port", str(PORT)],
        cwd=str(APP_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    console_errors: list[str] = []
    page_errors: list[str] = []
    bad_responses: list[str] = []

    try:
        wait_for_health()
        req = urllib.request.Request(f"{BASE_URL}/api/ledger/reset", data=b"{}", method="POST")
        req.add_header("Content-Type", "application/json")
        urllib.request.urlopen(req, timeout=5).read()

        with sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge", headless=True)
            context = browser.new_context(
                viewport={"width": 1280, "height": 720},
                record_video_dir=str(raw_video_dir),
                record_video_size={"width": 1280, "height": 720},
            )
            page = context.new_page()
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda err: page_errors.append(str(err)))
            page.on("response", lambda r: bad_responses.append(f"{r.status} {r.url}") if r.status >= 400 else None)

            page.goto(BASE_URL, wait_until="networkidle")
            page.wait_for_selector("#fleet-list .fleet-item")
            page.wait_for_timeout(900)

            # 1. Score failing truck TRK-10316 -> INSPECT APS + HITL approval
            page.locator("#fleet-list .fleet-item", has_text="TRK-10316").click()
            page.wait_for_selector("#verdict-card.is-inspect")
            verdict_1 = page.locator("#verdict-action").inner_text()
            prob_1 = page.locator("#verdict-prob").inner_text()
            assert "INSPECT APS" in verdict_1, f"Expected INSPECT APS, got {verdict_1}"
            page.wait_for_timeout(900)

            page.locator("#approve-inspect-btn").click()
            expect(page.locator("#kpi-decisions")).to_have_text("1")
            page.screenshot(path=str(BACKUP_DIR / "desktop_triage.png"), full_page=False)
            page.wait_for_timeout(900)

            # 2. Score healthy truck TRK-08425 -> IGNORE / NORMAL SERVICE + Clear
            page.locator("#fleet-list .fleet-item", has_text="TRK-08425").click()
            page.wait_for_selector("#verdict-card.is-clear")
            verdict_2 = page.locator("#verdict-action").inner_text()
            prob_2 = page.locator("#verdict-prob").inner_text()
            assert "IGNORE" in verdict_2, f"Expected IGNORE / NORMAL SERVICE, got {verdict_2}"
            page.wait_for_timeout(800)

            page.locator("#clear-service-btn").click()
            expect(page.locator("#kpi-decisions")).to_have_text("2")
            page.wait_for_timeout(800)

            # 3. Test Blind Stage Demo toggle hides ground-truth strip
            page.locator("#blind-mode").check()
            assert page.locator("#ground-truth-banner").is_hidden()
            page.wait_for_timeout(600)
            page.locator("#blind-mode").uncheck()

            # 4. Batch CSV tab -> test empty validation + built-in 12-truck benchmark batch
            page.locator("#tab-batch").click()
            page.locator("#csv-submit-btn").click()
            assert page.locator("#csv-error").is_visible()
            page.locator("#csv-sample-btn").click()
            expect(page.locator("#batch-tbody tr")).to_have_count(12)
            page.screenshot(path=str(BACKUP_DIR / "desktop_batch.png"), full_page=False)
            page.wait_for_timeout(900)

            # 5. Benchmark & Cost Proof tab
            page.locator("#tab-proof").click()
            page.wait_for_timeout(800)
            page.locator("#tab-single").click()
            page.wait_for_timeout(400)

            video_path = page.video.path() if page.video else None
            context.close()

            # 6. Mobile responsive overflow check (no video needed)
            mobile_ctx = browser.new_context(viewport={"width": 390, "height": 844})
            m_page = mobile_ctx.new_page()
            m_page.goto(BASE_URL, wait_until="networkidle")
            m_page.wait_for_selector("#fleet-list .fleet-item")
            m_page.locator("#fleet-list .fleet-item", has_text="TRK-10316").click()
            m_page.wait_for_selector("#verdict-card.is-inspect")
            overflow = m_page.evaluate("() => document.documentElement.scrollWidth > document.documentElement.clientWidth")
            m_page.screenshot(path=str(BACKUP_DIR / "mobile_triage.png"), full_page=False)
            mobile_ctx.close()
            browser.close()

            if video_path and Path(video_path).exists():
                dest_video = BACKUP_DIR / "scania_demo_backup.webm"
                shutil.move(video_path, dest_video)
            if raw_video_dir.exists():
                shutil.rmtree(raw_video_dir)

        assert not console_errors, f"Console errors detected: {console_errors}"
        assert not page_errors, f"Page errors detected: {page_errors}"
        assert not bad_responses, f"HTTP errors detected: {bad_responses}"
        assert not overflow, "Mobile horizontal overflow detected at 390px width!"

        print("ALL SCANIA LIVE UI CHECKS PASSED!")
        print(f"Failing sample TRK-10316: {prob_1} -> {verdict_1}")
        print(f"Healthy sample TRK-08425: {prob_2} -> {verdict_2}")
        print(f"Backup video saved -> {BACKUP_DIR / 'scania_demo_backup.webm'} ({(BACKUP_DIR / 'scania_demo_backup.webm').stat().st_size:,} bytes)")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    if sys.platform == "win32":
        reconf = getattr(sys.stdout, "reconfigure", None)
        if callable(reconf):
            reconf(encoding="utf-8")
    main()
