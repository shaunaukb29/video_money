# Revora Content & Trust Release

Date: 22 December 2026
Canonical host: https://revora-tech.vercel.app

## Included in this release

- Product-first homepage title and description for the free browser-based MP4/MOV repair tool.
- Google Search Console verification tag preserved in the homepage generator.
- Expanded About page describing the independent project, evidence policy, test environment, limitations and public correction route.
- Expanded Moov Atom guide with safe, read-only FFprobe diagnostics and authoritative technical references.
- Expanded interrupted-recording guide with a safe first-response checklist and limits of structural recovery.
- Expanded reference-video guide with stream-matching instructions and independent-reference versus self-reference definitions.
- Expanded How It Works page with result terminology and the distinction between native decode and sampled browser verification.
- Expanded compatibility matrix with precise tested scenarios and non-supported/unverified cases.
- Expanded recovery evidence page with definitions, selected SHA-256 fingerprints, source references and downloadable structured JSON.
- Privacy notice reviewed against the existing browser-based repair workflow; it remains noindex pending final policy/legal review.
- BreadcrumbList/WebPage JSON-LD on interior pages; WebSite JSON-LD on the homepage.
- Dynamic sitemap lastmod date at build time; eight canonical/indexable URLs remain in the sitemap.

## Explicitly not included

- Existing browser-based repair workflow is a product capability; website copy describes diagnosis, supported recovery attempts, verification and export.
- No claims of naturally damaged footage recovery.
- No claims of unlimited practical file size.
- No universal device, codec or format compatibility claims.
- No claims that Firefox or Safari are supported.
- No claim that production COOP/COEP headers or live application privacy have been verified.
- No fabricated author profiles, credentials, testimonials, reviews or success percentages.

## Local QA performed

- Python static-site generator ran successfully.
- 11 generated HTML files (including legal notice pages and 404) present.
- Eight sitemap URLs present.
- Eight indexable pages have self-referencing canonicals and `index, follow` directives.
- Privacy, terms and licenses remain `noindex`.
- Search Console verification tag appears exactly once in the generated homepage.
- All local internal links resolve to generated files; page-fragment targets checked.
- Structured evidence JSON parses and contains 11 test records.
- JSON-LD blocks parse as JSON.
- No third-party analytics scripts were added.

The browser repair tool is an existing product capability. The content release does not by itself establish universal compatibility or guarantee recovery outcomes.
