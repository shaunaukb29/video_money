# Free Online Video Repair & Recovery

A public-facing Streamlit web application for diagnosing and repairing corrupted, truncated, or incomplete MP4 and MOV videos using **FootageFix** as the primary repair engine and **FFmpeg / FFprobe** for media inspection and independent decode verification.

## Features

- **Real engine execution:** Every diagnosis and repair runs the native `footagefix` CLI and `ffprobe`/`ffmpeg` binaries.
- **No registration, no payment, no watermarks:** Direct browser upload and download.
- **Independent output verification:** Every repaired file is checked with `ffprobe` and a full `ffmpeg -xerror -f null -` decode pass before being marked `recovered` or `partially_recovered`.
- **Isolated per-job workspaces & TTL cleanup:** Uploads are stored in `/tmp/video-repair/<job-uuid>/`, originals are never overwritten, and temporary files are automatically purged after 60 minutes (or immediately via **Clear Session**).

---

## Supported & Unsupported Formats

### Supported (Initial Release)
- **MP4** and **MOV** containers:
  - Cut-off recordings where the `moov` index is at the start (`remux` strategy).
  - Recordings missing or having a damaged `moov` index (`generic_scan` strategy, typically requiring a healthy reference clip from the same camera/settings).

### Known Unsupported Formats & Scenarios
- **AVCHD** (`.MTS`, `.M2TS`)
- **MXF** (Sony XAVC Intra, Canon XF)
- **Blackmagic RAW** (`.BRAW`)
- **ProRes RAW**, **VP9**
- **Sony `.RSV`**, **Panasonic `.MDT`**, **Canon Cinema RAW Light (`.CRM`)**
- **0-byte / empty files**, non-video files, and audio-only files
- **Apple spatial audio (APAC)** and **VBR Opus** tracks in index-less files (left out while video is rebuilt)

---

## File-Size & Hosting Limitations

- **Initial upload cap:** `150 MB` per file (configured in `.streamlit/config.toml` and `src/config.py` via `VIDEO_REPAIR_MAX_UPLOAD_MB`).
- **Streamlit Community Cloud constraints:** Community Cloud enforces a 200 MB upload ceiling and ~2.7 GB RAM / 2 CPU cores. Multi-gigabyte videos are not supported in this single-node deployment; `MAX_CONCURRENT_JOBS` defaults to `2` to prevent out-of-memory errors.
- **Linux deployment:** Hosting on Linux requires a Linux x86-64 `footagefix` binary (see `.github/workflows/build-engine.yml`). Set `FOOTAGEFIX_BIN` and `FOOTAGEFIX_SHA256` to enforce checksum verification at startup.

---

## Quick Start (Local Development)

### Prerequisites
- Python 3.11+
- Rust & Cargo (stable >= 1.85)
- FFmpeg and FFprobe on `PATH`

### 1. Build the FootageFix CLI
```bash
chmod +x scripts/build_footagefix.sh
./scripts/build_footagefix.sh
```

### 2. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 3. Verify Dependencies
```bash
python3 scripts/check_dependencies.py
```

### 4. Run the Streamlit App
```bash
streamlit run app.py
```

---

## Testing

Generate synthetic test fixtures and run the full test suite:

```bash
python3 scripts/create_test_fixtures.py
python3 scripts/validate_engine.py
python3 -m unittest discover -s tests -v
```
