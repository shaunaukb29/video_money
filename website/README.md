# Revora website

Static, crawlable product website and public recovery evidence library for Revora. This site is separate from the legacy Streamlit application at the repository root. The browser-based repair engine is developed separately and is not integrated into this site yet; no simulated upload form is shown.

## Indexable routes

- `/` — homepage
- `/moov-atom-not-found/` — MP4/MOV container-index guide
- `/recover-interrupted-recording/` — safe first-response and interrupted-recording guide
- `/reference-video/` — reference matching and diagnostic guidance
- `/how-it-works/` — intended workflow and verification status definitions
- `/compatibility/` — tested scenarios and explicit untested formats/devices
- `/about/` — project ownership, testing principles and correction route
- `/recovery-evidence/` — detailed test records, failures, limitations, hashes and structured dataset

Temporary legal/notice routes `/privacy/`, `/terms/` and `/licenses/` remain `noindex` pending final product, privacy and licensing reviews. The 404 page is also `noindex` and is not in the sitemap.

## Build locally

```bash
python3 build_site.py
python3 -m http.server 4173 --directory dist
```

The build uses Python's standard library only. It regenerates `dist/`, the eight-URL sitemap and `robots.txt`. The Google Search Console HTML verification tag is maintained in `build_site.py` and emitted on the homepage.

## Vercel

- Root Directory: `website`
- Framework Preset: Other
- Build Command: blank
- Output Directory: `dist`
- Install Command: blank
- Include files outside root: OFF

The canonical host is `https://revora-tech.vercel.app`. Update `BASE_URL` and regenerate pages if the production hostname changes.

## Evidence and limitations

`recovery-evidence.html` is the human-readable evidence page. `data/recovery-evidence.json` is a curated, machine-readable summary of the development evidence. Camera damage tests are controlled fault injections on healthy originals; no naturally field-corrupted recordings have been tested. Browser verification sampled frames and is never described as complete full-file validation. Synthetic large-file benchmarks are not camera-compatibility tests.

No paid file-size tiers are planned. This is not an unlimited-capacity claim: browser storage, available memory, device resources, export support and file format affect practical limits.

## Content and trust standards

- Do not add a device/model compatibility claim without a specific test record.
- Distinguish camera-origin samples from synthetic FFmpeg footage.
- Label controlled damage, independent references, self-references and no-reference attempts.
- Keep failed, partial and inconclusive results visible.
- Do not claim the repair workspace is live until the shipped build is integrated and verified.
- Do not claim privacy or local-only handling for the public repair app until the live hosted application has passed a network audit.
- Do not invent authors, credentials, testimonials, customer counts or success rates.


## Homepage workspace

The homepage includes a local MP4/MOV top-level box pre-check. It reads small byte ranges from the selected file using the browser File API. It does not upload the file, repair it, decode media, inspect nested track tables or certify recoverability. The full recovery engine is intended to connect to the same workspace during the final software integration.

## Content, authorship and evidence policy

- Public technical pages identify the Revora project as their maintainer; no individual credentials or third-party review are implied.
- Recovery claims link to the evidence library and are restricted to the exact test conditions documented.
- Controlled fault injection is labelled separately from naturally damaged recordings.
- Primary technical references are linked where used.
- Failed, partially validated and inconclusive cases remain visible.
- `SITE_REVIEWED_DATE` in `build_site.py` is a fixed content-review date; update it only when content is substantively reviewed again.
- The three legal notice pages remain noindex until final policies and software disclosures are ready.
