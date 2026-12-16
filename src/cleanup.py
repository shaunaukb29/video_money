"""Temporary job directory cleanup and TTL enforcement."""

from __future__ import annotations

import shutil
import time
from pathlib import Path

_LAST_ACTIVE_FILE = ".last_active"
_LOCK_FILE = ".active.lock"


def _last_activity_timestamp(job_dir: Path) -> float:
    marker = job_dir / _LAST_ACTIVE_FILE
    if marker.is_file():
        try:
            return float(marker.read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            pass
    try:
        return job_dir.stat().st_mtime
    except OSError:
        return 0.0


def cleanup_job(job_dir: Path) -> bool:
    """Delete a single job directory if it exists."""
    if not job_dir.exists() or not job_dir.is_dir():
        return False
    shutil.rmtree(job_dir, ignore_errors=True)
    return not job_dir.exists()


def cleanup_expired_jobs(
    temp_root: Path,
    ttl_minutes: int,
    exclude_job_id: str | None = None,
    now: float | None = None,
) -> list[str]:
    """Remove abandoned job directories older than `ttl_minutes`."""
    if not temp_root.exists() or not temp_root.is_dir():
        return []

    current_time = now if now is not None else time.time()
    ttl_seconds = max(1, ttl_minutes) * 60
    removed: list[str] = []

    for entry in temp_root.iterdir():
        if not entry.is_dir():
            continue
        if exclude_job_id and entry.name == exclude_job_id:
            continue
        lock_file = entry / _LOCK_FILE
        if lock_file.exists():
            # Respect active jobs unless lock itself is stale (> 2x TTL)
            try:
                lock_age = current_time - lock_file.stat().st_mtime
                if lock_age < ttl_seconds * 2:
                    continue
            except OSError:
                continue

        age = current_time - _last_activity_timestamp(entry)
        if age >= ttl_seconds:
            if cleanup_job(entry):
                removed.append(entry.name)

    return removed
