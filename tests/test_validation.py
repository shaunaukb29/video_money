"""Tests for filename sanitization, file validation, workspace isolation, and TTL cleanup."""

from __future__ import annotations

import io
import os
import tempfile
import time
import unittest
from pathlib import Path

from src.cleanup import cleanup_expired_jobs, cleanup_job
from src.config import AppConfig, R2Config, UpstashConfig
from src.engine_bootstrap import resolve_or_fetch_footagefix
from src.storage import JobWorkspace, build_repaired_filename, sanitize_filename
from src.validation import validate_uploaded_file, verify_binary_checksum


class TestValidationAndStorage(unittest.TestCase):
    def test_sanitize_filename_blocks_traversal(self) -> None:
        self.assertEqual(sanitize_filename("../../etc/passwd.mp4"), "passwd.mp4")
        self.assertEqual(sanitize_filename("..\\..\\evil\\clip name?.MOV"), "clip_name.MOV".lower())
        self.assertEqual(sanitize_filename("..."), "video.mp4")

    def test_build_repaired_filename(self) -> None:
        self.assertEqual(build_repaired_filename("my clip.MOV"), "my_clip_repaired.mp4")

    def test_validate_empty_and_oversized_and_disallowed_magic(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)

            empty = d / "empty.mp4"
            empty.write_bytes(b"")
            res_empty = validate_uploaded_file(empty, 1024 * 1024)
            self.assertFalse(res_empty.valid)
            self.assertIn("empty", res_empty.reason.lower())

            big = d / "big.mp4"
            big.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"a" * 2048)
            res_big = validate_uploaded_file(big, 1024)
            self.assertFalse(res_big.valid)
            self.assertIn("exceeds", res_big.reason.lower())

            zip_fake = d / "archive.mp4"
            zip_fake.write_bytes(b"PK\x03\x04fakezipcontent")
            res_zip = validate_uploaded_file(zip_fake, 1024 * 1024)
            self.assertFalse(res_zip.valid)
            self.assertIn("ZIP", res_zip.reason)

            elf_fake = d / "prog.mov"
            elf_fake.write_bytes(b"\x7fELFfakebinary")
            res_elf = validate_uploaded_file(elf_fake, 1024 * 1024)
            self.assertFalse(res_elf.valid)
            self.assertIn("ELF", res_elf.reason)

            ok_mp4 = d / "ok.mp4"
            ok_mp4.write_bytes(b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom")
            res_ok = validate_uploaded_file(ok_mp4, 1024 * 1024)
            self.assertTrue(res_ok.valid)
            self.assertTrue(res_ok.has_isobmff_header)

    def test_workspace_isolation_and_ttl_cleanup(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            ws1 = JobWorkspace.create(root, job_id="job_old_1111")
            ws2 = JobWorkspace.create(root, job_id="job_active_2222")
            ws3 = JobWorkspace.create(root, job_id="job_locked_3333")

            saved = ws1.save_stream(io.BytesIO(b"12345"), "../weird.mp4", role="input")
            self.assertTrue(ws1.is_within_workspace(saved))
            self.assertFalse(ws1.is_within_workspace(root / "other.mp4"))

            # Age ws1 and ws3 by 2 hours, but ws3 has an active lock
            old_ts = time.time() - 7200
            (ws1.root / ".last_active").write_text(str(old_ts), encoding="utf-8")
            (ws3.root / ".last_active").write_text(str(old_ts), encoding="utf-8")
            ws3.acquire_lock()

            removed = cleanup_expired_jobs(root, ttl_minutes=60, exclude_job_id=ws2.job_id)
            self.assertEqual(removed, ["job_old_1111"])
            self.assertFalse(ws1.root.exists())
            self.assertTrue(ws2.root.exists())
            self.assertTrue(ws3.root.exists())

            ws3.release_lock()
            self.assertTrue(cleanup_job(ws3.root))
            self.assertFalse(ws3.root.exists())

    def test_verify_binary_checksum(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bin"
            p.write_bytes(b"hello-footagefix")
            import hashlib
            expected = hashlib.sha256(b"hello-footagefix").hexdigest()
            self.assertTrue(verify_binary_checksum(p, expected))
            self.assertFalse(verify_binary_checksum(p, "0" * 64))

    def test_bootstrap_rejects_unpinned_latest_and_bad_checksum(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "footagefix"
            p.write_bytes(b"fake-bin")
            cfg_bad_hash = AppConfig(
                footagefix_bin=p,
                ffmpeg_bin=None,
                ffprobe_bin=None,
                footagefix_sha256="0" * 64,
                footagefix_release_url=None,
                temp_root=Path(td),
                max_upload_mb=100,
                max_processing_mb=100,
                job_ttl_minutes=60,
                diagnose_timeout_seconds=30,
                repair_timeout_seconds=300,
                decode_timeout_seconds=180,
                max_concurrent_jobs=2,
                r2=R2Config(None, None, None, None),
                upstash=UpstashConfig(None),
            )
            self.assertIsNone(resolve_or_fetch_footagefix(cfg_bad_hash))

            cfg_unpinned = AppConfig(
                footagefix_bin=None,
                ffmpeg_bin=None,
                ffprobe_bin=None,
                footagefix_sha256="a" * 64,
                footagefix_release_url="https://github.com/example/repo/releases/latest/download/footagefix",
                temp_root=Path(td),
                max_upload_mb=100,
                max_processing_mb=100,
                job_ttl_minutes=60,
                diagnose_timeout_seconds=30,
                repair_timeout_seconds=300,
                decode_timeout_seconds=180,
                max_concurrent_jobs=2,
                r2=R2Config(None, None, None, None),
                upstash=UpstashConfig(None),
            )
            self.assertIsNone(resolve_or_fetch_footagefix(cfg_unpinned))


if __name__ == "__main__":
    unittest.main()
