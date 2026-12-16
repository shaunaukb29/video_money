"""Independent output validation and user-facing recovery reporting."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from src.diagnostics import RecoveryState, STATE_LABELS
from src.media_probe import DecodeCheckResult, MediaInfo, inspect_media, verify_decode
from src.repair.base import RepairEngineResult
from src.storage import JobWorkspace


@dataclass(frozen=True)
class OutputValidationReport:
    verdict_text: str
    state: RecoveryState
    state_label: str
    output_exists: bool
    output_size_bytes: int
    within_workspace: bool
    media_info: MediaInfo | None
    decode_result: DecodeCheckResult | None
    known_issues: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class FinalRecoveryReport:
    original_filename: str
    repaired_filename: str
    original_size_bytes: int
    recovered_size_bytes: int
    original_duration_seconds: float | None
    recovered_duration_seconds: float | None
    recovered_video_streams: int
    recovered_audio_streams: int
    strategy_used: str | None
    validation: OutputValidationReport
    summary_lines: list[str] = field(default_factory=list)
    lost_messages: list[str] = field(default_factory=list)


def validate_recovered_output(
    workspace: JobWorkspace,
    output_path: Path | None,
    repair_result: RepairEngineResult,
    original_media: MediaInfo,
    ffprobe_bin: Path | None,
    ffmpeg_bin: Path | None,
    decode_timeout_seconds: int = 180,
) -> OutputValidationReport:
    """Run independent 5-step validation on repaired output."""
    if repair_result.timed_out or repair_result.returncode == -1 and "unavailable" in repair_result.stderr.lower():
        return OutputValidationReport(
            verdict_text="No usable recovery output.",
            state=RecoveryState.ENGINE_ERROR,
            state_label=STATE_LABELS[RecoveryState.ENGINE_ERROR],
            output_exists=False,
            output_size_bytes=0,
            within_workspace=False,
            media_info=None,
            decode_result=None,
            known_issues=[repair_result.stderr or "Repair engine error."],
        )

    # Check 1: Output file existence, non-empty, within job workspace
    if (
        not repair_result.success
        or output_path is None
        or not output_path.is_file()
        or output_path.stat().st_size == 0
    ):
        return OutputValidationReport(
            verdict_text="No usable recovery output.",
            state=RecoveryState.FAILED,
            state_label=STATE_LABELS[RecoveryState.FAILED],
            output_exists=False,
            output_size_bytes=0,
            within_workspace=False,
            media_info=None,
            decode_result=None,
            known_issues=repair_result.summary or ["No playable output file was produced."],
        )

    within_ws = workspace.is_within_workspace(output_path)
    out_size = output_path.stat().st_size
    if not within_ws:
        return OutputValidationReport(
            verdict_text="No usable recovery output.",
            state=RecoveryState.ENGINE_ERROR,
            state_label=STATE_LABELS[RecoveryState.ENGINE_ERROR],
            output_exists=True,
            output_size_bytes=out_size,
            within_workspace=False,
            media_info=None,
            decode_result=None,
            known_issues=["Output path escaped the isolated job workspace."],
        )

    # Check 2: FFprobe media metadata
    out_media = inspect_media(output_path, ffprobe_bin)
    issues: list[str] = []

    if out_media.ffprobe_returncode != 0 or not out_media.has_video:
        if out_media.ffprobe_stderr:
            issues.append(f"FFprobe error: {out_media.ffprobe_stderr}")
        if not out_media.has_video:
            issues.append("No video stream found in recovered output.")
        return OutputValidationReport(
            verdict_text="No usable recovery output.",
            state=RecoveryState.FAILED,
            state_label=STATE_LABELS[RecoveryState.FAILED],
            output_exists=True,
            output_size_bytes=out_size,
            within_workspace=True,
            media_info=out_media,
            decode_result=None,
            known_issues=issues,
        )

    if out_media.duration_seconds is not None and out_media.duration_seconds <= 0:
        issues.append("Recovered duration is not positive.")

    if out_media.width is None or out_media.height is None or out_media.width <= 0 or out_media.height <= 0:
        issues.append("Recovered video resolution could not be verified.")

    # Check 3: Full decode test
    decode_res = verify_decode(output_path, ffmpeg_bin, timeout_seconds=decode_timeout_seconds)

    # Check 4: Compare original vs recovered metadata & engine lost sections
    for lost in repair_result.lost_sections:
        msg = lost.get("message")
        if msg:
            issues.append(str(msg))

    if original_media.has_audio and not out_media.has_audio:
        issues.append("Audio stream was present in original metadata but is missing in recovered output.")

    # Check 5: Final classification
    if not decode_res.passed:
        if decode_res.returncode == 0 and decode_res.stderr:
            # Playable container & decoded frames, but FFmpeg emitted warnings (e.g. DTS warning)
            issues.append(f"Decode warning: {decode_res.stderr.splitlines()[0]}")
            return OutputValidationReport(
                verdict_text="Recovery partially validated.",
                state=RecoveryState.PARTIALLY_RECOVERED,
                state_label=STATE_LABELS[RecoveryState.PARTIALLY_RECOVERED],
                output_exists=True,
                output_size_bytes=out_size,
                within_workspace=True,
                media_info=out_media,
                decode_result=decode_res,
                known_issues=issues,
            )
        issues.append(decode_res.stderr or "FFmpeg full decode check failed.")
        return OutputValidationReport(
            verdict_text="Recovered output has decoding errors.",
            state=RecoveryState.PARTIALLY_RECOVERED,
            state_label=STATE_LABELS[RecoveryState.PARTIALLY_RECOVERED],
            output_exists=True,
            output_size_bytes=out_size,
            within_workspace=True,
            media_info=out_media,
            decode_result=decode_res,
            known_issues=issues,
        )

    if issues:
        return OutputValidationReport(
            verdict_text="Recovery partially validated.",
            state=RecoveryState.PARTIALLY_RECOVERED,
            state_label=STATE_LABELS[RecoveryState.PARTIALLY_RECOVERED],
            output_exists=True,
            output_size_bytes=out_size,
            within_workspace=True,
            media_info=out_media,
            decode_result=decode_res,
            known_issues=issues,
        )

    return OutputValidationReport(
        verdict_text="Recovery validated.",
        state=RecoveryState.RECOVERED,
        state_label=STATE_LABELS[RecoveryState.RECOVERED],
        output_exists=True,
        output_size_bytes=out_size,
        within_workspace=True,
        media_info=out_media,
        decode_result=decode_res,
        known_issues=[],
    )


def build_final_report(
    original_filename: str,
    repaired_filename: str,
    original_size_bytes: int,
    original_media: MediaInfo,
    repair_result: RepairEngineResult,
    validation: OutputValidationReport,
) -> FinalRecoveryReport:
    out_media = validation.media_info
    lost_msgs = [str(item["message"]) for item in repair_result.lost_sections if item.get("message")]
    return FinalRecoveryReport(
        original_filename=original_filename,
        repaired_filename=repaired_filename,
        original_size_bytes=original_size_bytes,
        recovered_size_bytes=validation.output_size_bytes,
        original_duration_seconds=original_media.duration_seconds,
        recovered_duration_seconds=out_media.duration_seconds if out_media else None,
        recovered_video_streams=1 if (out_media and out_media.has_video) else 0,
        recovered_audio_streams=1 if (out_media and out_media.has_audio) else 0,
        strategy_used=repair_result.strategy_used,
        validation=validation,
        summary_lines=repair_result.summary,
        lost_messages=lost_msgs,
    )
