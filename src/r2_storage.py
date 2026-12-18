"""Cloudflare R2 S3-compatible multipart upload, verification, and cleanup."""

from __future__ import annotations

import hashlib
import math
import secrets
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import boto3
from boto3.s3.transfer import TransferConfig
from botocore.config import Config as BotoConfig
from botocore.exceptions import BotoCoreError, ClientError

from src.config import R2Config, SUPPORTED_EXTENSIONS
from src.storage import sanitize_filename

R2_MIN_PART_SIZE_BYTES = 5 * 1024 * 1024  # 5 MiB
R2_MAX_PART_SIZE_BYTES = 5 * 1024 * 1024 * 1024  # 5 GiB
R2_MAX_PARTS = 10_000
_ALLOWED_PREFIXES = ("incoming/", "reference/", "output/")


class R2StorageError(RuntimeError):
    """Raised when an R2 operation or multipart validation fails."""


@dataclass(frozen=True)
class UploadSession:
    job_id: str
    object_key: str
    upload_id: str
    original_filename: str
    expected_size: int
    content_type: str
    part_size: int
    total_parts: int
    expires_at: float
    category: str  # "main" or "reference"

    def is_expired(self, now: float | None = None) -> bool:
        return (now if now is not None else time.time()) >= self.expires_at


def create_r2_client(cfg: R2Config) -> Any:
    """Create a boto3 S3 client configured for Cloudflare R2."""
    if not cfg.is_configured or not cfg.endpoint_url:
        raise R2StorageError("Cloudflare R2 credentials are not configured.")
    return boto3.client(
        "s3",
        endpoint_url=cfg.endpoint_url,
        aws_access_key_id=cfg.access_key_id,
        aws_secret_access_key=cfg.secret_access_key,
        region_name="auto",
        config=BotoConfig(signature_version="s3v4"),
    )


def _validate_object_key(object_key: str) -> str:
    if not object_key or ".." in object_key or object_key.startswith("/"):
        raise R2StorageError("Invalid object key.")
    if not object_key.startswith(_ALLOWED_PREFIXES):
        raise R2StorageError("Object key prefix is not permitted.")
    return object_key


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class R2StorageService:
    """Manages direct-to-R2 multipart uploads, verification, retrieval, and cleanup."""

    def __init__(self, cfg: R2Config, client: Any | None = None) -> None:
        self.cfg = cfg
        if not cfg.bucket_name:
            raise R2StorageError("R2_BUCKET_NAME is not configured.")
        self.bucket = cfg.bucket_name
        self.client = client if client is not None else create_r2_client(cfg)

    def initiate_multipart_upload(
        self,
        original_filename: str,
        file_size: int,
        content_type: str = "video/mp4",
        category: str = "main",
        job_id: str | None = None,
    ) -> UploadSession:
        if category not in {"main", "reference"}:
            raise R2StorageError(f"Invalid upload category: {category}")
        if file_size <= 0:
            raise R2StorageError("File size must be greater than 0 bytes.")

        max_bytes = (
            self.cfg.max_upload_bytes
            if category == "main"
            else self.cfg.max_reference_upload_bytes
        )
        if file_size > max_bytes:
            raise R2StorageError(
                f"File size ({file_size} bytes) exceeds {category} limit ({max_bytes} bytes)."
            )

        safe_name = sanitize_filename(original_filename)
        ext = Path(safe_name).suffix.lower()
        if ext not in SUPPORTED_EXTENSIONS:
            raise R2StorageError(f"Unsupported file extension '{ext}'. Only MP4 and MOV are supported.")

        part_size = self.cfg.chunk_size_bytes
        if part_size < R2_MIN_PART_SIZE_BYTES or part_size > R2_MAX_PART_SIZE_BYTES:
            raise R2StorageError("Configured chunk size violates R2 multipart constraints.")

        total_parts = max(1, math.ceil(file_size / part_size))
        if total_parts > R2_MAX_PARTS:
            raise R2StorageError(
                f"Part count ({total_parts}) exceeds R2 maximum of {R2_MAX_PARTS} parts."
            )

        jid = job_id or uuid.uuid4().hex
        prefix = "incoming" if category == "main" else "reference"
        object_key = f"{prefix}/{secrets.token_hex(16)}{ext}"
        safe_content_type = content_type or ("video/quicktime" if ext == ".mov" else "video/mp4")

        try:
            resp = self.client.create_multipart_upload(
                Bucket=self.bucket,
                Key=object_key,
                ContentType=safe_content_type,
            )
            upload_id = resp["UploadId"]
        except (BotoCoreError, ClientError, KeyError) as exc:
            raise R2StorageError(f"Failed to initiate R2 multipart upload: {exc}") from exc

        return UploadSession(
            job_id=jid,
            object_key=object_key,
            upload_id=upload_id,
            original_filename=safe_name,
            expected_size=file_size,
            content_type=safe_content_type,
            part_size=part_size,
            total_parts=total_parts,
            expires_at=time.time() + self.cfg.presigned_url_expiry_seconds,
            category=category,
        )

    def generate_part_urls(
        self,
        session: UploadSession,
        part_numbers: list[int] | None = None,
    ) -> dict[int, str]:
        if session.is_expired():
            raise R2StorageError("Upload session has expired.")
        targets = (
            list(range(1, session.total_parts + 1))
            if part_numbers is None
            else part_numbers
        )
        urls: dict[int, str] = {}
        for part_num in targets:
            if not isinstance(part_num, int) or part_num < 1 or part_num > session.total_parts:
                raise R2StorageError(f"Invalid part number: {part_num}")
            try:
                url = self.client.generate_presigned_url(
                    "upload_part",
                    Params={
                        "Bucket": self.bucket,
                        "Key": session.object_key,
                        "UploadId": session.upload_id,
                        "PartNumber": part_num,
                    },
                    ExpiresIn=self.cfg.presigned_url_expiry_seconds,
                )
            except (BotoCoreError, ClientError) as exc:
                raise R2StorageError(f"Failed to generate presigned URL for part {part_num}: {exc}") from exc
            urls[part_num] = url
        return urls

    def list_uploaded_parts(self, session: UploadSession) -> list[dict[str, Any]]:
        """List already-uploaded parts in R2 for session/refresh resumability."""
        parts: list[dict[str, Any]] = []
        marker: int | None = None
        while True:
            kwargs: dict[str, Any] = {
                "Bucket": self.bucket,
                "Key": session.object_key,
                "UploadId": session.upload_id,
            }
            if marker is not None:
                kwargs["PartNumberMarker"] = marker
            try:
                resp = self.client.list_parts(**kwargs)
            except (BotoCoreError, ClientError) as exc:
                raise R2StorageError(f"Failed to list uploaded parts: {exc}") from exc

            for item in resp.get("Parts", []):
                parts.append(
                    {
                        "PartNumber": int(item["PartNumber"]),
                        "ETag": str(item["ETag"]),
                        "Size": int(item.get("Size", 0)),
                    }
                )
            if not resp.get("IsTruncated"):
                break
            marker = resp.get("NextPartNumberMarker")
        return parts

    def complete_multipart_upload(
        self,
        session: UploadSession,
        parts: list[dict[str, Any]],
    ) -> int:
        """Validate all parts/ETags, complete multipart upload, and verify head_object size."""
        if len(parts) != session.total_parts:
            raise R2StorageError(
                f"Expected {session.total_parts} parts, received {len(parts)}."
            )

        normalized: list[dict[str, Any]] = []
        seen: set[int] = set()
        for raw in parts:
            part_num = raw.get("PartNumber") if "PartNumber" in raw else raw.get("partNumber")
            etag = raw.get("ETag") if "ETag" in raw else raw.get("etag")
            if not isinstance(part_num, int) or part_num < 1 or part_num > session.total_parts:
                raise R2StorageError(f"Invalid part number in completion payload: {part_num}")
            if part_num in seen:
                raise R2StorageError(f"Duplicate part number: {part_num}")
            if not isinstance(etag, str) or not etag.strip():
                raise R2StorageError(f"Missing ETag for part {part_num}.")
            seen.add(part_num)
            normalized.append({"PartNumber": part_num, "ETag": etag.strip()})

        if len(seen) != session.total_parts:
            raise R2StorageError("Missing one or more required parts.")

        normalized.sort(key=lambda item: item["PartNumber"])

        try:
            self.client.complete_multipart_upload(
                Bucket=self.bucket,
                Key=session.object_key,
                UploadId=session.upload_id,
                MultipartUpload={"Parts": normalized},
            )
        except (BotoCoreError, ClientError) as exc:
            self.abort_multipart_upload(session)
            raise R2StorageError(f"Failed to complete multipart upload: {exc}") from exc

        try:
            head = self.client.head_object(Bucket=self.bucket, Key=session.object_key)
            actual_size = int(head["ContentLength"])
        except (BotoCoreError, ClientError, KeyError, TypeError, ValueError) as exc:
            raise R2StorageError(f"Failed to verify completed object metadata: {exc}") from exc

        if actual_size != session.expected_size:
            self.delete_object(session.object_key)
            raise R2StorageError(
                f"Completed object size mismatch: expected {session.expected_size} bytes, "
                f"got {actual_size} bytes."
            )
        return actual_size

    def abort_multipart_upload(self, session: UploadSession) -> None:
        try:
            self.client.abort_multipart_upload(
                Bucket=self.bucket,
                Key=session.object_key,
                UploadId=session.upload_id,
            )
        except (BotoCoreError, ClientError):
            pass

    def download_object_to_path(
        self,
        object_key: str,
        dest_path: Path,
        expected_size: int | None = None,
    ) -> str:
        """Stream an R2 object directly to disk and return its SHA-256 hex digest."""
        _validate_object_key(object_key)
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.client.download_file(self.bucket, object_key, str(dest_path))
        except (BotoCoreError, ClientError) as exc:
            dest_path.unlink(missing_ok=True)
            raise R2StorageError(f"Failed to download R2 object: {exc}") from exc

        if expected_size is not None and dest_path.stat().st_size != expected_size:
            actual = dest_path.stat().st_size
            dest_path.unlink(missing_ok=True)
            raise R2StorageError(
                f"Downloaded file size mismatch: expected {expected_size}, got {actual}."
            )

        return _sha256_file(dest_path)

    def upload_output_multipart(
        self,
        local_path: Path,
        content_type: str = "video/mp4",
    ) -> str:
        """Upload repaired output to R2 using server-side multipart transfer."""
        if not local_path.is_file():
            raise R2StorageError("Recovered output file does not exist.")
        ext = local_path.suffix.lower() or ".mp4"
        object_key = f"output/{secrets.token_hex(16)}{ext}"
        transfer_cfg = TransferConfig(
            multipart_threshold=self.cfg.chunk_size_bytes,
            multipart_chunksize=self.cfg.chunk_size_bytes,
            max_concurrency=self.cfg.max_concurrent_parts,
        )
        try:
            self.client.upload_file(
                str(local_path),
                self.bucket,
                object_key,
                ExtraArgs={"ContentType": content_type},
                Config=transfer_cfg,
            )
        except (BotoCoreError, ClientError) as exc:
            raise R2StorageError(f"Failed to upload repaired output to R2: {exc}") from exc
        return object_key

    def generate_presigned_download_url(
        self,
        object_key: str,
        download_filename: str,
        expires_in: int = 3600,
    ) -> str:
        _validate_object_key(object_key)
        safe_name = sanitize_filename(download_filename)
        try:
            return self.client.generate_presigned_url(
                "get_object",
                Params={
                    "Bucket": self.bucket,
                    "Key": object_key,
                    "ResponseContentDisposition": f'attachment; filename="{safe_name}"',
                },
                ExpiresIn=expires_in,
            )
        except (BotoCoreError, ClientError) as exc:
            raise R2StorageError(f"Failed to generate download URL: {exc}") from exc

    def delete_object(self, object_key: str) -> None:
        _validate_object_key(object_key)
        try:
            self.client.delete_object(Bucket=self.bucket, Key=object_key)
        except (BotoCoreError, ClientError):
            pass
