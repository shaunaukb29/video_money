#!/usr/bin/env python3
"""Verify runtime dependencies for the Free Online Video Repair app."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import load_config
from src.repair.footagefix import FootageFixEngine


def main() -> int:
    cfg = load_config()
    engine = FootageFixEngine(
        binary_path=cfg.footagefix_bin,
        ffmpeg_path=cfg.ffmpeg_bin,
        expected_sha256=cfg.footagefix_sha256,
    )

    checks = {
        "footagefix_bin": str(cfg.footagefix_bin) if cfg.footagefix_bin else None,
        "footagefix_available": engine.is_available(),
        "footagefix_version": engine.version(),
        "ffmpeg_bin": str(cfg.ffmpeg_bin) if cfg.ffmpeg_bin else None,
        "ffprobe_bin": str(cfg.ffprobe_bin) if cfg.ffprobe_bin else None,
    }
    for k, v in checks.items():
        print(f"{k}: {v}")

    if not (checks["footagefix_available"] and checks["ffmpeg_bin"] and checks["ffprobe_bin"]):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
