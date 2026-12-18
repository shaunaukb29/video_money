"""Upstash Blob upload handler, streaming retrieval, and free-tier usage tracking."""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel
from upstash_blob import (
    AsyncBucket,
    AsyncUploadHandler,
    BeforeUploadArgs,
    BeforeUploadResult,
    BlobError,
    Bucket,
    UploadCompleteArgs,
    UploadErrorArgs,
    UploadRoute,
)

from src.config import SUPPORTED_EXTENSIONS, UpstashConfig
from src.storage import sanitize_filename

_ALLOWED_PREFIXES = ("incoming/", "reference/")
_ALLOWED_CONTENT_TYPES = (
    "video/mp4",
    "video/quicktime",
    "application/octet-stream",
)
_JOB_ID_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")


class UploadInput(BaseModel):
    job_id: str = ""
    category: str = "main"


class UpstashStorageError(RuntimeError):
    """Raised on Upstash Blob validation, upload, or retrieval errors."""


@dataclass(frozen=True)
class RecordedUpload:
    job_id: str
    category: str
    object_key: str
    original_filename: str
    size: int
    etag: str
    content_type: str
    uploaded_at: str


@dataclass(frozen=True)
class BucketUsage:
    object_count: int
    total_bytes: int
    limit_bytes: int

    @property
    def remaining_bytes(self) -> int:
        return max(0, self.limit_bytes - self.total_bytes)

    @property
    def utilization_pct(self) -> float:
        if self.limit_bytes <= 0:
            return 0.0
        return round((self.total_bytes / self.limit_bytes) * 100.0, 2)


class UploadRegistry:
    """Thread-safe registry of server-verified Upstash upload completions."""

    def __init__(self, state_file: Path | None = None) -> None:
        self._lock = threading.Lock()
        self._records: dict[str, RecordedUpload] = {}
        self._reservations: dict[str, tuple[int, float]] = {}  # path -> (bytes, expires_at)
        self._state_file = state_file

    def reserve(self, object_key: str, size_bytes: int, ttl_seconds: int = 3600) -> None:
        with self._lock:
            self._prune_reservations()
            self._reservations[object_key] = (size_bytes, time.time() + ttl_seconds)

    def release_reservation(self, object_key: str) -> None:
        with self._lock:
            self._reservations.pop(object_key, None)

    def reserved_bytes(self) -> int:
        with self._lock:
            self._prune_reservations()
            return sum(sz for sz, _ in self._reservations.values())

    def _prune_reservations(self) -> None:
        now = time.time()
        expired = [k for k, (_, exp) in self._reservations.items() if exp <= now]
        for k in expired:
            self._reservations.pop(k, None)

    def record(self, item: RecordedUpload) -> None:
        with self._lock:
            self._records[item.object_key] = item
            self._persist()

    def get(self, object_key: str) -> RecordedUpload | None:
        with self._lock:
            if object_key in self._records:
                return self._records[object_key]
            self._load()
            return self._records.get(object_key)

    def remove(self, object_key: str) -> None:
        with self._lock:
            self._records.pop(object_key, None)
            self._persist()

    def _persist(self) -> None:
        if self._state_file is None:
            return
        self._state_file.parent.mkdir(parents=True, exist_ok=True)
        payload = {k: vars(v) for k, v in self._records.items()}
        self._state_file.write_text(json.dumps(payload), encoding="utf-8")

    def _load(self) -> None:
        if self._state_file is None or not self._state_file.is_file():
            return
        try:
            raw = json.loads(self._state_file.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for k, v in raw.items():
                    if isinstance(v, dict):
                        self._records[k] = RecordedUpload(**v)
        except (OSError, ValueError, TypeError):
            pass


def _validate_object_key(object_key: str) -> str:
    if not object_key or ".." in object_key or object_key.startswith("/"):
        raise UpstashStorageError("Invalid Upstash object key.")
    if not object_key.startswith(_ALLOWED_PREFIXES):
        raise UpstashStorageError("Upstash object key prefix is not permitted.")
    return object_key


class UpstashBlobService:
    """Server-side Upstash Blob integration for direct browser uploads and streaming reads."""

    def __init__(
        self,
        cfg: UpstashConfig,
        registry: UploadRegistry | None = None,
        bucket: Bucket | None = None,
        async_bucket: AsyncBucket | None = None,
    ) -> None:
        self.cfg = cfg
        if not cfg.is_configured or not cfg.token:
            raise UpstashStorageError("UPSTASH_BLOB_TOKEN is not configured.")
        self.registry = registry or UploadRegistry()
        self.bucket = bucket if bucket is not None else Bucket(cfg.token)
        self.async_bucket = async_bucket if async_bucket is not None else AsyncBucket(cfg.token)

    def get_bucket_usage(self) -> BucketUsage:
        total_bytes = 0
        count = 0
        cursor: str | None = None
        while True:
            page = self.bucket.list(limit=1000, cursor=cursor)
            for blob in page.blobs:
                count += 1
                total_bytes += int(blob.size)
            if not page.cursor:
                break
            cursor = page.cursor
        return BucketUsage(
            object_count=count,
            total_bytes=total_bytes,
            limit_bytes=self.cfg.free_tier_storage_bytes,
        )

    def build_upload_handler(self) -> AsyncUploadHandler:
        """Create the official Upstash AsyncUploadHandler with main & reference routes."""
        multipart_threshold = f"{self.cfg.multipart_threshold_mb}mb"

        def _make_before_upload(category: str, max_bytes: int):
            async def on_before_upload(args: BeforeUploadArgs) -> BeforeUploadResult:
                safe_name = sanitize_filename(args.file.name)
                ext = Path(safe_name).suffix.lower()
                if ext not in SUPPORTED_EXTENSIONS:
                    raise ValueError(
                        f"Unsupported file extension '{ext}'. Only MP4 and MOV are supported."
                    )
                if args.file.size <= 0:
                    raise ValueError("File is empty (0 bytes).")
                if args.file.size > max_bytes:
                    raise ValueError(
                        f"File size exceeds {category} upload limit of "
                        f"{max_bytes // (1024 * 1024)} MB."
                    )

                if isinstance(args.input, BaseModel):
                    raw_job_id = str(getattr(args.input, "job_id", "") or "")
                elif isinstance(args.input, dict):
                    raw_job_id = str(args.input.get("job_id") or "")
                else:
                    raw_job_id = ""
                job_id = raw_job_id if _JOB_ID_RE.match(raw_job_id) else secrets.token_hex(12)

                prefix = "incoming" if category == "main" else "reference"
                object_path = f"{prefix}/{job_id}/{secrets.token_hex(12)}{ext}"

                # Free-tier bucket storage guard: account for stored + in-flight bytes
                usage = self.get_bucket_usage()
                in_flight = self.registry.reserved_bytes()
                projected = usage.total_bytes + in_flight + int(args.file.size)
                if projected > self.cfg.free_tier_storage_bytes:
                    raise ValueError(
                        "Temporary cloud upload storage is currently full "
                        f"({usage.total_bytes // (1024 * 1024)} MB used, "
                        f"{in_flight // (1024 * 1024)} MB in progress, "
                        f"{self.cfg.free_tier_storage_mb} MB limit). "
                        "Please wait for active jobs to finish and try again."
                    )
                self.registry.reserve(object_path, int(args.file.size))

                return BeforeUploadResult(
                    path=object_path,
                    cache="no-store",
                    content_types=_ALLOWED_CONTENT_TYPES,
                    max_size=max_bytes,
                    metadata={
                        "job_id": job_id,
                        "category": category,
                    },
                    state={
                        "job_id": job_id,
                        "category": category,
                        "original_filename": safe_name,
                    },
                )

            return on_before_upload

        async def on_upload_complete(args: UploadCompleteArgs) -> dict[str, Any]:
            state = args.state if isinstance(args.state, dict) else {}
            job_id = str(state.get("job_id") or args.metadata.get("job_id") or "")
            category = str(state.get("category") or args.metadata.get("category") or args.route)
            original_filename = str(state.get("original_filename") or sanitize_filename(args.file.name))

            recorded = RecordedUpload(
                job_id=job_id,
                category=category,
                object_key=args.path,
                original_filename=original_filename,
                size=int(args.size),
                etag=str(args.etag),
                content_type=str(args.content_type),
                uploaded_at=args.uploaded_at.isoformat(),
            )
            self.registry.release_reservation(args.path)
            self.registry.record(recorded)
            return {
                "job_id": job_id,
                "category": category,
                "object_key": args.path,
                "original_filename": original_filename,
                "size": int(args.size),
                "etag": str(args.etag),
            }

        async def on_error(args: UploadErrorArgs) -> dict[str, str]:
            if args.path:
                self.registry.release_reservation(args.path)
            return {"error": str(args.error)}

        routes = {
            "main": UploadRoute(
                content_types=_ALLOWED_CONTENT_TYPES,
                max_size=self.cfg.max_upload_bytes,
                multipart=multipart_threshold,
                input=UploadInput,
                on_before_upload=_make_before_upload("main", self.cfg.max_upload_bytes),
                on_upload_complete=on_upload_complete,
                on_error=on_error,
            ),
            "reference": UploadRoute(
                content_types=_ALLOWED_CONTENT_TYPES,
                max_size=self.cfg.max_reference_upload_bytes,
                multipart=multipart_threshold,
                input=UploadInput,
                on_before_upload=_make_before_upload("reference", self.cfg.max_reference_upload_bytes),
                on_upload_complete=on_upload_complete,
                on_error=on_error,
            ),
        }

        return AsyncUploadHandler(
            bucket=self.async_bucket,
            multipart=multipart_threshold,
            routes=routes,
        )

    def stream_to_path(
        self,
        object_key: str,
        dest_path: Path,
        expected_size: int | None = None,
    ) -> str:
        """Stream an Upstash Blob object to local disk and return its SHA-256 hex digest."""
        _validate_object_key(object_key)
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        digest = hashlib.sha256()
        written = 0
        try:
            with self.bucket.stream(object_key) as blob:
                with dest_path.open("wb") as fh:
                    for chunk in blob.iter_bytes():
                        if not chunk:
                            continue
                        fh.write(chunk)
                        digest.update(chunk)
                        written += len(chunk)
        except (BlobError, OSError) as exc:
            dest_path.unlink(missing_ok=True)
            raise UpstashStorageError(f"Failed to stream object from Upstash Blob: {exc}") from exc

        if expected_size is not None and written != expected_size:
            dest_path.unlink(missing_ok=True)
            raise UpstashStorageError(
                f"Downloaded size mismatch: expected {expected_size} bytes, got {written} bytes."
            )
        return digest.hexdigest()

    def delete_object(self, object_key: str) -> None:
        _validate_object_key(object_key)
        try:
            self.bucket.delete(object_key)
        except BlobError:
            pass
        self.registry.remove(object_key)

    def cleanup_expired_objects(self, ttl_minutes: int = 60) -> int:
        """Delete abandoned incoming/reference objects older than `ttl_minutes`."""
        cutoff = time.time() - max(1, ttl_minutes) * 60
        to_delete: list[str] = []
        cursor: str | None = None
        while True:
            page = self.bucket.list(limit=1000, cursor=cursor)
            for blob in page.blobs:
                if not blob.path.startswith(_ALLOWED_PREFIXES):
                    continue
                uploaded_dt = blob.uploaded_at
                if uploaded_dt.tzinfo is None:
                    uploaded_dt = uploaded_dt.replace(tzinfo=timezone.utc)
                if uploaded_dt.timestamp() < cutoff:
                    to_delete.append(blob.path)
            if not page.cursor:
                break
            cursor = page.cursor

        if to_delete:
            self.bucket.delete(to_delete)
            for key in to_delete:
                self.registry.remove(key)
        return len(to_delete)
