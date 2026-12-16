"""FFprobe media inspection and FFmpeg full-decode verification."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class MediaInfo:
    container_format: str | None = None
    duration_seconds: float | None = None
    file_size_bytes: int | None = None
    video_codec: str | None = None
    audio_codec: str | None = None
    width: int | None = None
    height: int | None = None
    fps: float | None = None
    audio_sample_rate: int | None = None
    num_streams: int = 0
    has_video: bool = False
    has_audio: bool = False
    nb_frames: int | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    ffprobe_returncode: int = -1
    ffprobe_stderr: str = ""
    timed_out: bool = False


@dataclass(frozen=True)
class DecodeCheckResult:
    passed: bool
    returncode: int
    stdout: str
    stderr: str
    timed_out: bool = False


def _parse_fps(rate_str: str | None) -> float | None:
    if not rate_str or rate_str in {"0/0", "N/A"}:
        return None
    if "/" in rate_str:
        num_s, den_s = rate_str.split("/", 1)
        try:
            num = float(num_s)
            den = float(den_s)
            return round(num / den, 3) if den > 0 else None
        except ValueError:
            return None
    try:
        return round(float(rate_str), 3)
    except ValueError:
        return None


def _safe_float(val: Any) -> float | None:
    if val is None:
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _safe_int(val: Any) -> int | None:
    if val is None:
        return None
    try:
        return int(val)
    except (TypeError, ValueError):
        return None


def inspect_media(
    path: Path,
    ffprobe_bin: Path | None,
    timeout_seconds: int = 30,
) -> MediaInfo:
    """Run ffprobe and retain partial metadata even on non-zero exit."""
    if ffprobe_bin is None or not ffprobe_bin.is_file():
        return MediaInfo(ffprobe_returncode=-1, ffprobe_stderr="ffprobe executable not found.")

    cmd = [
        str(ffprobe_bin),
        "-v",
        "error",
        "-show_format",
        "-show_streams",
        "-of",
        "json",
        str(path),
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
        return MediaInfo(
            file_size_bytes=path.stat().st_size if path.exists() else None,
            ffprobe_returncode=-1,
            ffprobe_stderr="ffprobe timed out.",
            timed_out=True,
        )

    parsed: dict[str, Any] = {}
    if proc.stdout.strip():
        try:
            parsed = json.loads(proc.stdout)
        except json.JSONDecodeError:
            parsed = {}

    fmt = parsed.get("format") or {}
    streams = parsed.get("streams") or []

    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    fps = None
    nb_frames = None
    if video_stream:
        fps = _parse_fps(video_stream.get("avg_frame_rate")) or _parse_fps(
            video_stream.get("r_frame_rate")
        )
        nb_frames = _safe_int(video_stream.get("nb_frames"))

    return MediaInfo(
        container_format=fmt.get("format_name"),
        duration_seconds=_safe_float(fmt.get("duration")),
        file_size_bytes=_safe_int(fmt.get("size"))
        or (path.stat().st_size if path.exists() else None),
        video_codec=video_stream.get("codec_name") if video_stream else None,
        audio_codec=audio_stream.get("codec_name") if audio_stream else None,
        width=_safe_int(video_stream.get("width")) if video_stream else None,
        height=_safe_int(video_stream.get("height")) if video_stream else None,
        fps=fps,
        audio_sample_rate=_safe_int(audio_stream.get("sample_rate")) if audio_stream else None,
        num_streams=len(streams),
        has_video=video_stream is not None,
        has_audio=audio_stream is not None,
        nb_frames=nb_frames,
        metadata=fmt.get("tags") or {},
        ffprobe_returncode=proc.returncode,
        ffprobe_stderr=proc.stderr.strip(),
        timed_out=False,
    )


def verify_decode(
    path: Path,
    ffmpeg_bin: Path | None,
    timeout_seconds: int = 180,
) -> DecodeCheckResult:
    """Run a full decode test using ffmpeg -xerror -f null -."""
    if ffmpeg_bin is None or not ffmpeg_bin.is_file():
        return DecodeCheckResult(
            passed=False,
            returncode=-1,
            stdout="",
            stderr="ffmpeg executable not found.",
            timed_out=False,
        )

    cmd = [
        str(ffmpeg_bin),
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-i",
        str(path),
        "-f",
        "null",
        "-",
    ]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            shell=False,
        )
    except subprocess.TimeoutExpired as exc:
        return DecodeCheckResult(
            passed=False,
            returncode=-1,
            stdout=(exc.stdout or "") if isinstance(exc.stdout, str) else "",
            stderr="FFmpeg decode verification timed out.",
            timed_out=True,
        )

    stderr = proc.stderr.strip()
    passed = proc.returncode == 0 and not stderr
    return DecodeCheckResult(
        passed=passed,
        returncode=proc.returncode,
        stdout=proc.stdout.strip(),
        stderr=stderr,
        timed_out=False,
    )
