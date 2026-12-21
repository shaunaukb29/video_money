# Revora website foundation

This directory is a standalone, static website preview. It is intentionally separate from the existing Streamlit application at the repository root. It contains no upload flow and does not integrate the old server-side repair app.

## Current status

- 10 static routes are generated into `dist/` from `build_site.py`.
- The entire preview is `noindex, nofollow` in page metadata and Vercel response headers.
- The sitemap is intentionally empty until launch approval removes the noindex directives.
- The privacy and terms pages are temporary preview notices, not final legal policies.
- The canonical host is currently set to `https://revora.vercel.app`; update `BASE_URL` in `build_site.py` and regenerate all pages when the final custom domain is selected.
- The supplied original Revora logo is retained at `assets/revora-logo-original.png`. The website currently uses a simple vector film-reel mark and live text wordmark so it renders crisply at small sizes.

## Local preview

From this directory:

```bash
python3 build_site.py
python3 -m http.server 4173 --directory dist
```

Open `http://localhost:4173`.

## Deploy to Vercel

Create a separate Vercel project connected to this repository and set:

- **Root Directory:** `website`
- **Framework Preset:** Other
- **Build Command:** leave blank (the generated static HTML in `dist/` is already committed)
- **Output Directory:** `dist`
- **Install Command:** leave blank

Deploy as a preview while the `noindex` safeguards remain. Do not submit this preview to Search Console or treat it as the public product launch.

## Before public indexing / launch

1. Integrate the final browser-based repair application and verify the end-to-end workflow.
2. Reconcile device/format/damage claims with the final evidence ledger.
3. Complete the privacy/network audit and publish a real privacy notice.
4. Complete the licensing review and publish required notices.
5. Finalise terms, contact details and custom-domain decision.
6. Review and approve all content claims.
7. Change the canonical base URL to the final domain.
8. Remove the noindex tags and `X-Robots-Tag` header only after approval.
9. Populate `sitemap.xml` with only canonical, indexable, successful routes and add its URL to `robots.txt`.
10. Run a final crawl, accessibility check, link check and deployment test.

The site deliberately does not contain fabricated tool functionality, upload controls, testimonials, reviews, or claims that files are processed locally.
