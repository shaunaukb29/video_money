# Revora — Final Homepage Refinement

Date: 22 December 2026

This release brings the strongest explanatory material from the full recovery methodology onto the homepage while retaining the dedicated `/how-it-works/` page as the deeper reference.

## Homepage additions

- **Different failure types:** explains missing `moov` container indexes, interrupted/truncated recordings, and damaged or missing encoded media; makes clear that an `mdat` box does not prove the media payload is intact.
- **Reference-video requirements:** explains why camera model alone is insufficient and calls out resolution, frame rate, codec profile, bit depth, HDR and audio settings. Clarifies that a reference provides structural information, not missing scenes or samples.
- **Verification:** separates native FFprobe/FFmpeg inspection and decoding from sampled browser WebCodecs checks; explains partially validated, inconclusive, safely blocked and synthetic-benchmark outcomes.
- **Primary technical sources:** links to Apple's QuickTime movie-atom documentation, the Library of Congress QuickTime format description and FFprobe documentation.

## Preserved

- Primary homepage title and H1 targeting free online MP4/MOV video repair.
- Existing browser-based MP4/MOV repair workspace and its honest recovery/verification disclosures.
- Google Search Console verification tag.
- Eight public indexable URLs and existing URL structure.
- Canonical host `https://revora-tech.vercel.app`.
- Sitemap, robots.txt, Organization/WebSite and page-level structured data.
- Intentional noindex on `/privacy/`, `/terms/`, `/licenses/` and `/404.html`.
- The existing recovery evidence dataset and all reported limitations.

## Verification performed

- Static site generator completed and generated the expected routes.
- Eight sitemap URLs; each has one H1, a title, a meta description and a self-referencing canonical.
- No public sitemap URL is marked noindex.
- Legal preview pages and 404 retain noindex.
- No broken internal links or fragment anchors found.
- JSON-LD parses successfully.
- Google verification tag appears once in homepage source.
- JavaScript syntax check passed.
- Headless Chromium DOM/render checks passed at 1440px and 390px widths: one H1, all new sections present, no horizontal overflow, seven FAQ disclosures and no browser console/page errors.

This is a website-content refinement for the existing browser-based recovery tool. The homepage should describe diagnosis, supported repair attempts, output verification and export, while retaining the exact limitations of tested methods.
