"""FFmpeg container remuxing adapter (for safe remuxing only, never a universal fix)."""

from __future__ import annotations

import subprocess
from pathlib import Path

from src.repair.base import RepairEngine, RepairEngineResult, RepairRequest


class FFmpegRemuxEngine(RepairEngine):
    name = "ffmpeg_remux"

    def __init__(self, ffmpeg_bin: Path | None) -> None:
        self.ffmpeg_bin = ffmpeg_bin

    def is_available(self) -> bool:
        return self.ffmpeg_bin is not None and self.ffmpeg_bin.is_file()

    def repair(
        self,
        request: RepairRequest,
        log_path: Path | None = None,
        timeout_seconds: int = 180,
    ) -> RepairEngineResult:
        if not self.is_available() or self.ffmpeg_bin is None:
            return RepairEngineResult(
                engine_name=self.name,
                success=False,
                returncode=-1,
                stderr="FFmpeg executable is not available.",
            )

        cmd = [
            str(self.ffmpeg_bin),
            "-nostdin",
            "-y",
            "-v",
            "error",
            "-i",
            str(request.input_path),
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            str(request.output_path),
        ]
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                shell=False,
            )
        except subprocess.TimeoutExpired:
            return RepairEngineResult(
                engine_name=self.name,
                success=False,
                returncode=-1,
                stderr="FFmpeg remux timed out.",
                timed_out=True,
            )

        if log_path is not None:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_path.write_text(
                f"COMMAND: {' '.join(cmd)}\nRC: {proc.returncode}\nSTDERR:\n{proc.stderr}\n",
                encoding="utf-8",
            )

        out_exists = request.output_path.is_file() and request.output_path.stat().st_size > 0
        return RepairEngineResult(
            engine_name=self.name,
            success=(proc.returncode == 0 and out_exists),
            returncode=proc.returncode,
            output_path=request.output_path if out_exists else None,
            strategy_used="ffmpeg_remux" if (proc.returncode == 0 and out_exists) else None,
            stdout=proc.stdout,
            stderr=proc.stderr,
        )
