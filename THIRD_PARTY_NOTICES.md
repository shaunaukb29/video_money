# Third-Party Notices

This application orchestrates the following external tools and libraries as separate subprocesses or Python dependencies:

1. **FootageFix** (`https://github.com/lelanddutcher/video-file-repair`)
   - License: MIT License (`Copyright (c) 2026 Leland Dutcher`)
   - Pinned commit: `3cdb49db2a41fdab7c03daf86c941d242476c39f`
   - Usage: Primary video diagnosis and repair CLI (`footagefix`).

2. **FFmpeg / FFprobe** (`https://ffmpeg.org/`)
   - License: LGPL 2.1+ or GPL 2+ / GPL 3+ depending on the system build configuration.
   - Usage: Media container/stream inspection (`ffprobe`) and full decode verification (`ffmpeg`).

3. **Streamlit** (`https://streamlit.io/`)
   - License: Apache License 2.0
   - Usage: Web application UI framework.

4. **Untrunc** (`https://github.com/anthwlock/untrunc`) — *Optional, not bundled*
   - License: GPL-2.0-or-later
   - Status: The adapter in `src/repair/untrunc.py` is disabled by default and no Untrunc source code or binary is included in this repository.
