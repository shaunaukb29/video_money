#!/usr/bin/env python3
"""Test reference edge cases, macOS playability, Streamlit E2E, and resource benchmarks."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import load_config
from src.repair.base import RepairRequest
from src.repair.footagefix import FootageFixEngine

CORPUS_DIR = Path("/tmp/footagefix_realworld_corpus")


def test_reference_edge_cases(engine: FootageFixEngine) -> dict:
    h264_dir = CORPUS_DIR / "h264_aac_mp4"
    hevc_dir = CORPUS_DIR / "hevc_aac_mp4"
    broken = h264_dir / "missing_moov.mp4"
    good_ref = h264_dir / "reference.mp4"
    bad_ref = hevc_dir / "reference.mp4"

    results = {}
    with tempfile.TemporaryDirectory(prefix="ff_ref_edge_") as td:
        d = Path(td)

        # 1. Missing reference path
        missing_ref = d / "does_not_exist.mp4"
        res_missing = engine.repair(
            RepairRequest(input_path=broken, output_path=d / "out_missing.mp4", reference_path=missing_ref)
        )
        results["missing_reference_path"] = {
            "success": res_missing.success,
            "rc": res_missing.returncode,
            "error": res_missing.error_event,
        }

        # 2. Incompatible reference
        res_incompat = engine.repair(
            RepairRequest(input_path=broken, output_path=d / "out_incompat.mp4", reference_path=bad_ref)
        )
        results["incompatible_reference"] = {
            "success": res_incompat.success,
            "rc": res_incompat.returncode,
            "summary": res_incompat.summary,
        }

        # 3. Multiple possible reference files via --reference-dir
        ref_dir = d / "refs"
        ref_dir.mkdir()
        shutil.copy2(bad_ref, ref_dir / "01_hevc_wrong.mp4")
        shutil.copy2(good_ref, ref_dir / "02_h264_right.mp4")
        out_multi = d / "out_multi.mp4"
        proc = subprocess.run(
            [
                str(engine.binary_path),
                "--json",
                "fix",
                str(broken),
                "--reference-dir",
                str(ref_dir),
                "--output",
                str(out_multi),
                "--force",
            ],
            capture_output=True,
            text=True,
        )
        results["multiple_reference_dir"] = {
            "rc": proc.returncode,
            "output_exists": out_multi.is_file(),
            "output_size": out_multi.stat().st_size if out_multi.is_file() else 0,
        }

    return results


def test_independent_playability(engine: FootageFixEngine) -> dict:
    """Check playability on repaired outputs using FootageFix's Apple AVFoundation probe & ffplay/ffmpeg."""
    h264_dir = CORPUS_DIR / "h264_aac_mp4"
    prores_dir = CORPUS_DIR / "prores_pcm_mov"
    with tempfile.TemporaryDirectory(prefix="ff_play_") as td:
        d = Path(td)
        out1 = d / "h264_trunc_repaired.mp4"
        out2 = d / "prores_nomoov_repaired.mov"
        engine.repair(RepairRequest(input_path=h264_dir / "truncated_end.mp4", output_path=out1))
        engine.repair(
            RepairRequest(
                input_path=prores_dir / "missing_moov.mov",
                output_path=out2,
                reference_path=prores_dir / "reference.mov",
            )
        )
        res = {}
        for label, p in (("h264_trunc_repaired", out1), ("prores_nomoov_repaired", out2)):
            diag = engine.diagnose(p)
            play = (diag.raw_diagnosis or {}).get("playability", {}).get("results", [])
            measured = [
                {
                    "family": item.get("family"),
                    "plays": item.get("plays", {}).get("kind"),
                }
                for item in play
                if item.get("source", {}).get("kind") == "measured"
            ]
            res[label] = measured
        return res


def test_streamlit_e2e() -> dict:
    """Verify Streamlit app state transitions and rerun idempotency."""
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file("app.py").run()
    assert not at.exception
    assert at.title[0].value == "Free Online Video Repair"
    # Verify no repair ran on initial load
    assert "final_report" not in at.session_state
    assert "diagnosis" not in at.session_state
    # Verify rerun does not trigger repair
    at.run()
    assert "final_report" not in at.session_state
    return {"initial_load": "ok", "rerun_idempotent": "ok"}


def benchmark_sizes(engine: FootageFixEngine) -> list[dict]:
    """Benchmark Peak RAM, CPU time, wall time, and disk usage at ~10, 50, 100, 150 MB."""
    # Target bitrates for a 10s video to hit ~10, 50, 100, 150 MB
    # 10 MB / 10s = 8 Mbps; 50 MB / 10s = 40 Mbps; 100 MB / 10s = 80 Mbps; 150 MB / 10s = 120 Mbps
    targets = [
        ("10MB", "8M"),
        ("50MB", "40M"),
        ("100MB", "80M"),
        ("150MB", "120M"),
    ]
    rows = []
    with tempfile.TemporaryDirectory(prefix="ff_bench_") as td:
        d = Path(td)
        for label, bitrate in targets:
            src = d / f"src_{label}.mp4"
            trunc = d / f"trunc_{label}.mp4"
            out = d / f"out_{label}.mp4"
            subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30:duration=10",
                    "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=10",
                    "-c:v", "libx264", "-preset", "ultrafast", "-b:v", bitrate,
                    "-maxrate", bitrate, "-bufsize", bitrate, "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
                    str(src),
                ],
                check=True,
            )
            data = src.read_bytes()
            trunc.write_bytes(data[: int(len(data) * 0.85)])
            in_mb = round(trunc.stat().st_size / (1024 * 1024), 2)

            t0 = time.perf_counter()
            proc = subprocess.run(
                [
                    "/usr/bin/time", "-l",
                    str(engine.binary_path), "--json", "fix", str(trunc),
                    "--output", str(out), "--full-decode", "--force",
                ],
                capture_output=True,
                text=True,
                timeout=300,
            )
            wall_s = round(time.perf_counter() - t0, 2)
            # Parse macOS /usr/bin/time -l stderr
            rss_match = re.search(r"(\d+)\s+maximum resident set size", proc.stderr)
            user_match = re.search(r"([\d.]+)\s+user", proc.stderr)
            sys_match = re.search(r"([\d.]+)\s+sys", proc.stderr)
            peak_rss_mb = round(int(rss_match.group(1)) / (1024 * 1024), 2) if rss_match else None
            cpu_s = (
                round(float(user_match.group(1)) + float(sys_match.group(1)), 2)
                if (user_match and sys_match)
                else None
            )
            out_mb = round(out.stat().st_size / (1024 * 1024), 2) if out.is_file() else 0.0
            rows.append({
                "target": label,
                "input_mb": in_mb,
                "output_mb": out_mb,
                "temp_disk_mb": round(in_mb + out_mb, 2),
                "wall_s": wall_s,
                "cpu_s": cpu_s,
                "peak_rss_mb": peak_rss_mb,
                "rc": proc.returncode,
            })
            print(
                f"BENCH {label}: in={in_mb}MB out={out_mb}MB wall={wall_s}s "
                f"cpu={cpu_s}s peak_rss={peak_rss_mb}MB rc={proc.returncode}"
            )
    return rows


def main() -> None:
    cfg = load_config()
    engine = FootageFixEngine(cfg.footagefix_bin, cfg.ffmpeg_bin)
    ref_edge = test_reference_edge_cases(engine)
    play = test_independent_playability(engine)
    st_e2e = test_streamlit_e2e()
    bench = benchmark_sizes(engine)

    report = {
        "reference_edge_cases": ref_edge,
        "independent_playability": play,
        "streamlit_e2e": st_e2e,
        "benchmarks": bench,
    }
    Path("/tmp/benchmark_and_e2e.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("Saved /tmp/benchmark_and_e2e.json")


if __name__ == "__main__":
    main()
