"""Application configuration and dependency discovery."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PINNED_FOOTAGEFIX_COMMIT = "3cdb49db2a41fdab7c03daf86c941d242476c39f"
SUPPORTED_EXTENSIONS = frozenset({".mp4", ".mov"})


@dataclass(frozen=True)
class AppConfig:
    footagefix_bin: Path | None
    ffmpeg_bin: Path | None
    ffprobe_bin: Path | None
    footagefix_sha256: str | None
    footagefix_release_url: str | None
    temp_root: Path
    max_upload_mb: int
    job_ttl_minutes: int
    diagnose_timeout_seconds: int
    repair_timeout_seconds: int
    decode_timeout_seconds: int
    max_concurrent_jobs: int

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


def _resolve_footagefix_bin() -> Path | None:
    env_bin = os.environ.get("FOOTAGEFIX_BIN")
    if env_bin:
        p = Path(env_bin).expanduser()
        if p.is_file():
            return p.resolve()

    candidates = [
        PROJECT_ROOT / "bin" / "footagefix",
        PROJECT_ROOT / "engine" / "footagefix" / "target" / "release" / "footagefix",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()

    which_bin = shutil.which("footagefix")
    return Path(which_bin).resolve() if which_bin else None


def _resolve_tool(env_names: tuple[str, ...], binary_name: str) -> Path | None:
    for env_name in env_names:
        val = os.environ.get(env_name)
        if val:
            p = Path(val).expanduser()
            if p.is_file():
                return p.resolve()
    found = shutil.which(binary_name)
    return Path(found).resolve() if found else None


def load_config() -> AppConfig:
    return AppConfig(
        footagefix_bin=_resolve_footagefix_bin(),
        ffmpeg_bin=_resolve_tool(("FFMPEG_BIN", "FOOTAGEFIX_FFMPEG"), "ffmpeg"),
        ffprobe_bin=_resolve_tool(("FFPROBE_BIN",), "ffprobe"),
        footagefix_sha256=os.environ.get("FOOTAGEFIX_SHA256") or None,
        footagefix_release_url=os.environ.get("FOOTAGEFIX_RELEASE_URL") or None,
        temp_root=Path(os.environ.get("VIDEO_REPAIR_TEMP_ROOT", "/tmp/video-repair")),
        max_upload_mb=int(os.environ.get("VIDEO_REPAIR_MAX_UPLOAD_MB", "100")),
        job_ttl_minutes=int(os.environ.get("VIDEO_REPAIR_TTL_MINUTES", "60")),
        diagnose_timeout_seconds=int(os.environ.get("VIDEO_REPAIR_DIAGNOSE_TIMEOUT", "30")),
        repair_timeout_seconds=int(os.environ.get("VIDEO_REPAIR_REPAIR_TIMEOUT", "300")),
        decode_timeout_seconds=int(os.environ.get("VIDEO_REPAIR_DECODE_TIMEOUT", "180")),
        max_concurrent_jobs=int(os.environ.get("VIDEO_REPAIR_MAX_CONCURRENT_JOBS", "2")),
    )
