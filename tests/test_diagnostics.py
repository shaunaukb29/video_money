"""Integration tests for media diagnosis and state classification."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from src.config import load_config
from src.diagnostics import RecoveryState, run_diagnosis
from src.repair.footagefix import FootageFixEngine
from src.storage import JobWorkspace

FIXTURES_DIR = Path("/tmp/footagefix_validation_fixtures")


@unittest.skipUnless(FIXTURES_DIR.is_dir(), "Validation fixtures not generated.")
class TestDiagnostics(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cfg = load_config()
        cls.engine = FootageFixEngine(cls.cfg.footagefix_bin, cls.cfg.ffmpeg_bin)
        if not cls.engine.is_available():
            raise unittest.SkipTest("FootageFix binary not built.")

    def _diagnose_fixture(self, name: str, has_reference: bool = False):
        with tempfile.TemporaryDirectory() as td:
            ws = JobWorkspace.create(Path(td))
            dst = ws.input_dir / name
            shutil.copy2(FIXTURES_DIR / name, dst)
            return run_diagnosis(
                input_path=dst,
                engine=self.engine,
                ffprobe_bin=self.cfg.ffprobe_bin,
                max_upload_bytes=self.cfg.max_upload_bytes,
                has_reference=has_reference,
                log_path=ws.logs_dir / "diagnose.log",
            )

    def test_valid_mp4_is_healthy(self) -> None:
        res = self._diagnose_fixture("valid.mp4")
        self.assertEqual(res.state, RecoveryState.HEALTHY)

    def test_valid_mov_is_healthy(self) -> None:
        res = self._diagnose_fixture("valid.mov")
        self.assertEqual(res.state, RecoveryState.HEALTHY)

    def test_truncated_end_is_repairable(self) -> None:
        res = self._diagnose_fixture("truncated_end.mp4")
        self.assertEqual(res.state, RecoveryState.REPAIRABLE)
        self.assertEqual(res.suggested_method, "remux")
        self.assertFalse(res.reference_required)

    def test_missing_moov_requires_reference_when_absent(self) -> None:
        res = self._diagnose_fixture("missing_moov.mp4", has_reference=False)
        self.assertEqual(res.state, RecoveryState.REFERENCE_REQUIRED)
        self.assertTrue(res.reference_required)

    def test_missing_moov_is_repairable_with_reference(self) -> None:
        res = self._diagnose_fixture("missing_moov.mp4", has_reference=True)
        self.assertEqual(res.state, RecoveryState.REPAIRABLE)
        self.assertEqual(res.suggested_method, "generic_scan")

    def test_invalid_inputs_are_unsupported(self) -> None:
        for name in ("renamed_non_video.mp4", "empty.mp4", "audio_only.mp4"):
            with self.subTest(fixture=name):
                res = self._diagnose_fixture(name)
                self.assertEqual(res.state, RecoveryState.UNSUPPORTED)


if __name__ == "__main__":
    unittest.main()
