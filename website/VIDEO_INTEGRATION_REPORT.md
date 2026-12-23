# Revora — Reference Video Integration Report

- **Branch:** `revora-website-foundation` (isolated worktree `/tmp/revora-website-worktree`; `experiment/browser-opfs-wasm`, `main`, and `staging/upstash-upload` untouched)
- **Target Page:** `https://revora-tech.vercel.app/reference-video/`
- **Date:** 2026-12-23
- **Pushed:** No (awaiting review)

## 1. Integrated Assets (`website/assets/videos/`)
| File | Size | SHA-256 |
|---|---:|---|
| `revora-reference-video.mp4` | `2,517,417` bytes | `6885d83a68ee46c0c32b577852b922472a7eddf3d0fc750e8f24b757ba7e651c` (**matched**) |
| `revora-reference-video-thumbnail.jpg` | `87,038` bytes | `baff62f92b4b6363f55b5ebded31d229243902bb151539c23bbc71cb95776e4d` |
| `revora-reference-video-captions.vtt` | `1,327` bytes | — |

Supporting docs placed in `website/`:
- `revora-reference-video-transcript.md`
- `REVORA_VIDEO_PRODUCTION_REPORT.md`

## 2. Embed & Accessibility Details
- Updated [build_site.py](file:///tmp/revora-website-worktree/website/build_site.py) for `/reference-video/` and regenerated `website/dist/` (`11` static pages, `8` indexable URLs).
- Placed after the introductory explanation and before `How to choose a better reference`, under heading **"Watch: How to choose a reference video"**.
- Native HTML5 `<video>` with `controls`, `playsinline`, `preload="metadata"`, branded `poster`, H.264 MP4 `<source>`, English WebVTT `<track>`, no autoplay, no third-party embeds or tracking.
- Full narration transcript included directly below the player in an accessible `<details>` / `<summary>` expandable section.

## 3. SEO Preservation
- Existing URL (`/reference-video/`), canonical, title, meta description, indexability, internal links, and sitemap structure preserved unchanged.
