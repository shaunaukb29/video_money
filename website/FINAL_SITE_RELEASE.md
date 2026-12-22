# Revora final website foundation release

Date: 22 December 2026  
Canonical host: https://revora-tech.vercel.app  
Scope: final website/content/SEO pass before the browser recovery engine is integrated.

## Homepage and workspace

- Product-first homepage headline and navigation.
- Dedicated `#repair-workspace` section above the fold.
- A real local MP4/MOV top-level box pre-check using the browser File API.
- Pre-check reads only small box-header ranges; it does not upload, repair, decode, or certify a video.
- The full recovery engine is designed to connect to the same workspace in the final software integration.
- No fake repair-complete state, success claim, or non-functional repair button is shown.

## E-E-A-T and trust signals

- Visible project-maintainer byline and last-reviewed date on content pages.
- About page explains who maintains Revora, what the project does, how testing is produced, how technical pages are checked, and how to report corrections.
- Public issue-tracker link for corrections and project questions.
- Technical guides cite primary references including Apple QuickTime documentation, the Library of Congress format description, and FFmpeg/FFprobe documentation where relevant.
- Recovery evidence retains source provenance, controlled-fault disclosures, independent/self-reference distinctions, failed cases, partial/inconclusive validation, selected SHA-256 hashes, and the development environment.
- Organization/WebSite and TechArticle/Breadcrumb structured data use the Revora project as publisher/author; no invented person, credential, certification, testimonial, rating, or success statistic.
- No FAQPage or SoftwareApplication markup is added.

## Indexing

- Eight canonical, indexable URLs remain in the sitemap.
- Privacy, terms and licenses pages remain noindex until final service policies and shipped-software notices are ready.
- 404 page remains noindex.
- Google Search Console verification tag is preserved.
- Canonical host remains `https://revora-tech.vercel.app`.
- Sitemap `lastmod` is fixed at the actual content review date (2026-12-22), not recalculated every build.

## Verification performed

- Static site generator executed successfully.
- Playwright Chromium smoke test exercised the local pre-check with synthetic top-level box fixtures: ftyp+moov+mdat and ftyp+mdat.
- Pre-check correctly reported key boxes present and missing-moov/mdat-present respectively.
- Mobile viewport had no horizontal overflow in the tested 390px viewport.
- No browser page errors in the test.
- HTML metadata, canonicals, robots directives, sitemap entries, JSON-LD syntax, evidence JSON parse, and internal anchors checked locally.
- Live production hosting, browser repair-engine integration, and the engine's final privacy/cross-origin isolation audit remain engineering tasks, not website claims.

## Important distinction

E-E-A-T is not a single score or a direct ranking factor. This release applies Google's people-first guidance by improving transparency about the maintainer, sources, testing methods, evidence limits, and corrections. It does not guarantee indexing or rankings.

## Final E-E-A-T / release audit closure

- Visible project-level maintainer attribution and review date are used; no fabricated named experts or credentials.
- About page documents project ownership, scope, testing protocol, technical references, corrections route and evidence limitations.
- Technical pages include project byline and editorial-standards link. The destination anchor is `#editorial-standards`.
- Recovery claims remain scoped to exact test cases, with controlled-damage and reference-type disclosures.
- Eight public URLs are indexable and in the sitemap; `/privacy/`, `/terms/`, `/licenses/`, and `/404.html` are intentionally noindex.
- Google Search Console verification tag is preserved.
- Final local audit: 8 sitemap URLs, 8 indexable pages, 4 intentional noindex documents, 11 evidence JSON records, zero broken local links/anchors, zero missing image alt attributes, and valid JSON-LD on all public pages.
- `python3 -m py_compile build_site.py` and `node --check assets/site.js` pass.
- Live production recrawl/indexing decisions remain controlled by Google; this release does not guarantee rankings.
