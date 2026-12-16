#!/usr/bin/env python3
"""Run repeatable Milestone 1 engine validation against synthetic fixtures."""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

FOOTAGEFIX_BIN = Path("engine/footagefix/target/release/footagefix").resolve()
FIXTURES_DIR = Path("/tmp/footagefix_validation_fixtures")


def run_cmd(cmd: list[str], timeout: int = 60) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def ffprobe_inspect(path: Path) -> dict:
    proc = run_cmd([
        "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)
    ])
    parsed = None
    if proc.stdout.strip():
        try:
            parsed = json.loads(proc.stdout)
        except json.JSONDecodeError:
            pass
    return {
        "returncode": proc.returncode,
        "stderr": proc.stderr.strip(),
        "parsed": parsed,
    }


def ffmpeg_decode_test(path: Path) -> dict:
    proc = run_cmd([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(path), "-f", "null", "-"
    ])
    return {
        "returncode": proc.returncode,
        "stderr": proc.stderr.strip(),
        "passed": proc.returncode == 0 and not proc.stderr.strip(),
    }


def parse_ndjson(stdout: str) -> list[dict]:
    events = []
    for line in stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            events.append({"raw": line})
    return events


def footagefix_diagnose(path: Path) -> dict:
    proc = run_cmd([str(FOOTAGEFIX_BIN), "--json", "diagnose", str(path)])
    events = parse_ndjson(proc.stdout)
    result_event = next((e for e in events if e.get("event") == "result"), None)
    error_event = next((e for e in events if e.get("event") == "error"), None)
    return {
        "returncode": proc.returncode,
        "stderr": proc.stderr.strip(),
        "result": result_event,
        "error": error_event,
        "events": events,
    }


def footagefix_fix(path: Path, out_file: Path, reference: Path | None = None) -> dict:
    cmd = [
        str(FOOTAGEFIX_BIN),
        "--json",
        "fix",
        str(path),
        "--output",
        str(out_file),
        "--full-decode",
        "--force",
    ]
    if reference is not None:
        cmd.extend(["--reference", str(reference)])
    proc = run_cmd(cmd, timeout=120)
    events = parse_ndjson(proc.stdout)
    result_event = next((e for e in events if e.get("event") == "result"), None)
    error_event = next((e for e in events if e.get("event") == "error"), None)
    return {
        "cmd": " ".join(cmd),
        "returncode": proc.returncode,
        "stderr": proc.stderr.strip(),
        "result": result_event,
        "error": error_event,
        "output_exists": out_file.exists(),
        "output_size": out_file.stat().st_size if out_file.exists() else 0,
    }


def main() -> None:
    if not FOOTAGEFIX_BIN.exists():
        raise SystemExit(f"FootageFix binary not found at {FOOTAGEFIX_BIN}")

    cases = [
        ("valid.mp4", None, False),
        ("valid.mov", None, False),
        ("truncated_end.mp4", None, True),
        ("missing_moov.mp4", None, True),
        ("missing_moov.mp4 (with matching ref)", "reference_matching.mp4", True),
        ("missing_moov.mp4 (with incompatible ref)", "reference_incompatible.mp4", True),
        ("damaged_moov.mp4", None, True),
        ("damaged_moov.mp4 (with matching ref)", "reference_matching.mp4", True),
        ("renamed_non_video.mp4", None, True),
        ("empty.mp4", None, True),
        ("audio_only.mp4", None, True),
    ]

    with tempfile.TemporaryDirectory(prefix="ff_val_") as tmp_dir:
        tmp = Path(tmp_dir)
        for idx, (label, ref_name, run_repair) in enumerate(cases):
            filename = label.split(" ")[0]
            target = FIXTURES_DIR / filename
            ref_path = FIXTURES_DIR / ref_name if ref_name else None
            print(f"\n=== [{idx+1}/{len(cases)}] {label} ===")
            probe_in = ffprobe_inspect(target)
            print(f"ffprobe(in): rc={probe_in['returncode']}, err={probe_in['stderr'][:120]!r}")

            diag = footagefix_diagnose(target)
            print(f"diagnose: rc={diag['returncode']}")
            if diag["result"]:
                d = diag["result"].get("diagnosis", {})
                verdict = d.get("verdict", {})
                strats = [
                    (s.get("strategy"), s.get("applicability"))
                    for s in d.get("strategies", [])
                ]
                print(f"  verdict={verdict}")
                print(f"  strategies={strats}")
            elif diag["error"]:
                print(f"  error={diag['error']}")
            else:
                print(f"  raw_events={diag['events']}")

            if run_repair:
                out_file = tmp / f"out_{idx}_{filename}"
                fix_res = footagefix_fix(target, out_file, reference=ref_path)
                print(f"fix: rc={fix_res['returncode']}, out_exists={fix_res['output_exists']}, out_size={fix_res['output_size']}")
                if fix_res["result"]:
                    fix_rep = fix_res["result"].get("fix", {})
                    print(f"  fix_result={fix_rep.get('result')}, summary={fix_rep.get('summary')}, explain={fix_rep.get('explain')}")
                elif fix_res["error"]:
                    print(f"  fix_error={fix_res['error']}")

                if fix_res["output_exists"] and fix_res["output_size"] > 0:
                    probe_out = ffprobe_inspect(out_file)
                    dec_out = ffmpeg_decode_test(out_file)
                    streams = len((probe_out["parsed"] or {}).get("streams", []))
                    dur = ((probe_out["parsed"] or {}).get("format", {}) or {}).get("duration")
                    print(f"  ffprobe(out): rc={probe_out['returncode']}, streams={streams}, duration={dur}")
                    print(f"  decode(out): passed={dec_out['passed']}, rc={dec_out['returncode']}, err={dec_out['stderr'][:150]!r}")


if __name__ == "__main__":
    main()
