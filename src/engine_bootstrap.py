"""Pinned release binary download and SHA-256 verification."""

from __future__ import annotations

import os
import stat
import urllib.request
from pathlib import Path

from src.config import AppConfig, PROJECT_ROOT
from src.validation import verify_binary_checksum


def resolve_or_fetch_footagefix(cfg: AppConfig) -> Path | None:
    """Return a verified FootageFix binary path, fetching from a pinned URL if configured.

    Never downloads an unpinned 'latest' URL: both `FOOTAGEFIX_RELEASE_URL` and
    `FOOTAGEFIX_SHA256` must be set to trigger a download.
    """
    if cfg.footagefix_bin is not None and cfg.footagefix_bin.is_file():
        if cfg.footagefix_sha256:
            if not verify_binary_checksum(cfg.footagefix_bin, cfg.footagefix_sha256):
                return None
        return cfg.footagefix_bin

    if not cfg.footagefix_release_url or not cfg.footagefix_sha256:
        return None

    # Reject unpinned 'latest' release URLs
    if "/releases/latest" in cfg.footagefix_release_url:
        return None

    target_dir = PROJECT_ROOT / "bin"
    target_dir.mkdir(parents=True, exist_ok=True)
    dest = target_dir / "footagefix"
    tmp_dest = target_dir / "footagefix.download"

    try:
        req = urllib.request.Request(
            cfg.footagefix_release_url,
            headers={"User-Agent": "video-repair-bootstrap/1.0"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp, tmp_dest.open("wb") as fh:
            while True:
                chunk = resp.read(1024 * 1024)
                if not chunk:
                    break
                fh.write(chunk)

        if not verify_binary_checksum(tmp_dest, cfg.footagefix_sha256):
            tmp_dest.unlink(missing_ok=True)
            return None

        tmp_dest.replace(dest)
        os.chmod(dest, os.stat(dest).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        return dest.resolve()
    except OSError:
        tmp_dest.unlink(missing_ok=True)
        return None
