# Revora website

Static, crawlable product website and public recovery evidence library for Revora. The public product is a working browser-based MP4/MOV repair tool. This repository's website source and generated static pages describe the product, its workflow and the exact limits of published recovery evidence.

## Indexable routes

- `/` — homepage
- `/moov-atom-not-found/` — MP4/MOV container-index guide
- `/recover-interrupted-recording/` — safe first-response and interrupted-recording guide
- `/reference-video/` — reference matching and diagnostic guidance
- `/reference-video/watch/` — dedicated video watch page and transcript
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

The build uses Python's standard library only. It regenerates all pages and assets in `dist/`, the nine-URL sitemap and `robots.txt`. Vercel runs this build command for every deployment, so it does not rely on previously generated files being current. The Google Search Console HTML verification tag is maintained in `build_site.py` and emitted on the homepage.

## Vercel

- Root Directory: `website`
- Framework Preset: Other
- Build Command: `python3 build_site.py` (enforced by `website/vercel.json`)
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
- Describe the browser-based repair workflow as an existing product capability; do not revert to outdated pre-check-only wording.
- Describe browser-side media processing accurately; do not claim that the entire website makes no network requests.
- Do not invent authors, credentials, testimonials, customer counts or success rates.


## Homepage workspace

The homepage promotes Revora's browser-based MP4/MOV repair workflow: diagnose the selected recording, attempt a supported recovery method, verify the output and export the result. The recovery engine uses WebAssembly and browser-managed job storage (OPFS), with separate input, working and output data. Keep privacy statements aligned with the actual deployed network and file-handling behaviour.

## Content, authorship and evidence policy

- Public technical pages identify the Revora project as their maintainer; no individual credentials or third-party review are implied.
- Recovery claims link to the evidence library and are restricted to the exact test conditions documented.
- Controlled fault injection is labelled separately from naturally damaged recordings.
- Primary technical references are linked where used.
- Failed, partially validated and inconclusive cases remain visible.
- `SITE_REVIEWED_DATE` in `build_site.py` is a fixed content-review date; update it only when content is substantively reviewed again.
- The three legal notice pages remain noindex until final policies and software disclosures are ready.

## Release validation

Every website build runs an automated search-readiness audit. It checks that public pages have unique titles and descriptions, one H1, a self-referencing canonical, an indexable robots directive and valid JSON-LD. It also checks internal links and fragment targets, image alt attributes, sitemap coverage, the intended noindex status of legal preview pages and the homepage Search Console verification tag.

GitHub Actions runs the same build on pushes to `main` and `revora-website-foundation`, and checks the Python generator and website JavaScript syntax before generating the site.
