"""Mocked unit & handler tests for Upstash Blob integration."""

from __future__ import annotations

import hashlib
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient
from upstash_blob import AsyncBucket
from upstash_blob.fastapi import upload_view

from src.config import UpstashConfig
from src.upstash_storage import (
    RecordedUpload,
    UploadRegistry,
    UpstashBlobService,
    UpstashStorageError,
)


class _FakeBlobStream:
    def __init__(self, payload: bytes) -> None:
        self._payload = payload

    def iter_bytes(self):
        mid = len(self._payload) // 2
        yield self._payload[:mid]
        yield self._payload[mid:]

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class _FakeBucket:
    def __init__(self, objects: dict[str, bytes] | None = None, ages_sec: dict[str, int] | None = None):
        self.objects = objects or {}
        self.ages_sec = ages_sec or {}
        self.deleted: list[str] = []

    def stream(self, path: str) -> _FakeBlobStream:
        return _FakeBlobStream(self.objects[path])

    def delete(self, paths) -> None:
        if isinstance(paths, str):
            self.deleted.append(paths)
            self.objects.pop(paths, None)
        else:
            for p in paths:
                self.deleted.append(p)
                self.objects.pop(p, None)

    def list(self, *, limit: int = 1000, cursor: str | None = None):
        now = datetime.now(timezone.utc)
        blobs = []
        for path, data in self.objects.items():
            age = self.ages_sec.get(path, 0)
            blobs.append(
                SimpleNamespace(
                    path=path,
                    size=len(data),
                    uploaded_at=now - timedelta(seconds=age),
                )
            )
        return SimpleNamespace(blobs=blobs, cursor=None)


class _FakeAsyncBucket(AsyncBucket):
    def __init__(self) -> None:
        pass


class TestUpstashStorage(unittest.TestCase):
    def _cfg(self) -> UpstashConfig:
        return UpstashConfig(
            token="upstash_test_token",
            max_upload_mb=1024,
            max_reference_upload_mb=200,
            multipart_threshold_mb=16,
            free_tier_storage_mb=1024,
        )

    def test_upload_handler_serves_constraints_on_get(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            reg = UploadRegistry(Path(td) / "reg.json")
            svc = UpstashBlobService(
                self._cfg(),
                registry=reg,
                bucket=_FakeBucket(),
                async_bucket=_FakeAsyncBucket(),
            )
            handler = svc.build_upload_handler()
            app = FastAPI()
            app.add_api_route("/api/upload", upload_view(handler), methods=["GET", "POST"])

            client = TestClient(app)
            resp_main = client.get("/api/upload?route=main")
            self.assertEqual(resp_main.status_code, 200)
            data_main = resp_main.json()
            self.assertEqual(data_main["constraints"]["maxSize"], 1024 * 1024 * 1024)
            self.assertIn("video/mp4", data_main["constraints"]["contentTypes"])

            resp_ref = client.get("/api/upload?route=reference")
            self.assertEqual(resp_ref.status_code, 200)
            data_ref = resp_ref.json()
            self.assertEqual(data_ref["constraints"]["maxSize"], 200 * 1024 * 1024)

    def test_stream_to_path_verifies_sha256_and_size(self) -> None:
        payload = b"\x00\x00\x00\x18ftypmp42" + b"x" * 4096
        expected_hash = hashlib.sha256(payload).hexdigest()
        fake_bucket = _FakeBucket({"incoming/job1/clip.mp4": payload})
        svc = UpstashBlobService(
            self._cfg(),
            bucket=fake_bucket,
            async_bucket=_FakeAsyncBucket(),
        )

        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "clip.mp4"
            actual_hash = svc.stream_to_path(
                "incoming/job1/clip.mp4", dest, expected_size=len(payload)
            )
            self.assertEqual(actual_hash, expected_hash)
            self.assertEqual(dest.read_bytes(), payload)

            with self.assertRaises(UpstashStorageError):
                svc.stream_to_path("incoming/job1/clip.mp4", Path(td) / "bad.mp4", expected_size=10)

            with self.assertRaises(UpstashStorageError):
                svc.stream_to_path("../escape.mp4", Path(td) / "esc.mp4")

    def test_bucket_usage_and_ttl_cleanup(self) -> None:
        fake_bucket = _FakeBucket(
            objects={
                "incoming/old.mp4": b"a" * 1000,
                "reference/fresh.mov": b"b" * 500,
            },
            ages_sec={
                "incoming/old.mp4": 7200,
                "reference/fresh.mov": 60,
            },
        )
        svc = UpstashBlobService(
            self._cfg(),
            bucket=fake_bucket,
            async_bucket=_FakeAsyncBucket(),
        )
        usage = svc.get_bucket_usage()
        self.assertEqual(usage.object_count, 2)
        self.assertEqual(usage.total_bytes, 1500)

        deleted = svc.cleanup_expired_objects(ttl_minutes=60)
        self.assertEqual(deleted, 1)
        self.assertEqual(fake_bucket.deleted, ["incoming/old.mp4"])

    def test_registry_persists_recorded_upload(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            reg_path = Path(td) / "reg.json"
            reg1 = UploadRegistry(reg_path)
            item = RecordedUpload(
                job_id="job_12345678",
                category="main",
                object_key="incoming/job_12345678/abc.mp4",
                original_filename="clip.mp4",
                size=12345,
                etag='"etag1"',
                content_type="video/mp4",
                uploaded_at="2026-12-18T10:00:00+00:00",
            )
            reg1.record(item)
            reg2 = UploadRegistry(reg_path)
            loaded = reg2.get("incoming/job_12345678/abc.mp4")
            self.assertEqual(loaded, item)

    def test_registry_reservation_tracks_in_flight_bytes(self) -> None:
        reg = UploadRegistry()
        reg.reserve("incoming/j1/a.mp4", 600 * 1024 * 1024)
        reg.reserve("reference/j1/b.mov", 150 * 1024 * 1024)
        self.assertEqual(reg.reserved_bytes(), 750 * 1024 * 1024)
        reg.release_reservation("incoming/j1/a.mp4")
        self.assertEqual(reg.reserved_bytes(), 150 * 1024 * 1024)


if __name__ == "__main__":
    unittest.main()
