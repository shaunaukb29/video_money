# Release Verification Report (`video-engine-v0.1.0`)

## 1. Release & Asset Verification

- **Release URL:** `https://github.com/shaunaukb29/video_money/releases/tag/video-engine-v0.1.0`
- **Downloaded Assets (into `/tmp/release_verify_v010/`):**
  - `footagefix-linux-x86_64` (`5,997 KB` / `6,141,624` bytes)
  - `SHA256SUMS.txt` (`90` bytes)
  - `BUILD_INFO.txt` (`215` bytes)

### Checksum Verification
Executed `shasum -a 256 -c SHA256SUMS.txt`:
- Result: **`footagefix-linux-x86_64: OK`**
- SHA-256: `f612853d9a7ccf2060a2586c00d5a96b750c106beef38089aff58d7e6cc06d70`
- Verified `src.validation.verify_binary_checksum()` against the downloaded binary: **Pass**.

### Binary Architecture Verification
Executed `file footagefix-linux-x86_64` (binary was **not** executed on macOS):
- Output: `ELF 64-bit LSB pie executable, x86-64, version 1 (SYSV), dynamically linked, interpreter /lib64/ld-linux-x86-64.so.2, for GNU/Linux 3.2.0, BuildID[sha1]=c9b24e6dfb2a41098a8effc13a42d2c5343cf13d, not stripped`
- Confirmed: **Linux x86-64 ELF executable**.

### `BUILD_INFO.txt` Verification
```text
footagefix_commit=3cdb49db2a41fdab7c03daf86c941d242476c39f
rustc_version=rustc 1.100.1 (20ddd0171 2026-11-25)
cargo_version=cargo 1.100.1 (3acc79c0c 2026-11-05)
target=Linux-x86_64
built_at_utc=2026-12-16T16:38:22Z
```
- Confirmed: Matches pinned FootageFix commit `3cdb49db2a41fdab7c03daf86c941d242476c39f`.

---

## 2. `src/engine_bootstrap.py` Compatibility

- `resolve_or_fetch_footagefix(cfg)` downloads from `FOOTAGEFIX_RELEASE_URL` (rejecting any `/releases/latest` URL), verifies `FOOTAGEFIX_SHA256`, and writes to `bin/footagefix` with executable permissions.
- Direct pinned URL for this release:
  - `FOOTAGEFIX_RELEASE_URL="https://github.com/shaunaukb29/video_money/releases/download/video-engine-v0.1.0/footagefix-linux-x86_64"`
  - `FOOTAGEFIX_SHA256="f612853d9a7ccf2060a2586c00d5a96b750c106beef38089aff58d7e6cc06d70"`
- Asset names and URL format match `src/engine_bootstrap.py` exactly.

---

## 3. Documentation & Test Consistency

- Updated `README.md` to advertise **`100 MB`** (matching `.streamlit/config.toml` and `src/config.py`) and document `FOOTAGEFIX_RELEASE_URL` + `FOOTAGEFIX_SHA256`.
- Re-ran `python3 -m unittest discover -s tests -v`: **17/17 tests passed** (`OK` in `8.895s`).

---

## 4. Deployment Status

- Release `video-engine-v0.1.0` assets, checksums, commit provenance, and bootstrap URLs are verified.
- **Not deployed yet** (per instruction). Ready for Streamlit Community Cloud deployment when requested.
