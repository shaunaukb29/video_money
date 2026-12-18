# Upstash Blob Deployment Architecture

## 1. Architectural Questions & Findings

### A. Can we expose the FastAPI/Starlette upload endpoint reliably alongside Streamlit?
**Yes — using Streamlit's native ASGI support (`st.App` in Streamlit `1.59.2`).**

Inspected `streamlit.starlette.App` (`st.App`) and `upstash_blob.fastapi.upload_view`:
- `st.App(script_path, routes=[...])` wraps the Streamlit app inside a Starlette/Uvicorn ASGI server (`UvicornRunner`) on the **single managed Streamlit port** (`8501` locally, or the platform-assigned port on Streamlit Community Cloud).
- Custom Starlette/FastAPI routes (such as `/api/upload`) are prepended ahead of Streamlit's internal routes, so `GET /api/upload` and `POST /api/upload` are served on the **exact same origin** as the Streamlit UI.
- `upstash_blob.fastapi.upload_view(uploads)` returns a standard Starlette/ASGI `async def upload(request: Request) -> Response` handler that mounts directly onto `starlette.routing.Route("/api/upload", ..., methods=["GET", "POST"])` or a FastAPI `APIRouter`.

### B. Does Streamlit Community Cloud permit the required routing?
- **Second port:** **No.** Streamlit Community Cloud only routes external HTTP traffic to the single process/port managed by `streamlit run`. Opening a second local port (e.g., `8000`) for Uvicorn is **not** reachable from the public internet.
- **Same-port `st.App` routing:** **Yes.** Because `streamlit run app.py` detects `st.App` and starts `UvicornRunner` on the single managed port, `/api/upload` is served through Streamlit Community Cloud's standard reverse proxy without opening a second port or changing the deployment command.

### C. Is a separate lightweight FastAPI service necessary?
- **Not for the upload-signing handler (`/api/upload`).** Mounting `upload_view(uploads)` via `st.App` keeps the upload handler co-located with Streamlit on the same origin, eliminating cross-origin CORS configuration on the upload-signing API and avoiding cold-start delays.
- **When a separate FastAPI service *would* be needed:** Only if we later offload the heavy `footagefix` / `ffmpeg` processing off Streamlit Community Cloud's 2.7 GB RAM container (as noted in the fallback worker architecture), or if Streamlit Community Cloud's proxy ever blocks custom non-Streamlit paths in a future platform change.

### D. Free hosting fallback options (no mandatory credit card)
If a separate FastAPI service is ever needed, the following options offer free tiers without mandatory payment details:
1. **Render (Free Web Service):** No credit card required; 750 free hours/month; native `uvicorn` support. *Caveat:* Spins down after 15 minutes of inactivity (~50–60 s cold start).
2. **Hugging Face Spaces (Docker / FastAPI):** No credit card required; 2 vCPU / 16 GB RAM free tier; exposes port `7860`. *Caveat:* Sleeps after inactivity; public by default unless set private.
3. **Vercel (Hobby Serverless):** No credit card required; requires `Mangum` ASGI adapter and has serverless execution timeouts.

---

## 2. Recommended Architecture

```text
USER'S BROWSER
  │
  ├── 1. Selects MP4/MOV file (File API, File.slice() — bytes stay in browser)
  ├── 2. @upstash/blob/browser `upload()` requests signed URLs
  │        │
  │        ▼
  │   [Same-Origin] /api/upload (st.App + upstash_blob.fastapi.upload_view)
  │        │  - Validates file size, content-type, route ("main" <= 1 GB, "reference" <= 200 MB)
  │        │  - Generates unique object path (incoming/<uuid>.mp4 or reference/<uuid>.mp4)
  │        │  - Uses UPSTASH_BLOB_TOKEN from server-side secrets (never sent to browser)
  │        │  - Returns short-lived signed upload URLs
  │        ▼
  └── 3. Direct multipart PUTs from Browser -> Upstash Blob (3 concurrent parts)
           │
           ▼
      UPSTASH BLOB (Private Bucket)
           │
           ▼
      on_upload_complete callback records verified upload metadata
           │
           ▼
      Streamlit UI receives only {path, size, etag, original_filename, sha256/verified}
           │
           ▼
      Python Backend streams object to /tmp/video-repair/<job_id>/ -> FootageFix -> FFmpeg verify
```

---

## 3. Free-Tier Capacity & Operational Constraints

Upstash Blob Free Tier limits:
- **Storage:** 1 GB total
- **Monthly Egress:** 10 GB / month
- **Simple Operations:** 10,000 / month
- **Advanced Operations:** 2,000 / month

**Operational implications:**
- **1 GB storage != 1 GB input + 1 GB output.** Storing both an uploaded input and a recovered output simultaneously in Upstash Blob would exceed 1 GB for files > ~500 MB. Therefore:
  1. Immediately after Python streams the uploaded input from Upstash Blob to the local job workspace (`/tmp/video-repair/<job_id>/`), the Upstash input object **must be deleted** (or deleted right after job completion/cleanup) to free bucket storage.
  2. Upload limits (`MAX_UPLOAD_MB = 1024`, `MAX_REFERENCE_UPLOAD_MB = 200`) and processing limits (`MAX_PROCESSING_MB`) are kept as **separate configuration settings**, with active bucket usage tracked before initiating new uploads.
