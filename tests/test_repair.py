"""Integration tests for FootageFix repair execution and output validation."""

from __future__ import annotations

import hashlib
import shutil
import tempfile
import unittest
from pathlib import Path

from src.config import load_config
from src.diagnostics import RecoveryState
from src.media_probe import inspect_media
from src.repair.base import RepairRequest
from src.repair.footagefix import FootageFixEngine
from src.reporting import validate_recovered_output
from src.storage import JobWorkspace

FIXTURES_DIR = Path("/tmp/footagefix_validation_fixtures")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@unittest.skipUnless(FIXTURES_DIR.is_dir(), "Validation fixtures not generated.")
class TestRepairPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cfg = load_config()
        cls.engine = FootageFixEngine(cls.cfg.footagefix_bin, cls.cfg.ffmpeg_bin)
        if not cls.engine.is_available():
            raise unittest.SkipTest("FootageFix binary not built.")

    def test_truncated_end_recovers_cleanly_and_preserves_original(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ws = JobWorkspace.create(Path(td))
            inp = ws.input_dir / "truncated_end.mp4"
            shutil.copy2(FIXTURES_DIR / "truncated_end.mp4", inp)
            orig_hash = _sha256(inp)

            orig_media = inspect_media(inp, self.cfg.ffprobe_bin)
            out_path = ws.output_dir / "truncated_end_repaired.mp4"
            rep = self.engine.repair(
                RepairRequest(input_path=inp, output_path=out_path),
                log_path=ws.logs_dir / "fix.log",
            )
            self.assertTrue(rep.success)
            self.assertEqual(_sha256(inp), orig_hash)

            val = validate_recovered_output(
                workspace=ws,
                output_path=rep.output_path,
                repair_result=rep,
                original_media=orig_media,
                ffprobe_bin=self.cfg.ffprobe_bin,
                ffmpeg_bin=self.cfg.ffmpeg_bin,
            )
            self.assertEqual(val.state, RecoveryState.PARTIALLY_RECOVERED)
            self.assertEqual(val.verdict_text, "Recovery partially validated.")
            self.assertTrue(val.decode_result is not None and val.decode_result.passed)
            self.assertTrue(any("cut short" in issue.lower() for issue in val.known_issues))

    def test_missing_moov_with_matching_ref_produces_validated_output(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ws = JobWorkspace.create(Path(td))
            inp = ws.input_dir / "missing_moov.mp4"
            ref = ws.reference_dir / "reference_matching.mp4"
            shutil.copy2(FIXTURES_DIR / "missing_moov.mp4", inp)
            shutil.copy2(FIXTURES_DIR / "reference_matching.mp4", ref)

            orig_media = inspect_media(inp, self.cfg.ffprobe_bin)
            out_path = ws.output_dir / "missing_moov_repaired.mp4"
            rep = self.engine.repair(
                RepairRequest(input_path=inp, output_path=out_path, reference_path=ref),
                log_path=ws.logs_dir / "fix.log",
            )
            self.assertTrue(rep.success)
            val = validate_recovered_output(
                workspace=ws,
                output_path=rep.output_path,
                repair_result=rep,
                original_media=orig_media,
                ffprobe_bin=self.cfg.ffprobe_bin,
                ffmpeg_bin=self.cfg.ffmpeg_bin,
            )
            self.assertIn(val.state, {RecoveryState.RECOVERED, RecoveryState.PARTIALLY_RECOVERED})
            self.assertTrue(val.output_exists)
            self.assertGreater(val.output_size_bytes, 0)

    def test_missing_moov_with_incompatible_ref_fails_safely(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ws = JobWorkspace.create(Path(td))
            inp = ws.input_dir / "missing_moov.mp4"
            ref = ws.reference_dir / "reference_incompatible.mp4"
            shutil.copy2(FIXTURES_DIR / "missing_moov.mp4", inp)
            shutil.copy2(FIXTURES_DIR / "reference_incompatible.mp4", ref)

            orig_media = inspect_media(inp, self.cfg.ffprobe_bin)
            out_path = ws.output_dir / "missing_moov_repaired.mp4"
            rep = self.engine.repair(
                RepairRequest(input_path=inp, output_path=out_path, reference_path=ref),
                log_path=ws.logs_dir / "fix.log",
            )
            self.assertFalse(rep.success)
            val = validate_recovered_output(
                workspace=ws,
                output_path=rep.output_path,
                repair_result=rep,
                original_media=orig_media,
                ffprobe_bin=self.cfg.ffprobe_bin,
                ffmpeg_bin=self.cfg.ffmpeg_bin,
            )
            self.assertEqual(val.state, RecoveryState.FAILED)
            self.assertEqual(val.verdict_text, "No usable recovery output.")
            self.assertFalse(val.output_exists)


if __name__ == "__main__":
    unittest.main()
