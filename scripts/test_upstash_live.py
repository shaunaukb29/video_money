#!/usr/bin/env python3
"""Live Upstash Blob integration test (10 MB, 100 MB, 250 MB + full repair flow).

Reads UPSTASH_BLOB_TOKEN from .streamlit/secrets.toml or environment via load_config().
Never logs or prints the token. Always deletes test objects after verification.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import load_config
from src.diagnostics import RecoveryState, run_diagnosis
from src.repair.base import RepairRequest
from src.repair.footagefix import FootageFixEngine
from src.reporting import validate_recovered_output
from src.storage import JobWorkspace
from src.upstash_storage import UploadRegistry, UpstashBlobService


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def test_size_roundtrip(svc: UpstashBlobService, size_mb: int, tmp_dir: Path) -> dict:
    src = tmp_dir / f"test_{size_mb}mb.mp4"
    dst = tmp_dir / f"dl_{size_mb}mb.mp4"
    # Valid MP4 ftyp header + random payload so it is incompressible & realistic
    header = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom"
    remaining = size_mb * 1024 * 1024 - len(header)
    with src.open("wb") as fh:
        fh.write(header)
        chunk_1m = os.urandom(1024 * 1024)
        while remaining >= len(chunk_1m):
            fh.write(chunk_1m)
            remaining -= len(chunk_1m)
        if remaining > 0:
            fh.write(os.urandom(remaining))

    src_hash = _sha256(src)
    key = f"incoming/live_test_{size_mb}mb_{int(time.time())}.mp4"

    t0 = time.perf_counter()
    blob = svc.bucket.put(
        key,
        src,
        content_type="video/mp4",
        multipart="16mb" if size_mb >= 16 else False,
    )
    up_s = round(time.perf_counter() - t0, 2)

    t1 = time.perf_counter()
    dl_hash = svc.stream_to_path(key, dst, expected_size=src.stat().st_size)
    dl_s = round(time.perf_counter() - t1, 2)

    svc.delete_object(key)
    src.unlink(missing_ok=True)
    dst.unlink(missing_ok=True)

    assert dl_hash == src_hash, f"SHA-256 mismatch for {size_mb} MB"
    return {
        "size_mb": size_mb,
        "upload_s": up_s,
        "download_s": dl_s,
        "etag": blob.etag,
        "sha256_match": True,
    }


def test_full_repair_flow(svc: UpstashBlobService, tmp_dir: Path) -> dict:
    cfg = load_config()
    engine = FootageFixEngine(cfg.footagefix_bin, cfg.ffmpeg_bin)
    assert engine.is_available(), "FootageFix binary unavailable"

    healthy = tmp_dir / "healthy.mp4"
    trunc = tmp_dir / "truncated.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30:duration=4",
            "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=4",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart",
            str(healthy),
        ],
        check=True,
    )
    raw = healthy.read_bytes()
    trunc.write_bytes(raw[: int(len(raw) * 0.70)])
    orig_hash = _sha256(trunc)

    key = f"incoming/live_repair_{int(time.time())}.mp4"
    svc.bucket.put(key, trunc, content_type="video/mp4")

    ws = JobWorkspace.create(tmp_dir / "ws")
    local_in = ws.input_dir / "truncated.mp4"
    dl_hash = svc.stream_to_path(key, local_in, expected_size=trunc.stat().st_size)
    svc.delete_object(key)
    assert dl_hash == orig_hash

    diag = run_diagnosis(
        input_path=local_in,
        engine=engine,
        ffprobe_bin=cfg.ffprobe_bin,
        max_upload_bytes=cfg.max_processing_bytes,
        has_reference=False,
    )
    assert diag.state == RecoveryState.REPAIRABLE, diag.state

    out_p = ws.output_dir / "truncated_repaired.mp4"
    rep = engine.repair(RepairRequest(input_path=local_in, output_path=out_p))
    val = validate_recovered_output(
        workspace=ws,
        output_path=rep.output_path,
        repair_result=rep,
        original_media=diag.media_info,
        ffprobe_bin=cfg.ffprobe_bin,
        ffmpeg_bin=cfg.ffmpeg_bin,
    )
    assert val.output_exists and val.decode_result and val.decode_result.passed
    return {
        "diag_state": diag.state.value,
        "val_state": val.state.value,
        "decode_passed": val.decode_result.passed,
        "output_bytes": val.output_size_bytes,
    }


def main() -> None:
    cfg = load_config()
    if not cfg.upstash.is_configured:
        raise SystemExit("UPSTASH_BLOB_TOKEN not configured.")

    reg = UploadRegistry()
    svc = UpstashBlobService(cfg.upstash, registry=reg)
    before = svc.get_bucket_usage()
    print(f"Bucket before: {before.object_count} objects, {before.total_bytes} bytes")

    with tempfile.TemporaryDirectory(prefix="upstash_live_") as td:
        tmp = Path(td)
        for sz in (10, 100, 250):
            res = test_size_roundtrip(svc, sz, tmp)
            print("ROUNDTRIP_OK:", res)

        repair_res = test_full_repair_flow(svc, tmp)
        print("REPAIR_FLOW_OK:", repair_res)

    after = svc.get_bucket_usage()
    print(f"Bucket after: {after.object_count} objects, {after.total_bytes} bytes")


if __name__ == "__main__":
    main()
