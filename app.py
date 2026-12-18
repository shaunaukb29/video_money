"""ASGI entrypoint mounting the Upstash Blob upload route alongside Streamlit."""

from __future__ import annotations

import streamlit as st
from starlette.responses import JSONResponse
from starlette.routing import Route
from upstash_blob.fastapi import upload_view

from src.config import load_config
from src.upstash_storage import UploadRegistry, UpstashBlobService


def _build_routes() -> list[Route]:
    cfg = load_config()
    if not cfg.upstash.is_configured:
        async def _unconfigured(_request):
            return JSONResponse(
                {"error": "UPSTASH_BLOB_TOKEN is not configured."},
                status_code=503,
            )

        return [Route("/api/upload", _unconfigured, methods=["GET", "POST"])]

    registry = UploadRegistry(state_file=cfg.temp_root / ".upstash_uploads.json")
    service = UpstashBlobService(cfg.upstash, registry=registry)
    handler = service.build_upload_handler()
    return [Route("/api/upload", upload_view(handler), methods=["GET", "POST"])]


app = st.App("ui.py", routes=_build_routes())
