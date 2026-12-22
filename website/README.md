# Revora website

Static, crawlable product website and public recovery evidence library for Revora. This site is separate from the legacy Streamlit app at the repository root. The browser-based repair engine is developed separately and is not integrated into this site yet; no simulated upload form is shown.

## Indexable routes

- `/` — homepage
- `/moov-atom-not-found/`
- `/recover-interrupted-recording/`
- `/reference-video/`
- `/how-it-works/`
- `/compatibility/`
- `/about/`
- `/recovery-evidence/`

Temporary legal/notice routes `/privacy/`, `/terms/` and `/licenses/` remain noindex pending final reviews.

## Build locally

```bash
python3 build_site.py
python3 -m http.server 4173 --directory dist
```

## Vercel

- Root Directory: `website`
- Framework Preset: Other
- Build Command: blank
- Output Directory: `dist`
- Install Command: blank
- Include files outside root: OFF

The canonical host is `https://revora-tech.vercel.app`. Update `BASE_URL` and regenerate pages if the production hostname changes.

## Evidence and limitations

`recovery-evidence.html` is the human-readable evidence page. `data/recovery-evidence.json` is a curated, machine-readable summary of the user-supplied development evidence. Camera damage tests are controlled fault injections on healthy originals; no naturally field-corrupted recordings have been tested. Browser verification sampled frames and is never described as complete full-file validation. Synthetic large-file benchmarks are not camera-compatibility tests.

No paid file-size tiers are planned. This is not an unlimited-capacity claim: browser storage, available memory, device resources, export support and file format affect practical limits.
