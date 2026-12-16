#!/usr/bin/env python3
"""Comprehensive multi-codec corpus generation, reference testing, and independent validation."""

from __future__ import annotations

import json
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import load_config
from src.diagnostics import RecoveryState, run_diagnosis
from src.media_probe import inspect_media, verify_decode
from src.repair.base import RepairRequest
from src.repair.footagefix import FootageFixEngine
from src.reporting import validate_recovered_output
from src.storage import JobWorkspace

CORPUS_DIR = Path("/tmp/footagefix_realworld_corpus")


def run_ffmpeg(args: list[str]) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args],
        check=True,
    )


def find_mp4_box(data: bytes, box_type: bytes) -> tuple[int, int] | None:
    pos = 0
    n = len(data)
    while pos + 8 <= n:
        size = struct.unpack(">I", data[pos : pos + 4])[0]
        kind = data[pos + 4 : pos + 8]
        if size == 1:
            if pos + 16 > n:
                break
            size = struct.unpack(">Q", data[pos + 8 : pos + 16])[0]
        elif size == 0:
            size = n - pos
        if size < 8 or pos + size > n:
            if kind == box_type:
                return (pos, n - pos)
            break
        if kind == box_type:
            return (pos, size)
        pos += size
    return None


def count_stream_packets_and_durations(path: Path) -> dict:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-count_packets",
        "-show_entries",
        "stream=index,codec_type,codec_name,nb_read_packets,duration,time_base",
        "-of",
        "json",
        str(path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0 or not proc.stdout.strip():
        return {"error": proc.stderr.strip()}
    data = json.loads(proc.stdout)
    streams = data.get("streams") or []
    v = next((s for s in streams if s.get("codec_type") == "video"), None)
    a = next((s for s in streams if s.get("codec_type") == "audio"), None)
    v_dur = float(v["duration"]) if v and v.get("duration") else None
    a_dur = float(a["duration"]) if a and a.get("duration") else None
    av_diff_ms = (
        round(abs(v_dur - a_dur) * 1000, 1)
        if (v_dur is not None and a_dur is not None)
        else None
    )
    return {
        "video_packets": int(v["nb_read_packets"]) if v and v.get("nb_read_packets") else None,
        "audio_packets": int(a["nb_read_packets"]) if a and a.get("nb_read_packets") else None,
        "video_dur": v_dur,
        "audio_dur": a_dur,
        "av_diff_ms": av_diff_ms,
    }


def extract_sample_frames(path: Path, out_dir: Path, duration: float | None) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    timestamps = [0.1]
    if duration and duration > 1.0:
        timestamps.append(round(duration * 0.5, 2))
        timestamps.append(round(max(0.2, duration - 0.3), 2))
    extracted = 0
    for idx, ts in enumerate(timestamps):
        img = out_dir / f"frame_{idx}.jpg"
        proc = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-ss",
                str(ts),
                "-i",
                str(path),
                "-frames:v",
                "1",
                str(img),
            ],
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0 and img.is_file() and img.stat().st_size > 1000:
            extracted += 1
    return extracted


def build_corpus() -> list[dict]:
    if CORPUS_DIR.exists():
        shutil.rmtree(CORPUS_DIR)
    CORPUS_DIR.mkdir(parents=True, exist_ok=True)

    specs = [
        {
            "name": "h264_aac_mp4",
            "ext": ".mp4",
            "v_args": ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "main"],
            "a_args": ["-c:a", "aac", "-b:a", "128k"],
            "size": "1280x720",
            "fps": "30",
        },
        {
            "name": "hevc_aac_mp4",
            "ext": ".mp4",
            "v_args": ["-c:v", "libx265", "-pix_fmt", "yuv420p", "-tag:v", "hvc1"],
            "a_args": ["-c:a", "aac", "-b:a", "128k"],
            "size": "1280x720",
            "fps": "30",
        },
        {
            "name": "h264_aac_mov",
            "ext": ".mov",
            "v_args": ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "main"],
            "a_args": ["-c:a", "aac", "-b:a", "128k"],
            "size": "1280x720",
            "fps": "30",
        },
        {
            "name": "prores_pcm_mov",
            "ext": ".mov",
            "v_args": ["-c:v", "prores_ks", "-profile:v", "2", "-pix_fmt", "yuv422p10le"],
            "a_args": ["-c:a", "pcm_s16le"],
            "size": "640x360",
            "fps": "30",
        },
        {
            "name": "h264_pcm_mov",
            "ext": ".mov",
            "v_args": ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "main"],
            "a_args": ["-c:a", "pcm_s16le"],
            "size": "1280x720",
            "fps": "30",
        },
    ]

    entries = []
    for sp in specs:
        sub = CORPUS_DIR / sp["name"]
        sub.mkdir(parents=True, exist_ok=True)
        orig = sub / f"original{sp['ext']}"
        fast = sub / f"faststart{sp['ext']}"
        ref = sub / f"reference{sp['ext']}"

        run_ffmpeg([
            "-f", "lavfi", "-i", f"testsrc2=size={sp['size']}:rate={sp['fps']}:duration=5",
            "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=5",
            *sp["v_args"], *sp["a_args"],
            str(orig),
        ])
        run_ffmpeg(["-i", str(orig), "-c", "copy", "-movflags", "+faststart", str(fast)])
        run_ffmpeg([
            "-f", "lavfi", "-i", f"testsrc2=size={sp['size']}:rate={sp['fps']}:duration=3",
            "-f", "lavfi", "-i", "sine=frequency=880:sample_rate=48000:duration=3",
            *sp["v_args"], *sp["a_args"],
            str(ref),
        ])

        orig_bytes = orig.read_bytes()
        fast_bytes = fast.read_bytes()
        moov_box = find_mp4_box(orig_bytes, b"moov")
        moov_off = moov_box[0] if moov_box else int(len(orig_bytes) * 0.9)

        # 1. Truncated ending (faststart cut at 65%)
        trunc = sub / f"truncated_end{sp['ext']}"
        trunc.write_bytes(fast_bytes[: int(len(fast_bytes) * 0.65)])

        # 2. Missing index (moov stripped)
        no_moov = sub / f"missing_moov{sp['ext']}"
        no_moov.write_bytes(orig_bytes[:moov_off])

        # 3. Incomplete container (moov stripped + last 25% of mdat cut)
        incomp = sub / f"incomplete_container{sp['ext']}"
        incomp.write_bytes(orig_bytes[: int(moov_off * 0.75)])

        # 4. Zeroed header (first 64 bytes zeroed on missing_moov)
        zhead = sub / f"zero_header{sp['ext']}"
        zb = bytearray(orig_bytes[:moov_off])
        for i in range(min(64, len(zb))):
            zb[i] = 0
        zhead.write_bytes(bytes(zb))

        entries.append({
            "spec": sp["name"],
            "ext": sp["ext"],
            "original": orig,
            "reference": ref,
            "damages": {
                "truncated_end": trunc,
                "missing_moov": no_moov,
                "incomplete_container": incomp,
                "zero_header": zhead,
            },
        })
    return entries


def main() -> None:
    cfg = load_config()
    engine = FootageFixEngine(cfg.footagefix_bin, cfg.ffmpeg_bin)
    if not engine.is_available():
        raise SystemExit("FootageFix binary unavailable.")

    corpus = build_corpus()
    results = []

    with tempfile.TemporaryDirectory(prefix="ff_rw_") as td:
        tmp_root = Path(td)
        for item in corpus:
            orig_pkt = count_stream_packets_and_durations(item["original"])
            for dmg_name, dmg_path in item["damages"].items():
                for use_ref in (False, True):
                    # truncated_end uses remux without ref; still test no-ref first, skip ref dup for truncated_end
                    if dmg_name == "truncated_end" and use_ref:
                        continue
                    ws = JobWorkspace.create(tmp_root)
                    inp = ws.input_dir / dmg_path.name
                    shutil.copy2(dmg_path, inp)
                    ref_p = None
                    if use_ref:
                        ref_p = ws.reference_dir / item["reference"].name
                        shutil.copy2(item["reference"], ref_p)

                    diag = run_diagnosis(
                        input_path=inp,
                        engine=engine,
                        ffprobe_bin=cfg.ffprobe_bin,
                        max_upload_bytes=cfg.max_upload_bytes,
                        has_reference=(ref_p is not None),
                        log_path=ws.logs_dir / "diag.log",
                    )

                    out_p = ws.output_dir / f"{dmg_name}_repaired{item['ext']}"
                    t0 = time.perf_counter()
                    rep = engine.repair(
                        RepairRequest(input_path=inp, output_path=out_p, reference_path=ref_p),
                        log_path=ws.logs_dir / "fix.log",
                        timeout_seconds=120,
                    )
                    elapsed = round(time.perf_counter() - t0, 2)

                    val = validate_recovered_output(
                        workspace=ws,
                        output_path=rep.output_path,
                        repair_result=rep,
                        original_media=diag.media_info,
                        ffprobe_bin=cfg.ffprobe_bin,
                        ffmpeg_bin=cfg.ffmpeg_bin,
                    )

                    out_pkt = (
                        count_stream_packets_and_durations(rep.output_path)
                        if val.output_exists and rep.output_path
                        else {}
                    )
                    frames_extracted = (
                        extract_sample_frames(
                            rep.output_path,
                            ws.output_dir / "frames",
                            val.media_info.duration_seconds if val.media_info else None,
                        )
                        if val.output_exists and rep.output_path
                        else 0
                    )

                    row = {
                        "codec": item["spec"],
                        "damage": dmg_name,
                        "with_ref": use_ref,
                        "diag_state": diag.state.value,
                        "diag_method": diag.suggested_method,
                        "repair_rc": rep.returncode,
                        "strategy": rep.strategy_used,
                        "val_state": val.state.value,
                        "val_verdict": val.verdict_text,
                        "decode_passed": val.decode_result.passed if val.decode_result else False,
                        "orig_v_pkts": orig_pkt.get("video_packets"),
                        "out_v_pkts": out_pkt.get("video_packets"),
                        "out_dur": out_pkt.get("video_dur"),
                        "av_diff_ms": out_pkt.get("av_diff_ms"),
                        "frames_extracted": frames_extracted,
                        "elapsed_s": elapsed,
                        "issues": val.known_issues[:2],
                    }
                    results.append(row)
                    print(
                        f"{row['codec']} | {row['damage']} | ref={row['with_ref']} | "
                        f"diag={row['diag_state']} | val={row['val_state']} | "
                        f"decode={row['decode_passed']} | pkts={row['out_v_pkts']}/{row['orig_v_pkts']} | "
                        f"av_diff={row['av_diff_ms']}ms | frames={row['frames_extracted']}"
                    )

    out_json = Path("/tmp/realworld_validation_results.json")
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {len(results)} results to {out_json}")


if __name__ == "__main__":
    main()
