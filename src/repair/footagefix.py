"""FootageFix CLI subprocess adapter."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

from src.repair.base import DiagnosisEngineResult, RepairEngine, RepairEngineResult, RepairRequest
from src.validation import verify_binary_checksum


def _parse_ndjson(stdout: str) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for line in stdout.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        try:
            obj = json.loads(stripped)
            if isinstance(obj, dict):
                events.append(obj)
        except json.JSONDecodeError:
            events.append({"event": "raw", "text": stripped})
    return events


def _write_log(log_path: Path | None, cmd: list[str], stdout: str, stderr: str, rc: int) -> None:
    if log_path is None:
        return
    log_path.parent.mkdir(parents=True, exist_ok=True)
    content = (
        f"COMMAND: {' '.join(cmd)}\n"
        f"RETURNCODE: {rc}\n"
        f"--- STDOUT ---\n{stdout}\n"
        f"--- STDERR ---\n{stderr}\n"
    )
    log_path.write_text(content, encoding="utf-8")


class FootageFixEngine(RepairEngine):
    name = "footagefix"

    def __init__(
        self,
        binary_path: Path | None,
        ffmpeg_path: Path | None = None,
        expected_sha256: str | None = None,
    ) -> None:
        self.binary_path = binary_path
        self.ffmpeg_path = ffmpeg_path
        self.expected_sha256 = expected_sha256

    def is_available(self) -> bool:
        if self.binary_path is None or not self.binary_path.is_file():
            return False
        if not os.access(self.binary_path, os.X_OK):
            return False
        if self.expected_sha256:
            return verify_binary_checksum(self.binary_path, self.expected_sha256)
        return True

    def _build_env(self) -> dict[str, str]:
        env = os.environ.copy()
        if self.ffmpeg_path is not None and self.ffmpeg_path.is_file():
            env["FOOTAGEFIX_FFMPEG"] = str(self.ffmpeg_path)
        return env

    def _run_subprocess(
        self,
        cmd: list[str],
        timeout_seconds: int,
    ) -> tuple[int, str, str, bool]:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            shell=False,
            env=self._build_env(),
        )
        try:
            stdout, stderr = proc.communicate(timeout=timeout_seconds)
            return proc.returncode, stdout, stderr, False
        except subprocess.TimeoutExpired:
            proc.kill()
            stdout, stderr = proc.communicate()
            return -1, stdout or "", stderr or "Process timed out.", True

    def version(self) -> str | None:
        if not self.is_available() or self.binary_path is None:
            return None
        rc, stdout, _, timed_out = self._run_subprocess([str(self.binary_path), "--version"], 10)
        if rc == 0 and not timed_out:
            return stdout.strip()
        return None

    def diagnose(
        self,
        input_path: Path,
        log_path: Path | None = None,
        timeout_seconds: int = 30,
    ) -> DiagnosisEngineResult:
        if not self.is_available() or self.binary_path is None:
            return DiagnosisEngineResult(
                success=False,
                returncode=-1,
                stderr="FootageFix engine is not available.",
            )

        cmd = [str(self.binary_path), "--json", "diagnose", str(input_path)]
        rc, stdout, stderr, timed_out = self._run_subprocess(cmd, timeout_seconds)
        _write_log(log_path, cmd, stdout, stderr, rc)

        if timed_out:
            return DiagnosisEngineResult(
                success=False,
                returncode=-1,
                stdout=stdout,
                stderr="FootageFix diagnosis timed out.",
                timed_out=True,
            )

        events = _parse_ndjson(stdout)
        result_ev = next((e for e in events if e.get("event") == "result"), None)
        error_ev = next((e for e in events if e.get("event") == "error"), None)
        diagnosis = result_ev.get("diagnosis") if result_ev else None

        return DiagnosisEngineResult(
            success=(rc == 0 and diagnosis is not None),
            returncode=rc,
            raw_diagnosis=diagnosis,
            error_event=error_ev,
            stdout=stdout,
            stderr=stderr,
            timed_out=False,
        )

    def repair(
        self,
        request: RepairRequest,
        log_path: Path | None = None,
        timeout_seconds: int = 300,
    ) -> RepairEngineResult:
        if not self.is_available() or self.binary_path is None:
            return RepairEngineResult(
                engine_name=self.name,
                success=False,
                returncode=-1,
                stderr="FootageFix engine is not available.",
            )

        cmd = [
            str(self.binary_path),
            "--json",
            "fix",
            str(request.input_path),
            "--output",
            str(request.output_path),
            "--force",
        ]
        if request.full_decode:
            cmd.append("--full-decode")
        if request.reference_path is not None:
            cmd.extend(["--reference", str(request.reference_path)])

        rc, stdout, stderr, timed_out = self._run_subprocess(cmd, timeout_seconds)
        _write_log(log_path, cmd, stdout, stderr, rc)

        if timed_out:
            return RepairEngineResult(
                engine_name=self.name,
                success=False,
                returncode=-1,
                stdout=stdout,
                stderr="FootageFix repair timed out.",
                timed_out=True,
            )

        events = _parse_ndjson(stdout)
        result_ev = next((e for e in events if e.get("event") == "result"), None)
        error_ev = next((e for e in events if e.get("event") == "error"), None)
        fix_report = result_ev.get("fix") if result_ev else None

        fix_status = fix_report.get("result") if fix_report else None
        out_exists = request.output_path.is_file() and request.output_path.stat().st_size > 0
        success = rc == 0 and fix_status == "repaired" and out_exists

        return RepairEngineResult(
            engine_name=self.name,
            success=success,
            returncode=rc,
            output_path=request.output_path if out_exists else None,
            strategy_used=fix_report.get("winner") if fix_report else None,
            fix_report=fix_report,
            error_event=error_ev,
            summary=list(fix_report.get("summary") or []) if fix_report else [],
            lost_sections=list(fix_report.get("lost") or []) if fix_report else [],
            explain=list(fix_report.get("explain") or []) if fix_report else [],
            stdout=stdout,
            stderr=stderr,
            timed_out=False,
        )
