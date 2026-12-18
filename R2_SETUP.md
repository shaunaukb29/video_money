# Cloudflare R2 Setup Guide

This application uses Cloudflare R2 (via its S3-compatible API) for direct browser-to-storage multipart uploads so large video files do not pass through Streamlit's HTTP request body.

---

## 1. Create a Private R2 Bucket

1. Log in to the **Cloudflare Dashboard** and navigate to **R2 Object Storage**.
2. Click **Create bucket**.
3. Choose a bucket name (e.g. `video-repair-uploads`) and leave public access **disabled** (the bucket must remain private).
4. Note your **Cloudflare Account ID** from the R2 overview sidebar.

---

## 2. Create Scoped R2 API Credentials

1. In **R2 Object Storage**, click **Manage R2 API Tokens** -> **Create API token**.
2. Configure **Permissions**: **Object Read & Write**.
3. Configure **Specify bucket(s)**: select **Apply to specific buckets only** and choose your private bucket (`video-repair-uploads`).
4. Create the token and securely save:
   - `Access Key ID` -> `R2_ACCESS_KEY_ID`
   - `Secret Access Key` -> `R2_SECRET_ACCESS_KEY`

> Never commit these credentials to Git or expose them in browser JavaScript/HTML.

---

## 3. Configure Bucket CORS Policy

In your R2 bucket **Settings -> CORS Policy**, add the following JSON policy (replace `https://YOUR-APP.streamlit.app` with your actual deployed Streamlit origin; do **not** use `"*"` in production):

```json
[
  {
    "AllowedOrigins": [
      "https://YOUR-APP.streamlit.app",
      "http://localhost:8501"
    ],
    "AllowedMethods": [
      "PUT",
      "GET"
    ],
    "AllowedHeaders": [
      "*"
    ],
    "ExposeHeaders": [
      "ETag"
    ],
    "MaxAgeSeconds": 3600
  }
]
```

- `ExposeHeaders: ["ETag"]` is **required** so the browser's `XMLHttpRequest` can read `xhr.getResponseHeader("ETag")` for each uploaded part.

---

## 4. Configure 1-Day Lifecycle Cleanup Policy

In your R2 bucket **Settings -> Object Lifecycle Rules**, add rules as a cleanup safety net for abandoned uploads and temporary objects:

1. **Abort incomplete multipart uploads:**
   - Scope: All objects in bucket
   - Action: **Abort incomplete multipart upload** after **1 day**.
2. **Expire temporary objects:**
   - Prefix `incoming/`: Delete objects after **1 day**.
   - Prefix `reference/`: Delete objects after **1 day**.
   - Prefix `output/`: Delete objects after **1 day**.

---

## 5. Configure Streamlit Secrets

Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` (for local runs) or paste into **Streamlit Community Cloud -> App Settings -> Secrets**:

```toml
CLOUDFLARE_ACCOUNT_ID = "your-cloudflare-account-id"
R2_ACCESS_KEY_ID = "your-r2-access-key-id"
R2_SECRET_ACCESS_KEY = "your-r2-secret-access-key"
R2_BUCKET_NAME = "video-repair-uploads"
```
