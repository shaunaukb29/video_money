#!/usr/bin/env python3
"""Generate synthetic video test fixtures for FootageFix engine validation.

All fixtures are generated from FFmpeg test sources (testsrc2, sine) and
corrupted copies are derived separately without modifying healthy originals.
"""

from __future__ import annotations

import argparse
import os
import shutil
import struct
import subprocess
from pathlib import Path


def run_ffmpeg(args: list[str]) -> None:
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args]
    subprocess.run(cmd, check=True)


def find_mp4_box(data: bytes, box_type: bytes) -> tuple[int, int] | None:
    """Return (offset, size) of a top-level MP4 box, or None if not found."""
    pos = 0
    n = len(data)
    while pos + 8 <= n:
        size = struct.unpack(">I", data[pos : pos + 4])[0]
        kind = data[pos + 4 : pos + 8]
        if size == 1:
            if pos + 16 > n:
                break
            size = struct.unpack(">Q", data[pos + 8 : pos + 16])[0]
        elif size == 0:
            size = n - pos
        if size < 8 or pos + size > n:
            if kind == box_type:
                return (pos, n - pos)
            break
        if kind == box_type:
            return (pos, size)
        pos += size
    return None


def generate_fixtures(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Valid MP4 (default FFmpeg layout: ftyp + mdat + moov at end)
    valid_mp4 = out_dir / "valid.mp4"
    run_ffmpeg([
        "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30:duration=5",
        "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=5",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "main",
        "-c:a", "aac", "-b:a", "128k",
        str(valid_mp4),
    ])

    # 2. Valid faststart MP4 (ftyp + moov + mdat) for truncation-at-end test
    valid_faststart = out_dir / "valid_faststart.mp4"
    run_ffmpeg([
        "-i", str(valid_mp4),
        "-c", "copy", "-movflags", "+faststart",
        str(valid_faststart),
    ])

    # 3. Valid MOV
    valid_mov = out_dir / "valid.mov"
    run_ffmpeg([
        "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30:duration=5",
        "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=5",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "main",
        "-c:a", "aac", "-b:a", "128k",
        str(valid_mov),
    ])

    # 4. Matching healthy reference MP4 (same codec, resolution, fps, audio)
    ref_match = out_dir / "reference_matching.mp4"
    run_ffmpeg([
        "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30:duration=4",
        "-f", "lavfi", "-i", "sine=frequency=880:sample_rate=48000:duration=4",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "main",
        "-c:a", "aac", "-b:a", "128k",
        str(ref_match),
    ])

    # 5. Incompatible reference MP4 (different resolution, fps, codec)
    ref_incompat = out_dir / "reference_incompatible.mp4"
    run_ffmpeg([
        "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=24:duration=4",
        "-f", "lavfi", "-i", "sine=frequency=660:sample_rate=44100:duration=4",
        "-c:v", "libx265", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "96k",
        str(ref_incompat),
    ])

    # 6. Truncated MP4 (moov at start, last 30% of mdat cut off -> remuxable)
    fast_bytes = valid_faststart.read_bytes()
    trunc_end = out_dir / "truncated_end.mp4"
    trunc_len = int(len(fast_bytes) * 0.70)
    trunc_end.write_bytes(fast_bytes[:trunc_len])

    # 7. Missing moov MP4 (moov at end stripped off -> needs generic_scan + reference)
    raw_mp4_bytes = valid_mp4.read_bytes()
    moov_box = find_mp4_box(raw_mp4_bytes, b"moov")
    missing_moov = out_dir / "missing_moov.mp4"
    if moov_box is not None:
        moov_offset, _ = moov_box
        # Also trim a few bytes off mdat tail to simulate interrupted recording
        missing_moov.write_bytes(raw_mp4_bytes[:moov_offset])
    else:
        missing_moov.write_bytes(raw_mp4_bytes[: int(len(raw_mp4_bytes) * 0.85)])

    # 8. Damaged moov MP4 (zero out part of moov box in faststart file)
    damaged_moov = out_dir / "damaged_moov.mp4"
    dmg_bytes = bytearray(fast_bytes)
    moov_fast = find_mp4_box(fast_bytes, b"moov")
    if moov_fast is not None:
        m_off, m_size = moov_fast
        corrupt_start = m_off + 16
        corrupt_end = min(m_off + m_size, corrupt_start + min(128, m_size // 2))
        for i in range(corrupt_start, corrupt_end):
            dmg_bytes[i] = 0
    damaged_moov.write_bytes(bytes(dmg_bytes))

    # 9. Renamed non-video file
    non_video = out_dir / "renamed_non_video.mp4"
    non_video.write_text("This is plain text, not an MP4 video file.\n" * 20, encoding="utf-8")

    # 10. Empty (0-byte) file
    empty_file = out_dir / "empty.mp4"
    empty_file.write_bytes(b"")

    # 11. Audio-only MP4
    audio_only = out_dir / "audio_only.mp4"
    run_ffmpeg([
        "-f", "lavfi", "-i", "sine=frequency=523:sample_rate=48000:duration=4",
        "-c:a", "aac", "-b:a", "128k",
        str(audio_only),
    ])

    print(f"Generated {len(list(out_dir.iterdir()))} fixtures in {out_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Create synthetic video test fixtures.")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("/tmp/footagefix_validation_fixtures"),
        help="Output directory for generated fixtures.",
    )
    args = parser.parse_args()
    generate_fixtures(args.out_dir)


if __name__ == "__main__":
    main()
