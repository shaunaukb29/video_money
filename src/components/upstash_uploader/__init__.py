"""Streamlit Component V2 wrapper for direct browser-to-Upstash-Blob uploads."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import streamlit as st

_ASSET_DIR = Path(__file__).resolve().parent
_BUNDLE_JS = "/* upstash-blob-uploader */\n" + (_ASSET_DIR / "bundle.js").read_text(encoding="utf-8")

_HTML = """
<div class="uv-root">
  <div class="uv-drop" role="button" tabindex="0">
    <div class="uv-title">Select MP4 or MOV video</div>
    <div class="uv-sub">Drag and drop here, or click to browse (direct browser upload)</div>
    <input class="uv-file" type="file" accept=".mp4,.mov,video/mp4,video/quicktime" style="display:none" />
  </div>
  <div class="uv-meta"></div>
  <div class="uv-bar"><div class="uv-bar-fill"></div></div>
  <div class="uv-status"></div>
  <div class="uv-actions" style="display:none">
    <button type="button" class="uv-btn uv-pause" style="display:none">Pause</button>
    <button type="button" class="uv-btn uv-resume" style="display:none">Resume</button>
    <button type="button" class="uv-btn uv-retry" style="display:none">Retry</button>
    <button type="button" class="uv-btn uv-cancel uv-btn-danger" style="display:none">Cancel</button>
  </div>
</div>
"""

_CSS = """
.uv-root { font-family: var(--st-font, sans-serif); color: var(--st-text-color, #111); margin: 0.25rem 0 0.75rem 0; }
.uv-drop {
  border: 1.5px dashed rgba(128, 128, 128, 0.45);
  border-radius: 0.5rem;
  padding: 1rem 1.25rem;
  text-align: center;
  cursor: pointer;
  background: rgba(128, 128, 128, 0.04);
  transition: border-color 0.15s, background 0.15s;
}
.uv-drop:hover, .uv-drop.uv-dragover {
  border-color: var(--st-primary-color, #ff4b4b);
  background: rgba(128, 128, 128, 0.09);
}
.uv-title { font-weight: 600; font-size: 0.95rem; margin-bottom: 0.2rem; }
.uv-sub { font-size: 0.8rem; opacity: 0.75; }
.uv-meta { font-size: 0.82rem; margin-top: 0.5rem; min-height: 1.1rem; }
.uv-bar {
  width: 100%; height: 6px; border-radius: 999px;
  background: rgba(128, 128, 128, 0.2); overflow: hidden; margin-top: 0.35rem;
}
.uv-bar-fill {
  height: 100%; width: 0%; background: var(--st-primary-color, #ff4b4b);
  transition: width 0.15s ease-out;
}
.uv-status { font-size: 0.82rem; margin-top: 0.35rem; min-height: 1.1rem; }
.uv-ok { color: #16a34a; font-weight: 500; }
.uv-warn { color: #d97706; font-weight: 500; }
.uv-err { color: #dc2626; font-weight: 500; }
.uv-info { opacity: 0.85; }
.uv-actions { gap: 0.5rem; margin-top: 0.5rem; }
.uv-btn {
  padding: 0.3rem 0.7rem; font-size: 0.8rem; border-radius: 0.35rem;
  border: 1px solid rgba(128, 128, 128, 0.35); background: transparent;
  color: inherit; cursor: pointer;
}
.uv-btn-danger { border-color: #dc2626; color: #dc2626; }
"""

_COMPONENT = st.components.v2.component(
    name="upstash_video_uploader",
    html=_HTML,
    css=_CSS,
    js=_BUNDLE_JS,
)


def upstash_video_uploader(
    *,
    key: str,
    label: str,
    route_url: str,
    job_id: str,
    category: str,
    max_bytes: int,
) -> dict[str, Any] | None:
    """Render the direct-to-Upstash browser uploader and return the latest trigger event."""
    result = _COMPONENT(
        key=key,
        data={
            "label": label,
            "routeUrl": route_url,
            "jobId": job_id,
            "category": category,
            "maxBytes": max_bytes,
        },
        on_upload_event_change=lambda: None,
    )
    if result is not None and hasattr(result, "upload_event"):
        return result.upload_event
    if isinstance(result, dict):
        return result.get("upload_event")
    return None
