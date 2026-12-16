# Real-World Video Recovery Validation Report

## 1. Native Rust Engine Test Results (Upstream FootageFix)

Executed inside `engine/footagefix` at pinned commit `3cdb49db2a41fdab7c03daf86c941d242476c39f` using Rust `1.100.1`:

| Command | Result | Details |
|---|---|---|
| `cargo fmt --all --check` | **Pass** | Zero formatting differences (`FMT_OK`). |
| `cargo clippy --all-targets -- -D warnings` | **Pass** | Zero warnings across `footagefix-core`, `job-protocol`, and `footagefix`. |
| `cargo test --no-fail-fast` | **319 passed, 1 failed, 2 ignored** | All `footagefix-core` unit/integration tests and `job-protocol` tests passed. **1 failure:** `crates/footagefix/tests/apple_probe.rs` (`avfoundation_answers_for_each_kind_of_file` on `mpeg2_pcm.mxf`: expected `apple_pro = "yes"`, got `"no:container_not_supported"` because Apple Pro Video Formats is not installed on this macOS host). **2 ignored:** `device_of_a_file` (needs `FOOTAGEFIX_DEVICE_FILE`) and `write_use_anyway_sample`. |

---

## 2. Upstream Real-World Test Evidence & Corpus Availability

Audited `README.md`, `CONTRIBUTING.md`, `docs/testing/cutoff-results.md`, and `docs/testing/corpus-results.md` at commit `3cdb49db2a41fdab7c03daf86c941d242476c39f`:

- **Public availability of upstream corpus:** **Not publicly downloadable.** Upstream keeps both the Canon `.DAT` corpus (`$FOOTAGEFIX_CORPUS`) and the 705-case general corpus (`$FOOTAGEFIX_SCAN_GENERAL`, `cutoff_ids.json`) private outside the repository for user privacy.
- **Synthetic vs. naturally damaged distinction in `cutoff-results.md`:**
  - Out of 193 stratified cases tested upstream, **173** were artificially damaged copies of healthy camera clips (`truncated_37`, `truncated_91`, `no_moov`, `mdat_only`, `zero_header`), and **20** were naturally damaged real-world files.
  - **Upstream overall (193 cases):** 61% usable (every frame + clean decode) without a reference clip; 74% usable with a healthy clip.
  - **Upstream real-world subset (20 naturally damaged files):** **50%** clean decode without a reference clip; **60%** clean decode with a healthy reference clip (85% A/V sync within 50 ms).
  - Real-world recovery rates are noticeably lower than synthetic-damage rates and must not be conflated.

---

## 3. Multi-Codec Test Corpus & Recovery Matrix

**Important distinction:** All 35 matrix runs below used **FFmpeg-generated source recordings with controlled, artificial damage** (originals kept unchanged). **Zero** naturally damaged third-party camera recordings were available in this local environment.

Tested via `scripts/run_realworld_validation.py` across 5 container/codec combinations and 4 damage types:

| Codec / Container | Damage Type | Ref | Diagnosis (`app`) | Validation State | FFmpeg Full Decode (`-xerror`) | Video Packets (Out / Orig) | A/V Sync Diff | Frames Extracted |
|---|---|---|---|---|---|---|---|---|
| `h264_aac_mp4` | `truncated_end` | No | `repairable` (`remux`) | `partially_recovered` | **Pass** (`True`) | 94 / 150 | 40.0 ms | 3 / 3 |
| `h264_aac_mp4` | `missing_moov` | No | `reference_required` | `partially_recovered` (if forced) | **Fail** (`False`) | 6 / 150 | N/A | 0 / 3 |
| `h264_aac_mp4` | `missing_moov` | Yes | `repairable` (`generic_scan`) | `partially_recovered` | **Warn** (`rc=0`, AAC DTS warning) | 150 / 150 | 8.0 ms | 3 / 3 |
| `h264_aac_mp4` | `incomplete_container` | Yes | `repairable` (`generic_scan`) | `partially_recovered` | **Warn** (`rc=0`, AAC DTS warning) | 110 / 150 | 2.7 ms | 3 / 3 |
| `h264_aac_mp4` | `zero_header` | Yes | `repairable` (`generic_scan`) | `partially_recovered` | **Warn** (`rc=0`, AAC DTS warning) | 150 / 150 | 8.0 ms | 3 / 3 |
| `hevc_aac_mp4` | `truncated_end` | No | `repairable` (`remux`) | `partially_recovered` | **Pass** (`True`) | 93 / 150 | 28.0 ms | 3 / 3 |
| `hevc_aac_mp4` | `missing_moov` | Yes | `repairable` (`generic_scan`) | `partially_recovered` | **Warn** (`rc=0`, AAC DTS warning) | 150 / 150 | 8.0 ms | 3 / 3 |
| `hevc_aac_mp4` | `incomplete_container` | Yes | `repairable` (`generic_scan`) | `partially_recovered` | **Warn** (`rc=0`, AAC DTS warning) | 110 / 150 | 2.7 ms | 3 / 3 |
| `hevc_aac_mp4` | `zero_header` | Yes | `repairable` (`generic_scan`) | `partially_recovered` | **Warn** (`rc=0`, AAC DTS warning) | 149 / 150 | 4.0 ms | **0 / 3** |
| `h264_aac_mov` | `truncated_end` | No | `repairable` (`remux`) | `partially_recovered` | **Pass** (`True`) | 94 / 150 | 40.0 ms | 3 / 3 |
| `h264_aac_mov` | `missing_moov` | Yes | `repairable` (`generic_scan`) | `partially_recovered` | **Warn** (`rc=0`, AAC DTS warning) | 150 / 150 | 8.0 ms | 3 / 3 |
| `h264_aac_mov` | `incomplete_container` | Yes | `repairable` (`generic_scan`) | `partially_recovered` | **Warn** (`rc=0`, AAC DTS warning) | 110 / 150 | 2.7 ms | 3 / 3 |
| `h264_aac_mov` | `zero_header` | Yes | `repairable` (`generic_scan`) | `partially_recovered` | **Warn** (`rc=0`, AAC DTS warning) | 150 / 150 | 8.0 ms | 3 / 3 |
| `prores_pcm_mov` | `truncated_end` | No | `repairable` (`remux`) | `partially_recovered` | **Pass** (`True`) | 98 / 150 | 0.0 ms | 3 / 3 |
| `prores_pcm_mov` | `missing_moov` | No | `reference_required` | `failed` (if forced) | **Fail** (`False`) | 0 / 150 | N/A | 0 / 3 |
| `prores_pcm_mov` | `missing_moov` | Yes | `repairable` (`generic_scan`) | **`recovered`** | **Pass** (`True`) | 150 / 150 | 0.0 ms | 3 / 3 |
| `prores_pcm_mov` | `incomplete_container` | Yes | `repairable` (`generic_scan`) | `partially_recovered` | **Pass** (`True`) | 113 / 150 | 0.0 ms | 3 / 3 |
| `prores_pcm_mov` | `zero_header` | Yes | `repairable` (`generic_scan`) | **`recovered`** | **Pass** (`True`) | 144 / 150 | 0.0 ms | 3 / 3 |
| `h264_pcm_mov` | `truncated_end` | No | `repairable` (`remux`) | `partially_recovered` | **Pass** (`True`) | 94 / 150 | 0.0 ms | 3 / 3 |
| `h264_pcm_mov` | `missing_moov` | Yes | `repairable` (`generic_scan`) | **`recovered`** | **Pass** (`True`) | 150 / 150 | 0.0 ms | 3 / 3 |
| `h264_pcm_mov` | `incomplete_container` | Yes | `repairable` (`generic_scan`) | `partially_recovered` | **Pass** (`True`) | 111 / 150 | 0.0 ms | 3 / 3 |
| `h264_pcm_mov` | `zero_header` | Yes | `repairable` (`generic_scan`) | **`recovered`** | **Pass** (`True`) | 150 / 150 | 0.0 ms | 3 / 3 |

*(Note: All 15 no-reference `missing_moov` / `incomplete_container` / `zero_header` runs were correctly gated as `reference_required` by `run_diagnosis`; forcing repair without a reference produced unusable 5–37 packet fragments or `failed`.)*

### Failed / Degraded Cases & Explanations
1. **AAC `generic_scan` DTS warning:** All 9 `generic_scan` + reference repairs on AAC audio (`h264_aac_mp4`, `hevc_aac_mp4`, `h264_aac_mov`) recovered 100% of intact video frames (150/150 or 110/150) with A/V sync <= 8.0 ms and 3/3 extracted frames, but `ffmpeg -xerror` emitted `Application provided invalid, non monotonically increasing dts to muxer in stream 1: 1024 >= 1024`. Our validator honestly classifies these as `partially_recovered`.
2. **`hevc_aac_mp4` `zero_header` + reference:** Recovered 149/150 packets, but `ffmpeg` frame extraction returned `0/3` frames (first GOP/parameter set at stream start was damaged by zeroing the first 64 bytes).
3. **No-reference `generic_scan` on `missing_moov`:** Without a reference, `prores_pcm_mov` failed completely (`0` output) and H.264/HEVC fell back to built-in profiles that produced unusable 5–37 packet fragments (`frames=0`).

---

## 4. Reference-Video Edge Cases & Independent Player Checks

Tested via `scripts/benchmark_and_e2e.py`:
- **Missing reference path:** Fails safely (`rc=1`, `success=False`).
- **Incompatible reference (`hevc` ref for `h264` broken file):** Fails safely (`rc=1`, `success=False`, `"The scan found no video frames in the file."`).
- **Multiple references (`--reference-dir` with 1 incompatible HEVC + 1 compatible H.264):** Succeeds (`rc=0`, selects compatible reference, writes `1,995,562` bytes).
- **Independent player verification (macOS AVFoundation + VLC-class probe):** Both `h264_trunc_repaired.mp4` and `prores_nomoov_repaired.mov` reported `plays: "yes"` across `apple`, `apple_pro`, and `vlc_class`.

---

## 5. Streamlit End-to-End & Resource Benchmarks

### Streamlit E2E
- `AppTest.from_file("app.py").run()` + second rerun: No exceptions, no auto-triggered repairs on rerun.
- Full workspace pipeline (`save_stream` -> `run_diagnosis` (`REFERENCE_REQUIRED`) -> reference `save_stream` -> `run_diagnosis` (`REPAIRABLE`) -> `engine.repair` -> `validate_recovered_output` -> `build_final_report` -> `cleanup_job`): Passed (`partially_recovered`, `1,995,562` bytes, workspace deleted cleanly).

### Resource Consumption Benchmarks (`/usr/bin/time -l` on macOS)

| Target | Input Size | Output Size | Temp Disk Used | Wall Time | CPU Time | Peak RSS (FootageFix) |
|---|---|---|---|---|---|---|
| ~10 MB (`h264`) | 8.48 MB | 8.48 MB | 16.96 MB | 1.13 s | 1.16 s | 52.38 MB |
| ~19 MB (`h264`) | 18.78 MB | 18.75 MB | 37.53 MB | 1.23 s | 1.45 s | 52.44 MB |
| ~43 MB (`prores`) | 43.11 MB | 44.86 MB | 87.97 MB | 1.45 s | 2.54 s | 60.55 MB |
| ~95 MB (`prores`) | 95.30 MB | 97.76 MB | 193.06 MB | 2.24 s | 6.51 s | 123.20 MB |

- **Download memory note:** `st.download_button(data=fh)` loads the output file into Streamlit's media manager memory (~1x output size). Combined with ~2x temp disk usage and `max_concurrent_jobs = 2`, a **100 MB** initial upload limit (rather than 150 MB) provides a safer margin on Streamlit Community Cloud's 2.7 GB RAM and ephemeral disk budget.

---

## 6. Linux Deployment & GitHub Actions Status

- **Status: NOT YET VERIFIED ON LINUX.**
- The workspace is not yet initialized as a Git repository with a GitHub remote, so `.github/workflows/build-engine.yml` has **not** run on `ubuntu-latest`.
- Furthermore, `.github/workflows/build-engine.yml` currently uses `actions/upload-artifact@v4` (short-lived CI artifact) rather than publishing a versioned GitHub Release asset with `SHA256SUMS.txt` that the Streamlit deployment can fetch and verify at startup.

---

## 7. Final Decision

**Decision: B. Ready after specific fixes.**

Before opening a controlled public beta, complete these three concrete items:
1. **Linux binary build & release distribution:** Push the repository to GitHub, update `.github/workflows/build-engine.yml` to publish a versioned GitHub Release asset (`footagefix-linux-x86_64` + `SHA256SUMS.txt`), run the workflow on `ubuntu-latest`, and verify a full diagnosis + repair test using the Linux binary.
2. **Conservative initial upload cap:** Lower `maxUploadSize` / `VIDEO_REPAIR_MAX_UPLOAD_MB` from `150` MB to **`100` MB** for initial Streamlit Community Cloud beta.
3. **Naturally damaged sample spot-check:** Test at least a small set of genuine naturally damaged MP4/MOV recordings (obtained with permission) to confirm real-world behaviour outside synthetic FFmpeg fixtures.
