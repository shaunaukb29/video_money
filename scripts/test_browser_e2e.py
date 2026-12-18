#!/usr/bin/env python3
"""Real Chromium Playwright E2E tests against `streamlit run app.py`."""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import load_config
from src.upstash_storage import UpstashBlobService


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _make_mp4_file(path: Path, size_mb: int) -> str:
    header = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom"
    remaining = size_mb * 1024 * 1024 - len(header)
    with path.open("wb") as fh:
        fh.write(header)
        chunk = os.urandom(1024 * 1024)
        while remaining >= len(chunk):
            fh.write(chunk)
            remaining -= len(chunk)
        if remaining > 0:
            fh.write(os.urandom(remaining))
    return _sha256(path)


def _wait_for_server(url: str, timeout_s: int = 30) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.5)
    raise RuntimeError(f"Server did not become ready at {url}")


def _verify_asgi_routes(base_url: str) -> dict:
    with urllib.request.urlopen(f"{base_url}/api/upload?route=main", timeout=5) as r:
        main_json = json.loads(r.read().decode())
    with urllib.request.urlopen(f"{base_url}/api/upload?route=reference", timeout=5) as r:
        ref_json = json.loads(r.read().decode())
    assert main_json["constraints"]["maxSize"] == 1024 * 1024 * 1024
    assert ref_json["constraints"]["maxSize"] == 200 * 1024 * 1024
    return {"main_get": main_json, "ref_get": ref_json}


def _find_latest_blob(svc: UpstashBlobService, expected_size: int) -> str:
    page = svc.bucket.list(limit=100)
    matches = [b for b in page.blobs if int(b.size) == expected_size]
    assert matches, f"No Upstash blob found with size {expected_size}"
    matches.sort(key=lambda b: b.uploaded_at, reverse=True)
    return matches[0].path


def main() -> None:
    cfg = load_config()
    if not cfg.upstash.is_configured:
        raise SystemExit("UPSTASH_BLOB_TOKEN not configured.")
    svc = UpstashBlobService(cfg.upstash)
    # Clean bucket before starting
    for b in svc.bucket.list(limit=1000).blobs:
        svc.delete_object(b.path)

    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "app.py",
            "--server.port",
            "8501",
            "--server.headless",
            "true",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    try:
        base_url = "http://localhost:8501"
        _wait_for_server(f"{base_url}/api/upload?route=main", timeout_s=40)
        asgi_res = _verify_asgi_routes(base_url)
        print("ASGI_ROUTES_OK:", asgi_res)

        with tempfile.TemporaryDirectory(prefix="pw_e2e_") as td, sync_playwright() as p:
            tmp = Path(td)
            browser = p.chromium.launch(headless=True)
            context = browser.new_context()
            page = context.new_page()

            page.goto(base_url, wait_until="networkidle")
            page.locator(".uv-file").first.wait_for(state="attached", timeout=20000)

            # 1. Pause / Resume / Cancel test on 50 MB multipart upload
            f50 = tmp / "pause_cancel_50mb.mp4"
            _make_mp4_file(f50, 50)
            page.locator(".uv-file").first.set_input_files(str(f50))
            page.locator(".uv-pause").first.wait_for(state="visible", timeout=15000)
            page.locator(".uv-pause").first.click()
            page.locator(".uv-status", has_text="Upload paused.").first.wait_for(timeout=10000)
            page.locator(".uv-resume").first.click()
            page.locator(".uv-cancel").first.wait_for(state="visible", timeout=10000)
            page.locator(".uv-cancel").first.click()
            page.locator(".uv-status", has_text="Upload canceled.").first.wait_for(timeout=15000)
            print("BROWSER_PAUSE_RESUME_CANCEL_OK")
            f50.unlink(missing_ok=True)

            # 2. Browser uploads: 10 MB, 100 MB, 250 MB
            for size_mb in (10, 100, 250):
                page.goto(base_url, wait_until="networkidle")
                page.locator(".uv-file").first.wait_for(state="attached", timeout=20000)

                fpath = tmp / f"browser_{size_mb}mb.mp4"
                expected_hash = _make_mp4_file(fpath, size_mb)
                expected_size = fpath.stat().st_size

                t0 = time.perf_counter()
                page.locator(".uv-file").first.set_input_files(str(fpath))
                page.locator(".uv-status", has_text="Upload complete and verified.").first.wait_for(
                    timeout=300000
                )
                up_s = round(time.perf_counter() - t0, 2)

                obj_key = _find_latest_blob(svc, expected_size)
                dl_path = tmp / f"dl_{size_mb}mb.mp4"
                dl_hash = svc.stream_to_path(obj_key, dl_path, expected_size=expected_size)
                svc.delete_object(obj_key)
                fpath.unlink(missing_ok=True)
                dl_path.unlink(missing_ok=True)
                assert dl_hash == expected_hash, f"SHA-256 mismatch at {size_mb} MB"
                print(f"BROWSER_UPLOAD_OK: {size_mb}MB in {up_s}s, key={obj_key}, sha256_match=True")

            browser.close()

        after = svc.get_bucket_usage()
        print(f"BUCKET_AFTER_E2E: {after.object_count} objects, {after.total_bytes} bytes")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    main()
