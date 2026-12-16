"""Isolated per-job temporary storage and filename sanitization."""

from __future__ import annotations

import re
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from src.config import SUPPORTED_EXTENSIONS

_UNSAFE_CHARS_RE = re.compile(r"[^A-Za-z0-9._-]+")
_LAST_ACTIVE_FILE = ".last_active"
_LOCK_FILE = ".active.lock"


def sanitize_filename(filename: str, default_ext: str = ".mp4") -> str:
    """Return a safe single-segment filename without directory traversal."""
    base = Path(filename.replace("\\", "/")).name.strip()
    if not base or base in {".", ".."}:
        return f"video{default_ext}"

    stem = Path(base).stem
    ext = Path(base).suffix.lower()

    safe_stem = _UNSAFE_CHARS_RE.sub("_", stem).strip("._-") or "video"
    safe_stem = safe_stem[:80]

    if ext not in SUPPORTED_EXTENSIONS:
        ext = re.sub(r"[^a-z0-9.]", "", ext)[:10] or default_ext
    return f"{safe_stem}{ext}"


def build_repaired_filename(original_filename: str, out_ext: str = ".mp4") -> str:
    """Generate `<stem>_repaired<ext>` without modifying the original name."""
    safe = sanitize_filename(original_filename, default_ext=out_ext)
    stem = Path(safe).stem
    return f"{stem}_repaired{out_ext}"


@dataclass(frozen=True)
class JobWorkspace:
    job_id: str
    root: Path
    input_dir: Path
    reference_dir: Path
    output_dir: Path
    logs_dir: Path

    @classmethod
    def create(cls, temp_root: Path, job_id: str | None = None) -> JobWorkspace:
        jid = job_id or uuid.uuid4().hex
        if not re.fullmatch(r"[A-Za-z0-9_-]{8,64}", jid):
            raise ValueError("Invalid job identifier.")
        root = (temp_root / jid).resolve()
        input_dir = root / "input"
        reference_dir = root / "reference"
        output_dir = root / "output"
        logs_dir = root / "logs"
        for d in (root, input_dir, reference_dir, output_dir, logs_dir):
            d.mkdir(parents=True, exist_ok=True)
        ws = cls(
            job_id=jid,
            root=root,
            input_dir=input_dir,
            reference_dir=reference_dir,
            output_dir=output_dir,
            logs_dir=logs_dir,
        )
        ws.touch()
        return ws

    def touch(self) -> None:
        marker = self.root / _LAST_ACTIVE_FILE
        marker.write_text(str(time.time()), encoding="utf-8")

    def acquire_lock(self) -> Path:
        lock_path = self.root / _LOCK_FILE
        lock_path.write_text(str(time.time()), encoding="utf-8")
        self.touch()
        return lock_path

    def release_lock(self) -> None:
        lock_path = self.root / _LOCK_FILE
        if lock_path.exists():
            lock_path.unlink()
        self.touch()

    def is_within_workspace(self, path: Path) -> bool:
        try:
            resolved = path.resolve()
            resolved.relative_to(self.root.resolve())
            return True
        except ValueError:
            return False

    def save_stream(
        self,
        stream: BinaryIO,
        original_filename: str,
        role: str = "input",
        max_bytes: int | None = None,
    ) -> Path:
        if role == "input":
            target_dir = self.input_dir
        elif role == "reference":
            target_dir = self.reference_dir
        else:
            raise ValueError(f"Unsupported role: {role}")

        safe_name = sanitize_filename(original_filename)
        dest = (target_dir / safe_name).resolve()
        if not self.is_within_workspace(dest):
            raise ValueError("Resolved destination escapes job workspace.")

        if hasattr(stream, "seek"):
            stream.seek(0)

        written = 0
        chunk_size = 1024 * 1024  # 1 MiB
        with dest.open("wb") as fh:
            while True:
                chunk = stream.read(chunk_size)
                if not chunk:
                    break
                written += len(chunk)
                if max_bytes is not None and written > max_bytes:
                    fh.close()
                    dest.unlink(missing_ok=True)
                    raise ValueError(
                        f"File exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB."
                    )
                fh.write(chunk)

        self.touch()
        return dest
