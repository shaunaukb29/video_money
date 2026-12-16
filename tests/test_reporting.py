"""Unit tests for output validation edge cases and report building."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from src.diagnostics import RecoveryState
from src.media_probe import MediaInfo
from src.repair.base import RepairEngineResult
from src.reporting import build_final_report, validate_recovered_output
from src.storage import JobWorkspace


class TestReporting(unittest.TestCase):
    def test_rejects_output_outside_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as td1, tempfile.TemporaryDirectory() as td2:
            ws = JobWorkspace.create(Path(td1))
            outside_file = Path(td2) / "outside.mp4"
            outside_file.write_bytes(b"fake-video-bytes")

            rep = RepairEngineResult(
                engine_name="footagefix",
                success=True,
                returncode=0,
                output_path=outside_file,
                strategy_used="remux",
            )
            val = validate_recovered_output(
                workspace=ws,
                output_path=outside_file,
                repair_result=rep,
                original_media=MediaInfo(),
                ffprobe_bin=None,
                ffmpeg_bin=None,
            )
            self.assertEqual(val.state, RecoveryState.ENGINE_ERROR)
            self.assertFalse(val.within_workspace)

    def test_timeout_maps_to_engine_error(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ws = JobWorkspace.create(Path(td))
            rep = RepairEngineResult(
                engine_name="footagefix",
                success=False,
                returncode=-1,
                timed_out=True,
                stderr="FootageFix repair timed out.",
            )
            val = validate_recovered_output(
                workspace=ws,
                output_path=None,
                repair_result=rep,
                original_media=MediaInfo(),
                ffprobe_bin=None,
                ffmpeg_bin=None,
            )
            self.assertEqual(val.state, RecoveryState.ENGINE_ERROR)
            report = build_final_report(
                original_filename="clip.mp4",
                repaired_filename="clip_repaired.mp4",
                original_size_bytes=1234,
                original_media=MediaInfo(),
                repair_result=rep,
                validation=val,
            )
            self.assertEqual(report.recovered_size_bytes, 0)
            self.assertEqual(report.recovered_video_streams, 0)


if __name__ == "__main__":
    unittest.main()
