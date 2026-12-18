"""Unit tests for Cloudflare R2 multipart upload, validation, and cleanup."""

from __future__ import annotations

import hashlib
import tempfile
import time
import unittest
from pathlib import Path

import boto3
from botocore.config import Config as BotoConfig
from botocore.stub import Stubber

from src.config import R2Config
from src.r2_storage import R2StorageError, R2StorageService, UploadSession


def _make_cfg() -> R2Config:
    return R2Config(
        account_id="acct123456",
        access_key_id="AKIA_TEST",
        secret_access_key="SECRET_TEST",
        bucket_name="video-repair-test",
    )


def _make_stubbed_service() -> tuple[R2StorageService, Stubber]:
    cfg = _make_cfg()
    client = boto3.client(
        "s3",
        endpoint_url=cfg.endpoint_url,
        aws_access_key_id=cfg.access_key_id,
        aws_secret_access_key=cfg.secret_access_key,
        region_name="auto",
        config=BotoConfig(signature_version="s3v4"),
    )
    stubber = Stubber(client)
    return R2StorageService(cfg, client=client), stubber


class TestR2Storage(unittest.TestCase):
    def test_r2_config_endpoint_and_defaults(self) -> None:
        cfg = _make_cfg()
        self.assertTrue(cfg.is_configured)
        self.assertEqual(cfg.endpoint_url, "https://acct123456.r2.cloudflarestorage.com")
        self.assertEqual(cfg.chunk_size_bytes, 16 * 1024 * 1024)
        self.assertEqual(cfg.max_upload_bytes, 1024 * 1024 * 1024)
        self.assertEqual(cfg.max_reference_upload_bytes, 200 * 1024 * 1024)
        self.assertEqual(cfg.presigned_url_expiry_seconds, 21600)

    def test_initiate_upload_random_key_and_size_limits(self) -> None:
        svc, stubber = _make_stubbed_service()
        # Reject empty, oversized, and invalid extensions before calling S3
        with self.assertRaises(R2StorageError):
            svc.initiate_multipart_upload("clip.mp4", 0, category="main")
        with self.assertRaises(R2StorageError):
            svc.initiate_multipart_upload("clip.mp4", 1025 * 1024 * 1024, category="main")
        with self.assertRaises(R2StorageError):
            svc.initiate_multipart_upload("ref.mov", 201 * 1024 * 1024, category="reference")
        with self.assertRaises(R2StorageError):
            svc.initiate_multipart_upload("bad.exe", 1024, category="main")

        stubber.add_response(
            "create_multipart_upload",
            {"UploadId": "up_123"},
        )
        with stubber:
            session = svc.initiate_multipart_upload(
                "My Secret Camera Clip.MP4",
                35 * 1024 * 1024,
                category="main",
            )
        self.assertTrue(session.object_key.startswith("incoming/"))
        self.assertTrue(session.object_key.endswith(".mp4"))
        self.assertNotIn("Secret", session.object_key)
        self.assertEqual(session.original_filename, "My_Secret_Camera_Clip.mp4")
        self.assertEqual(session.total_parts, 3)  # 35 MiB / 16 MiB = 3 parts
        self.assertEqual(session.upload_id, "up_123")

    def test_generate_presigned_part_urls_and_expiry(self) -> None:
        svc, _ = _make_stubbed_service()
        session = UploadSession(
            job_id="job1",
            object_key="incoming/abc.mp4",
            upload_id="up_1",
            original_filename="clip.mp4",
            expected_size=20 * 1024 * 1024,
            content_type="video/mp4",
            part_size=16 * 1024 * 1024,
            total_parts=2,
            expires_at=time.time() + 3600,
            category="main",
        )
        urls = svc.generate_part_urls(session)
        self.assertEqual(set(urls.keys()), {1, 2})
        self.assertIn("uploadId=up_1", urls[1])
        self.assertIn("partNumber=1", urls[1])
        self.assertIn("partNumber=2", urls[2])

        with self.assertRaises(R2StorageError):
            svc.generate_part_urls(session, [3])

        expired = UploadSession(
            **{**session.__dict__, "expires_at": time.time() - 10}
        )
        with self.assertRaises(R2StorageError):
            svc.generate_part_urls(expired)

    def test_complete_multipart_upload_validation_and_head_check(self) -> None:
        svc, stubber = _make_stubbed_service()
        session = UploadSession(
            job_id="job2",
            object_key="incoming/def.mp4",
            upload_id="up_2",
            original_filename="clip.mp4",
            expected_size=20 * 1024 * 1024,
            content_type="video/mp4",
            part_size=16 * 1024 * 1024,
            total_parts=2,
            expires_at=time.time() + 3600,
            category="main",
        )

        # Missing part
        with self.assertRaises(R2StorageError):
            svc.complete_multipart_upload(session, [{"partNumber": 1, "etag": '"e1"'}])

        # Duplicate part
        with self.assertRaises(R2StorageError):
            svc.complete_multipart_upload(
                session,
                [{"partNumber": 1, "etag": '"e1"'}, {"partNumber": 1, "etag": '"e1"'}],
            )

        # Empty ETag
        with self.assertRaises(R2StorageError):
            svc.complete_multipart_upload(
                session,
                [{"partNumber": 1, "etag": '"e1"'}, {"partNumber": 2, "etag": "   "}],
            )

        # Valid completion + matching head_object
        stubber.add_response("complete_multipart_upload", {"ETag": '"final"'})
        stubber.add_response("head_object", {"ContentLength": 20 * 1024 * 1024})
        with stubber:
            size = svc.complete_multipart_upload(
                session,
                [{"partNumber": 2, "etag": '"e2"'}, {"partNumber": 1, "etag": '"e1"'}],
            )
        self.assertEqual(size, 20 * 1024 * 1024)

    def test_complete_size_mismatch_deletes_object(self) -> None:
        svc, stubber = _make_stubbed_service()
        session = UploadSession(
            job_id="job3",
            object_key="incoming/ghi.mp4",
            upload_id="up_3",
            original_filename="clip.mp4",
            expected_size=20 * 1024 * 1024,
            content_type="video/mp4",
            part_size=16 * 1024 * 1024,
            total_parts=2,
            expires_at=time.time() + 3600,
            category="main",
        )
        stubber.add_response("complete_multipart_upload", {"ETag": '"final"'})
        stubber.add_response("head_object", {"ContentLength": 12345})
        stubber.add_response("delete_object", {})
        with stubber:
            with self.assertRaises(R2StorageError):
                svc.complete_multipart_upload(
                    session,
                    [{"partNumber": 1, "etag": '"e1"'}, {"partNumber": 2, "etag": '"e2"'}],
                )

    def test_download_object_rejects_bad_prefix_and_verifies_sha256(self) -> None:
        svc, _ = _make_stubbed_service()
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "out.mp4"
            with self.assertRaises(R2StorageError):
                svc.download_object_to_path("../etc/passwd", dest)
            with self.assertRaises(R2StorageError):
                svc.download_object_to_path("other/file.mp4", dest)

            payload = b"video-bytes-for-sha256"
            expected_hash = hashlib.sha256(payload).hexdigest()

            def fake_download_file(bucket: str, key: str, filename: str) -> None:
                Path(filename).write_bytes(payload)

            svc.client.download_file = fake_download_file
            actual_hash = svc.download_object_to_path(
                "incoming/abc.mp4", dest, expected_size=len(payload)
            )
            self.assertEqual(actual_hash, expected_hash)


if __name__ == "__main__":
    unittest.main()
