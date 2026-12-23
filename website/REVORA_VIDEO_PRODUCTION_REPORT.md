# Revora Video Production Report — Choosing the Right Reference Video

- **Title:** How to Choose a Reference Video for MP4 & MOV Repair
- **Target Page:** `https://revora-tech.vercel.app/reference-video/`
- **Date:** 2026-12-23
- **Status:** Exported locally and verified with FFprobe / FFmpeg (not published or pushed).

---

## 1. Deliverables Produced
| File | Details |
|---|---|
| [revora-reference-video.mp4](file:///Users/shaunaukbasu/Downloads/Video%20Fix/revora-reference-video.mp4) | `1920×1080` (16:9), H.264 (`yuv420p`, `30 fps`, CRF `20`) + AAC (`48 kHz`, stereo, `192 kbps`), `+faststart`, **`70.25 s`**, **`2,517,417` bytes** |
| [revora-reference-video-thumbnail.jpg](file:///Users/shaunaukbasu/Downloads/Video%20Fix/revora-reference-video-thumbnail.jpg) | `1280×720` branded JPEG thumbnail |
| [revora-reference-video-transcript.md](file:///Users/shaunaukbasu/Downloads/Video%20Fix/revora-reference-video-transcript.md) | Complete spoken narration + scene descriptions |
| [revora-reference-video-captions.vtt](file:///Users/shaunaukbasu/Downloads/Video%20Fix/revora-reference-video-captions.vtt) | Timed WebVTT captions aligned to synthesized narration |

## 2. Scene Timing Breakdown
| Scene | Duration | Headline |
|---|---:|---|
| `01_intro` | `10.83 s` | WHAT IS A REFERENCE VIDEO? |
| `02_healthy` | `11.92 s` | Same camera. Same mode. Healthy original. |
| `03_settings` | `15.82 s` | Match recording settings, not just brand. |
| `04_mistakes` | `11.47 s` | Preserve originals. Keep reference separate. |
| `05_expectations` | `12.63 s` | Reconstructs structure. Cannot recreate footage. |
| `06_closing` | `7.56 s` | Your footage deserves a second chance. |
| **Total** | **`70.25 s`** | — |

## 3. Tools & Sources
- **Visuals:** Original illustrative diagrams generated via Python `Pillow 12.2.0` using Revora's deep navy (`#0D1B2A`), rose/raspberry (`#C93B6B`), and ivory (`#F8F5F0`) palette. Clearly labelled `Illustrative Diagram` in footer; zero stock footage, zero fake UI or testimonials.
- **Narration:** Local macOS speech synthesis (`say -v Samantha -r 162`).
- **Encoding & Muxing:** `ffmpeg 9.0.2` (`libx264` + `aac`, `+faststart`).

## 4. Production Limitations
- Visuals are clean, high-contrast static slide diagrams (no animated transitions or human voiceover recording yet).
- Replacing the TTS voiceover with a studio narration or adding subtle crossfades can be done later without changing the script or VTT structure.
- No repair engine, camera profile, or experimental branch code was modified.
