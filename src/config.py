"""Application configuration, R2 settings, and dependency discovery."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PINNED_FOOTAGEFIX_COMMIT = "3cdb49db2a41fdab7c03daf86c941d242476c39f"
SUPPORTED_EXTENSIONS = frozenset({".mp4", ".mov"})


def _get_setting(key: str, default: str | None = None) -> str | None:
    """Read a setting from environment variables, falling back to Streamlit secrets."""
    env_val = os.environ.get(key)
    if env_val is not None and env_val != "":
        return env_val
    try:
        import streamlit as st

        if key in st.secrets:
            val = st.secrets[key]
            return str(val) if val is not None else default
    except Exception:
        pass
    return default


@dataclass(frozen=True)
class R2Config:
    account_id: str | None
    access_key_id: str | None
    secret_access_key: str | None
    bucket_name: str | None
    chunk_size_mb: int = 16
    max_upload_mb: int = 1024
    max_reference_upload_mb: int = 200
    max_concurrent_parts: int = 3
    retry_attempts: int = 3
    presigned_url_expiry_seconds: int = 21600

    @property
    def is_configured(self) -> bool:
        return all(
            bool(v)
            for v in (
                self.account_id,
                self.access_key_id,
                self.secret_access_key,
                self.bucket_name,
            )
        )

    @property
    def endpoint_url(self) -> str | None:
        if not self.account_id:
            return None
        return f"https://{self.account_id}.r2.cloudflarestorage.com"

    @property
    def chunk_size_bytes(self) -> int:
        return self.chunk_size_mb * 1024 * 1024

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def max_reference_upload_bytes(self) -> int:
        return self.max_reference_upload_mb * 1024 * 1024


@dataclass(frozen=True)
class UpstashConfig:
    token: str | None
    max_upload_mb: int = 1024
    max_reference_upload_mb: int = 200
    multipart_threshold_mb: int = 16
    free_tier_storage_mb: int = 1024
    upload_endpoint: str = "/api/upload"

    @property
    def is_configured(self) -> bool:
        return bool(self.token and self.token.strip())

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def max_reference_upload_bytes(self) -> int:
        return self.max_reference_upload_mb * 1024 * 1024

    @property
    def free_tier_storage_bytes(self) -> int:
        return self.free_tier_storage_mb * 1024 * 1024


@dataclass(frozen=True)
class AppConfig:
    footagefix_bin: Path | None
    ffmpeg_bin: Path | None
    ffprobe_bin: Path | None
    footagefix_sha256: str | None
    footagefix_release_url: str | None
    temp_root: Path
    max_upload_mb: int
    max_processing_mb: int
    job_ttl_minutes: int
    diagnose_timeout_seconds: int
    repair_timeout_seconds: int
    decode_timeout_seconds: int
    max_concurrent_jobs: int
    r2: R2Config
    upstash: UpstashConfig

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def max_processing_bytes(self) -> int:
        return self.max_processing_mb * 1024 * 1024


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


def load_r2_config() -> R2Config:
    return R2Config(
        account_id=_get_setting("CLOUDFLARE_ACCOUNT_ID"),
        access_key_id=_get_setting("R2_ACCESS_KEY_ID"),
        secret_access_key=_get_setting("R2_SECRET_ACCESS_KEY"),
        bucket_name=_get_setting("R2_BUCKET_NAME"),
        chunk_size_mb=int(_get_setting("CHUNK_SIZE_MB", "16") or "16"),
        max_upload_mb=int(_get_setting("MAX_UPLOAD_MB", "1024") or "1024"),
        max_reference_upload_mb=int(_get_setting("MAX_REFERENCE_UPLOAD_MB", "200") or "200"),
        max_concurrent_parts=int(_get_setting("MAX_CONCURRENT_PARTS", "3") or "3"),
        retry_attempts=int(_get_setting("RETRY_ATTEMPTS", "3") or "3"),
        presigned_url_expiry_seconds=int(
            _get_setting("PRESIGNED_URL_EXPIRY_SECONDS", "21600") or "21600"
        ),
    )


def load_upstash_config() -> UpstashConfig:
    return UpstashConfig(
        token=_get_setting("UPSTASH_BLOB_TOKEN"),
        max_upload_mb=int(_get_setting("MAX_UPLOAD_MB", "1024") or "1024"),
        max_reference_upload_mb=int(_get_setting("MAX_REFERENCE_UPLOAD_MB", "200") or "200"),
        multipart_threshold_mb=int(_get_setting("UPSTASH_MULTIPART_MB", "16") or "16"),
        free_tier_storage_mb=int(_get_setting("UPSTASH_FREE_TIER_STORAGE_MB", "1024") or "1024"),
        upload_endpoint=_get_setting("UPSTASH_UPLOAD_ENDPOINT", "/api/upload") or "/api/upload",
    )


def load_config() -> AppConfig:
    max_proc = int(_get_setting("MAX_PROCESSING_MB", "100") or "100")
    max_up = int(_get_setting("VIDEO_REPAIR_MAX_UPLOAD_MB", str(max_proc)) or str(max_proc))
    return AppConfig(
        footagefix_bin=_resolve_footagefix_bin(),
        ffmpeg_bin=_resolve_tool(("FFMPEG_BIN", "FOOTAGEFIX_FFMPEG"), "ffmpeg"),
        ffprobe_bin=_resolve_tool(("FFPROBE_BIN",), "ffprobe"),
        footagefix_sha256=_get_setting("FOOTAGEFIX_SHA256"),
        footagefix_release_url=_get_setting("FOOTAGEFIX_RELEASE_URL"),
        temp_root=Path(_get_setting("VIDEO_REPAIR_TEMP_ROOT", "/tmp/video-repair") or "/tmp/video-repair"),
        max_upload_mb=max_up,
        max_processing_mb=max_proc,
        job_ttl_minutes=int(_get_setting("VIDEO_REPAIR_TTL_MINUTES", "60") or "60"),
        diagnose_timeout_seconds=int(_get_setting("VIDEO_REPAIR_DIAGNOSE_TIMEOUT", "30") or "30"),
        repair_timeout_seconds=int(_get_setting("VIDEO_REPAIR_REPAIR_TIMEOUT", "300") or "300"),
        decode_timeout_seconds=int(_get_setting("VIDEO_REPAIR_DECODE_TIMEOUT", "180") or "180"),
        max_concurrent_jobs=int(_get_setting("VIDEO_REPAIR_MAX_CONCURRENT_JOBS", "1") or "1"),
        r2=load_r2_config(),
        upstash=load_upstash_config(),
    )
