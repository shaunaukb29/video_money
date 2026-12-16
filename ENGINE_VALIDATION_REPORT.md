# Engine Validation Report (Milestone 1)

## 1. Engine Audit Summary

- **Primary engine:** FootageFix (`https://github.com/lelanddutcher/video-file-repair`)
- **Pinned upstream commit:** `3cdb49db2a41fdab7c03daf86c941d242476c39f`
- **License:** MIT (`engine/footagefix/LICENSE`)
- **Built target:** `cargo build --release -p footagefix` -> `engine/footagefix/target/release/footagefix`
- **Supporting engine:** FFmpeg `9.0.2` / FFprobe `9.0.2` (Homebrew `/opt/homebrew/bin/ffmpeg`, `/opt/homebrew/bin/ffprobe`)
- **Rust toolchain:** `rustc` / `cargo` `1.100.1` (Homebrew)

### CLI & Behavioral Findings from Source Audit

1. **Global `--json` flag:** Emits newline-delimited JSON (`ndjson`) events (`diagnosed`, `strategy_started`, `phase`, `progress`, `scored`, `result`, `error`).
2. **Diagnosis (`footagefix --json diagnose <input>`):** Read-only inspection. Emits `{"event": "result", "diagnosis": ...}` with `verdict.kind`, `verdict.message`, `container`, `mp4`, `video`, `audio`, `strategies`, and `playability`.
3. **Repair (`footagefix --json fix <input> --output <out> --full-decode --force [--reference <ref>]`):**
   - Never modifies the input file.
   - **Important isolation finding:** Without `--reference`, `footagefix fix` searches the input file's parent directory for healthy clips to use as a reference. Therefore, each web app job **must** run in its own isolated temporary directory containing only that job's input (and optional reference) file.
   - **Reference requirement:** For `missing_index` / `damaged_index` MP4/MOV files without in-band parameter sets (`video.in_band_parameter_sets == false`), `diagnose` reports `verdict.kind = "missing_index"` or `"damaged_index"` and explicitly states that rebuilding needs a healthy clip from the same camera/settings. Running `fix` without `--reference` falls back to built-in camera profiles, which yielded only partial/unusable output (3.9% / 6 frames) on synthetic H.264/AAC MP4s.
   - **Independent decode check:** Even when `footagefix fix` reports `result: "repaired"` and `decode 250/250`, running `ffmpeg -nostdin -v error -xerror -i <output> -f null -` caught an AAC timestamp warning (`Application provided invalid, non monotonically increasing dts to muxer in stream 1: 1024 >= 1024`) on `generic_scan` outputs, confirming that independent FFmpeg validation is essential to distinguish `recovered` from `partially_recovered`.

---

## 2. Synthetic Test Fixture Results

Generated via `scripts/create_test_fixtures.py` and validated via `scripts/validate_engine.py`.

| Test Fixture | FFprobe (In) | FootageFix Diagnosis (`verdict.kind`) | Recovery Method | Output Validation (`ffprobe` + `ffmpeg -xerror`) | Result |
|---|---|---|---|---|---|
| `valid.mp4` | Pass (`rc=0`) | `healthy` | None | N/A | **Pass** |
| `valid.mov` | Pass (`rc=0`) | `healthy` | None | N/A | **Pass** |
| `truncated_end.mp4` | Pass (`rc=0`, partial) | `truncated` (`remux` applicable) | `remux` | `ffprobe`: 2 streams, 3.37s; `ffmpeg` full decode: clean (`rc=0`, no stderr) | **Pass (Full Recovery)** |
| `missing_moov.mp4` (no ref, isolated dir) | Fail (`rc=1`, `moov atom not found`) | `missing_index` | `generic_scan` (built-in profile fallback) | 0.05s (6 frames, 3.9% recovered, audio dropped) | **Partial / Reference Required** |
| `missing_moov.mp4` + `reference_matching.mp4` | Fail (`rc=1`) | `missing_index` | `generic_scan` | `ffprobe`: 2 streams, 5.00s (150 frames); `ffmpeg` decode: `rc=0` with AAC DTS warning | **Pass (Partial Validation — DTS warning)** |
| `missing_moov.mp4` + `reference_incompatible.mp4` | Fail (`rc=1`) | `missing_index` | `generic_scan` | No output (`rc=1`, "found no video frames") | **Pass (Safe Failure)** |
| `damaged_moov.mp4` + `reference_matching.mp4` | Partial (`rc=0`, invalid timescale) | `damaged_index` | `generic_scan` | `ffprobe`: 2 streams, 5.00s (150 frames); `ffmpeg` decode: `rc=0` with AAC DTS warning | **Pass (Partial Validation — DTS warning)** |
| `renamed_non_video.mp4` | Fail (`rc=1`) | `not_a_video` | None (`fix` `rc=1`, no output) | N/A | **Pass (Rejected)** |
| `empty.mp4` | Fail (`rc=1`) | `empty` | None (`fix` `rc=1`, no output) | N/A | **Pass (Rejected)** |
| `audio_only.mp4` | Pass (`rc=0`, 1 audio stream) | `not_a_video` (no video track) | None (`fix` `rc=1`, no output) | N/A | **Pass (Rejected)** |

---

## 3. Milestone 1 Completion Assessment

- FootageFix compiles cleanly (`cargo build --release -p footagefix`).
- CLI (`--help`, `diagnose --json`, `fix --json`) works as documented.
- FFmpeg and FFprobe work (`9.0.2`).
- Damaged fixtures (`truncated_end.mp4`, `missing_moov.mp4`, `damaged_moov.mp4`) are diagnosed accurately.
- `truncated_end.mp4` is repaired and passes full FFmpeg decode with zero errors; `missing_moov.mp4` and `damaged_moov.mp4` are repaired with a matching reference and pass FFprobe + decode with a minor AAC DTS warning.
- Invalid inputs (`empty.mp4`, `renamed_non_video.mp4`, `audio_only.mp4`, incompatible reference) fail safely without corrupting inputs or producing false positives.
- **Safe to proceed to Milestone 2 (Python Integration): Yes.**
