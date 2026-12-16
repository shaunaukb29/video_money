"""Diagnostic orchestration and state classification."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any

from src.media_probe import MediaInfo, inspect_media
from src.repair.footagefix import FootageFixEngine
from src.validation import validate_uploaded_file


class RecoveryState(str, Enum):
    HEALTHY = "healthy"
    REPAIRABLE = "repairable"
    REFERENCE_REQUIRED = "reference_required"
    RECOVERED = "recovered"
    PARTIALLY_RECOVERED = "partially_recovered"
    UNSUPPORTED = "unsupported"
    FAILED = "failed"
    ENGINE_ERROR = "engine_error"


STATE_LABELS: dict[RecoveryState, str] = {
    RecoveryState.HEALTHY: "No obvious repair is necessary",
    RecoveryState.REPAIRABLE: "A recovery method is available",
    RecoveryState.REFERENCE_REQUIRED: "Upload a compatible healthy recording",
    RecoveryState.RECOVERED: "Repair completed and validation passed",
    RecoveryState.PARTIALLY_RECOVERED: "Some content was recovered, but errors remain",
    RecoveryState.UNSUPPORTED: "The engine does not support this damage or format",
    RecoveryState.FAILED: "Recovery was attempted but unsuccessful",
    RecoveryState.ENGINE_ERROR: "The repair system encountered an internal error",
}


@dataclass(frozen=True)
class DiagnosisSummary:
    state: RecoveryState
    state_label: str
    detected_format: str
    file_size_bytes: int
    duration_seconds: float | None
    video_stream_desc: str | None
    audio_stream_desc: str | None
    detected_damage: str
    suggested_method: str | None
    reference_required: bool
    reference_recommended: bool
    media_info: MediaInfo
    raw_diagnosis: dict[str, Any] | None = None
    notes: list[str] = field(default_factory=list)


def _format_video_desc(media: MediaInfo, raw: dict[str, Any] | None) -> str | None:
    if media.has_video:
        parts = [media.video_codec or "video"]
        if media.width and media.height:
            parts.append(f"{media.width}x{media.height}")
        if media.fps:
            parts.append(f"{media.fps} fps")
        return ", ".join(parts)
    v = (raw or {}).get("video") or {}
    if v.get("codec"):
        parts = [str(v["codec"])]
        if v.get("width") and v.get("height"):
            parts.append(f"{v['width']}x{v['height']}")
        if v.get("fps"):
            parts.append(f"{v['fps']} fps")
        return ", ".join(parts)
    return None


def _format_audio_desc(media: MediaInfo, raw: dict[str, Any] | None) -> str | None:
    if media.has_audio:
        parts = [media.audio_codec or "audio"]
        if media.audio_sample_rate:
            parts.append(f"{media.audio_sample_rate} Hz")
        return ", ".join(parts)
    a = (raw or {}).get("audio")
    if isinstance(a, dict) and a.get("codec"):
        return str(a["codec"])
    if isinstance(a, str) and a:
        return a
    return None


def _pick_suggested_method(raw: dict[str, Any] | None) -> tuple[str | None, bool]:
    """Return (method_name, needs_reference)."""
    strategies = (raw or {}).get("strategies") or []
    applicable: list[str] = []
    needs_ref = False
    for entry in strategies:
        strat = entry.get("strategy")
        app = entry.get("applicability") or {}
        st = app.get("state")
        if st == "applicable" and strat:
            applicable.append(str(strat))
        elif st == "needs_reference":
            needs_ref = True

    if "remux" in applicable:
        return "remux", False
    if "canon_repi" in applicable:
        return "canon_repi", False
    if "generic_scan" in applicable:
        return "generic_scan", False
    if applicable:
        return applicable[0], False
    return None, needs_ref


def run_diagnosis(
    input_path: Path,
    engine: FootageFixEngine,
    ffprobe_bin: Path | None,
    max_upload_bytes: int,
    has_reference: bool = False,
    log_path: Path | None = None,
    timeout_seconds: int = 30,
) -> DiagnosisSummary:
    """Validate input, run FFprobe, run FootageFix diagnose, and classify state."""
    val = validate_uploaded_file(input_path, max_upload_bytes)
    media = inspect_media(input_path, ffprobe_bin, timeout_seconds=timeout_seconds)

    if not val.valid:
        return DiagnosisSummary(
            state=RecoveryState.UNSUPPORTED,
            state_label=STATE_LABELS[RecoveryState.UNSUPPORTED],
            detected_format=val.extension.lstrip(".").upper() or "Unknown",
            file_size_bytes=val.file_size,
            duration_seconds=media.duration_seconds,
            video_stream_desc=_format_video_desc(media, None),
            audio_stream_desc=_format_audio_desc(media, None),
            detected_damage=val.reason or "Invalid or unsupported file.",
            suggested_method=None,
            reference_required=False,
            reference_recommended=False,
            media_info=media,
        )

    if not engine.is_available():
        return DiagnosisSummary(
            state=RecoveryState.ENGINE_ERROR,
            state_label=STATE_LABELS[RecoveryState.ENGINE_ERROR],
            detected_format=val.extension.lstrip(".").upper(),
            file_size_bytes=val.file_size,
            duration_seconds=media.duration_seconds,
            video_stream_desc=_format_video_desc(media, None),
            audio_stream_desc=_format_audio_desc(media, None),
            detected_damage="The repair engine is currently unavailable on the server.",
            suggested_method=None,
            reference_required=False,
            reference_recommended=False,
            media_info=media,
        )

    diag_res = engine.diagnose(input_path, log_path=log_path, timeout_seconds=timeout_seconds)
    if not diag_res.success or diag_res.raw_diagnosis is None:
        err_msg = "Could not complete diagnosis."
        if diag_res.timed_out:
            err_msg = "Diagnosis timed out."
        elif diag_res.error_event and diag_res.error_event.get("message"):
            err_msg = str(diag_res.error_event["message"])
        return DiagnosisSummary(
            state=RecoveryState.ENGINE_ERROR,
            state_label=STATE_LABELS[RecoveryState.ENGINE_ERROR],
            detected_format=val.extension.lstrip(".").upper(),
            file_size_bytes=val.file_size,
            duration_seconds=media.duration_seconds,
            video_stream_desc=_format_video_desc(media, None),
            audio_stream_desc=_format_audio_desc(media, None),
            detected_damage=err_msg,
            suggested_method=None,
            reference_required=False,
            reference_recommended=False,
            media_info=media,
        )

    raw = diag_res.raw_diagnosis
    verdict = raw.get("verdict") or {}
    verdict_kind = str(verdict.get("kind") or "")
    verdict_msg = str(verdict.get("message") or "Diagnosis complete.")
    container = str(raw.get("container") or val.extension.lstrip(".")).upper()
    video_raw = raw.get("video") or {}
    in_band_ps = video_raw.get("in_band_parameter_sets")
    suggested_method, strat_needs_ref = _pick_suggested_method(raw)
    has_canon = raw.get("canon") is not None

    if verdict_kind == "healthy":
        state = RecoveryState.HEALTHY
        ref_required = False
        ref_recommended = False
    elif verdict_kind in {"not_a_video", "empty", "unsupported"}:
        state = RecoveryState.UNSUPPORTED
        ref_required = False
        ref_recommended = False
    elif verdict_kind in {"missing_index", "damaged_index"} and not has_canon:
        # Missing/damaged moov without in-band parameter sets requires a healthy reference
        # clip for reliable generic_scan recovery.
        needs_ref = (in_band_ps is False) or strat_needs_ref or ("healthy clip" in verdict_msg.lower())
        if needs_ref and not has_reference:
            state = RecoveryState.REFERENCE_REQUIRED
            ref_required = True
            ref_recommended = True
        elif suggested_method is not None:
            state = RecoveryState.REPAIRABLE
            ref_required = False
            ref_recommended = needs_ref
        else:
            state = RecoveryState.UNSUPPORTED
            ref_required = False
            ref_recommended = False
    elif suggested_method is not None:
        state = RecoveryState.REPAIRABLE
        ref_required = False
        ref_recommended = strat_needs_ref
    elif strat_needs_ref and not has_reference:
        state = RecoveryState.REFERENCE_REQUIRED
        ref_required = True
        ref_recommended = True
    else:
        state = RecoveryState.UNSUPPORTED
        ref_required = False
        ref_recommended = False

    return DiagnosisSummary(
        state=state,
        state_label=STATE_LABELS[state],
        detected_format=container,
        file_size_bytes=val.file_size,
        duration_seconds=media.duration_seconds,
        video_stream_desc=_format_video_desc(media, raw),
        audio_stream_desc=_format_audio_desc(media, raw),
        detected_damage=verdict_msg,
        suggested_method=suggested_method,
        reference_required=ref_required,
        reference_recommended=ref_recommended,
        media_info=media,
        raw_diagnosis=raw,
        notes=list(raw.get("notes") or []),
    )
