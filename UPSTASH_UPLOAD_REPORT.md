# Upstash Blob Browser Upload Integration Report

## 1. Architecture & Implementation Summary

- **Same-origin ASGI mounting (`app.py`):** Uses `st.App("ui.py", routes=[Route("/api/upload", upload_view(handler), methods=["GET", "POST"])])` in Streamlit `1.59.2`. No second port is opened, and `UPSTASH_BLOB_TOKEN` remains strictly server-side.
- **Python Upload Handler (`src/upstash_storage.py`):**
  - Uses `upstash_blob.AsyncUploadHandler` with two `UploadRoute` definitions:
    - `main`: MP4/MOV (`video/mp4`, `video/quicktime`, `application/octet-stream`), `max_size=1024 MB`, `multipart="16mb"`.
    - `reference`: MP4/MOV, `max_size=200 MB`, `multipart="16mb"`.
  - `on_before_upload` validates extension, non-zero size, and route cap, and generates random isolated paths (`incoming/<job_id>/<hex>.<ext>` or `reference/<job_id>/<hex>.<ext>`).
  - `on_upload_complete` records verified upload metadata in `UploadRegistry`.
  - `stream_to_path()` streams objects to local disk via `Bucket.stream(path)` + `blob.iter_bytes()`, computing SHA-256 on the fly without loading the video into Python RAM, and deletes the Upstash object immediately afterward to preserve free-tier 1 GB storage.
- **Browser Upload Component (`src/components/upstash_uploader/`):**
  - Built with `@upstash/blob/browser` (`upload`, `formatBytes`) bundled via `esbuild` into `bundle.js` (20.8 KB) and mounted with `st.components.v2.component()`.
  - Supports drag-and-drop, `.mp4`/`.mov` filtering, real-time progress/speed/ETA, `Pause`, `Resume`, `Retry`, and `Cancel` (`task.pause()`, `task.resume()`, `task.retry()`, `task.cancel()`).
  - Sends only upload metadata (`object_key`, `size`, `etag`, `original_filename`, `job_id`) back to Python.

---

## 2. Automated & Live Test Results

### Mocked Unit & Handler Tests (`python3 -m unittest discover -s tests -v`)
- **27/27 tests passed** (`6.749s`), including `tests/test_upstash_storage.py`:
  - `GET /api/upload?route=main` and `GET /api/upload?route=reference` constraints verification.
  - `stream_to_path` SHA-256 & size verification, plus path traversal rejection.
  - `get_bucket_usage()` and `cleanup_expired_objects()` TTL enforcement.
  - `UploadRegistry` persistence.
- Streamlit `AppTest.from_file("ui.py").run()`: **Passed** (`UI_APPTEST_OK`).

### Live Upstash Blob Integration Tests (`scripts/test_upstash_live.py`)
Executed against the private Upstash Blob bucket configured in `.streamlit/secrets.toml`:

| Test | Size | Multipart Parts | Upload Time | Download Time | SHA-256 Match | Cleanup |
|---|---|---|---|---|---|---|
| Live roundtrip | 10 MB | Single PUT | 3.66 s | 0.84 s | **Pass** | Deleted (`0` left) |
| Live roundtrip | 100 MB | 20 parts (`-20`) | 13.34 s | 11.53 s | **Pass** | Deleted (`0` left) |
| Live roundtrip | 250 MB | 50 parts (`-50`) | 74.05 s | 46.33 s | **Pass** | Deleted (`0` left) |
| Full repair flow | Truncated MP4 | Single PUT | — | — | **Pass** | `diag=repairable`, `val=partially_recovered`, `decode=True` |

- **Bucket state before & after:** `0 objects, 0 bytes` -> `0 objects, 0 bytes`.
- **500 MB / 1 GB live tests:** Not executed in this run to avoid consuming the 10 GB monthly free-tier egress quota unnecessarily; multipart chunking at 50 parts (`250 MB`) is already verified.

---

## 3. Free-Tier & Capacity Notes

- Upstash Blob Free Tier: **1 GB storage**, **10 GB/month egress**, **10,000 simple ops**, **2,000 advanced ops**.
- Upload limits (`MAX_UPLOAD_MB=1024`, `MAX_REFERENCE_UPLOAD_MB=200`) are kept separate from server processing limits (`MAX_PROCESSING_MB=100` default for Streamlit Community Cloud's 2.7 GB RAM).
- Existing GitHub release (`video-engine-v0.1.0`) and public deployment were **not** modified.
