# Browser E2E & Streamlit Community Cloud Validation Report

## 1. ASGI Routing Validation (`streamlit run app.py`)

Verified by starting `python3 -m streamlit run app.py --server.port 8501 --server.headless true` and querying the live server:
- `GET http://localhost:8501/api/upload?route=main` -> **`200 OK`**:
  `{"protocol": 1, "constraints": {"contentTypes": ["video/mp4", "video/quicktime", "application/octet-stream"], "maxSize": 1073741824}}`
- `GET http://localhost:8501/api/upload?route=reference` -> **`200 OK`**:
  `{"protocol": 1, "constraints": {"contentTypes": ["video/mp4", "video/quicktime", "application/octet-stream"], "maxSize": 209715200}}`
- `POST /api/upload?route=main`: Verified via `@upstash/blob/browser` client handshake (`UploadInput` Pydantic model validated `job_id` and `category`).

---

## 2. Real Browser E2E Results (Playwright Chromium)

Executed via `scripts/test_browser_e2e.py` against `http://localhost:8501` using the bundled `@upstash/blob/browser` Component V2 (`src/components/upstash_uploader/bundle.js`):

| Test Case | Size | Browser Status | Upload Time | Retrieval SHA-256 Match | Bucket Cleanup |
|---|---|---|---|---|---|
| Pause / Resume / Cancel | 50 MB | `Upload paused.` -> Resumed -> `Upload canceled.` | — | N/A | **Pass** (`0` objects) |
| Direct Browser Upload | 10 MB | `Upload complete and verified.` | 4.32 s | **Pass** (`True`) | **Pass** (`0` objects) |
| Direct Browser Upload (Multipart) | 100 MB | `Upload complete and verified.` | 12.38 s | **Pass** (`True`) | **Pass** (`0` objects) |
| Direct Browser Upload (Multipart) | 250 MB | `Upload complete and verified.` | 30.02 s | **Pass** (`True`) | **Pass** (`0` objects) |

- **Bucket state after E2E suite:** `0 objects, 0 bytes`.
- **Unit & handler tests (`python3 -m unittest discover -s tests -v`):** **28/28 passed**.

---

## 3. Free-Tier Storage Guard

Implemented in `src/upstash_storage.py`:
- `UploadRegistry` tracks in-flight reservations (`reserve`, `release_reservation`, `reserved_bytes` with TTL pruning).
- `on_before_upload` checks `get_bucket_usage().total_bytes + reserved_bytes + file.size <= free_tier_storage_bytes` (1 GB) before issuing signed upload URLs, preventing concurrent main + reference uploads from exceeding the 1 GB free-tier bucket budget.
- Objects are deleted from Upstash immediately after `stream_to_path()` completes local retrieval.
- `MAX_PROCESSING_MB` remains at `100` MB.

---

## 4. Staging Deployment Preparation

- **Staging branch:** `staging/upstash-upload` (pushed to `origin`, preserving `main` untouched).
- **Local secrets:** `.streamlit/secrets.toml` is excluded by `.gitignore` and was **not** committed.
- **Required Streamlit Community Cloud Secrets** for the separate staging app:
  ```toml
  UPSTASH_BLOB_TOKEN = "<your-upstash-blob-token>"
  FOOTAGEFIX_RELEASE_URL = "https://github.com/shaunaukb29/video_money/releases/download/video-engine-v0.1.0/footagefix-linux-x86_64"
  FOOTAGEFIX_SHA256 = "f612853d9a7ccf2060a2586c00d5a96b750c106beef38089aff58d7e6cc06d70"
  ```
- **Entrypoint:** `app.py` on branch `staging/upstash-upload`.

---

## 5. Hosted Application Validation Status & Remaining Blockers

- **Hosted Streamlit Community Cloud URL:** **Not yet tested** (requires creating/deploying the separate staging app from branch `staging/upstash-upload` in Streamlit Community Cloud and providing the staging URL).
- **1 GB recovery claim:** Not yet claimed or demonstrated end-to-end; `MAX_PROCESSING_MB` remains `100` MB until Community Cloud RAM/disk usage is measured on the hosted staging app.
