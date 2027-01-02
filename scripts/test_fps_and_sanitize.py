#!/usr/bin/env python3
"""Focused regression test for:
  - Test E: 24 fps missing-moov + 30 fps reference (warns on fps mismatch, records output duration)
  - Tests H1/H2: all-zero files (safe refusal, zero internal CLI/engine leaks)
  - Tests I2/I3: MKV-as-MP4 and tiny invalid file (safe refusal, zero internal CLI/engine leaks)
"""

from __future__ import annotations

import json
import shutil
import struct
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

WORK = Path("/tmp/ff_reg_fps_sanitize")
PROF = WORK / "profile"


def strip_moov(src: Path, dst: Path) -> None:
    data = src.read_bytes()
    out = bytearray()
    off = 0
    while off + 8 <= len(data):
        sz, bt = struct.unpack(">I4s", data[off : off + 8])
        if sz == 1 and off + 16 <= len(data):
            sz = struct.unpack(">Q", data[off + 8 : off + 16])[0]
        elif sz == 0:
            sz = len(data) - off
        if sz < 8 or off + sz > len(data):
            break
        if bt != b"moov":
            out.extend(data[off : off + sz])
        off += sz
    dst.write_bytes(bytes(out))


def make_fixtures() -> dict[str, Path]:
    fx = WORK / "fixtures"
    shutil.rmtree(WORK, ignore_errors=True)
    fx.mkdir(parents=True, exist_ok=True)
    PROF.mkdir(parents=True, exist_ok=True)

    s24 = fx / "src_24fps_360p.mp4"
    s30 = fx / "src_30fps_360p.mp4"
    for rate, out in [(24, s24), (30, s30)]:
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error",
                "-f", "lavfi", "-i", f"testsrc2=duration=5:size=640x360:rate={rate}",
                "-f", "lavfi", "-i", "sine=frequency=440:duration=5:sample_rate=48000",
                "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-g", str(rate),
                "-c:a", "aac", "-ac", "2", "-ar", "48000", "-b:a", "128k",
                str(out),
            ],
            check=True,
        )

    dmg24 = fx / "dmg_24fps_360p_no_moov.mp4"
    strip_moov(s24, dmg24)

    zero_full = fx / "dmg_zero_full.mp4"
    zero_full.write_bytes(bytes(s24.stat().st_size))

    zero_1mb = fx / "dmg_zero_1mb.mp4"
    zero_1mb.write_bytes(bytes(1024 * 1024))

    mkv = fx / "dmg_mkv_as_mp4.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(s30), "-t", "2", "-c", "copy", "-f", "matroska", str(mkv)],
        check=True,
    )

    tiny = fx / "dmg_tiny_invalid.mp4"
    tiny.write_bytes(b"THIS IS NOT A VALID MP4 OR MOV VIDEO FILE CONTENT 1234567890!!!!")

    return {
        "ref_30": s30,
        "dmg_24": dmg24,
        "zero_full": zero_full,
        "zero_1mb": zero_1mb,
        "mkv": mkv,
        "tiny": tiny,
    }


def check_site(page, url: str, fx: dict[str, Path]) -> dict:
    out: dict = {"url": url}

    # H1, H2, I2, I3 — refusal & zero internal engine leaks
    for key in ("zero_full", "zero_1mb", "mkv", "tiny"):
        page.goto(url, wait_until="networkidle", timeout=60000)
        frm = next(f for f in page.frames if "/repair/" in f.url)
        frm.locator("#file-input").set_input_files(str(fx[key]))
        frm.wait_for_function("() => document.body.dataset.jobState === 'failed'", timeout=30000)
        banner = frm.locator("#diag-banner").inner_text()
        disabled = frm.eval_on_selector("#btn-repair", "el => el.disabled")
        assert disabled, f"{url} {key}: repair button should be disabled"
        assert "footagefix" not in banner.lower(), f"{url} {key}: internal engine leak: {banner}"
        out[key] = banner

    # E — 24 fps missing-moov + 30 fps reference
    page.goto(url, wait_until="networkidle", timeout=60000)
    frm = next(f for f in page.frames if "/repair/" in f.url)
    frm.evaluate("delete window.showSaveFilePicker;")
    frm.locator("#file-input").set_input_files(str(fx["dmg_24"]))
    frm.wait_for_function("() => document.body.dataset.jobState === 'ready'", timeout=30000)
    pre_ref_text = frm.locator("#ref-wrap").inner_text()
    assert "frame rate" in pre_ref_text.lower(), f"{url} E: missing pre-selection fps warning in #ref-wrap"

    frm.locator("#ref-input").set_input_files(str(fx["ref_30"]))
    page.wait_for_timeout(1500)
    ref_card = frm.locator("#ref-candidates").inner_text()
    assert "30 fps" in ref_card.lower(), f"{url} E: reference card missing fps metadata: {ref_card}"
    assert "frame rate" in ref_card.lower(), f"{url} E: reference card missing fps caveat: {ref_card}"

    frm.locator("#btn-repair").click()
    frm.wait_for_function("() => ['completed','failed'].includes(document.body.dataset.jobState)", timeout=60000)
    verify_banner = frm.locator("#verify-banner").inner_text()
    assert "playback speed" in verify_banner.lower(), f"{url} E: verify banner missing playback speed warning: {verify_banner}"

    dl_path = WORK / "e_export.mp4"
    with page.expect_download(timeout=60000) as dl:
        frm.locator("#btn-export").click()
    dl.value.save_as(str(dl_path))
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=r_frame_rate,codec_type", "-of", "json", str(dl_path)],
        capture_output=True, text=True, check=True,
    )
    pj = json.loads(probe.stdout)
    dur = float(pj["format"]["duration"])
    # Known limitation: 120 frames written with 30 fps reference -> ~4.01 s instead of 5.00 s
    assert 3.8 <= dur <= 4.2, f"{url} E: unexpected duration {dur}s (expected ~4.0s under 30 fps donor)"
    out["E_ref_card"] = ref_card
    out["E_verify_banner"] = verify_banner
    out["E_duration_s"] = dur
    return out


def main() -> int:
    urls = sys.argv[1:] or ["https://unspoolai.vercel.app/", "https://revora-tech.vercel.app/"]
    fx = make_fixtures()
    all_res = {}
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(str(PROF), headless=True, accept_downloads=True)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        for url in urls:
            all_res[url] = check_site(page, url, fx)
        ctx.close()
    print(json.dumps(all_res, indent=2))
    print("FPS_AND_SANITIZE_REGRESSION_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
