# Revora website

This is Revora's public static website: a live set of video-recovery guides and project information, with the free browser-based repair workspace being prepared for release. The site does not currently accept video uploads or perform repairs.

## Routes

The generator creates ten static routes in `dist/`:

- `/`
- `/moov-atom-not-found/`
- `/recover-interrupted-recording/`
- `/reference-video/`
- `/how-it-works/`
- `/compatibility/`
- `/about/`
- `/privacy/`
- `/terms/`
- `/licenses/`

The homepage and substantive guidance pages are indexable. The privacy, terms and licenses pages are temporary pre-release notices and remain `noindex` until replaced with complete, reviewed documents.

## Local build

From this directory:

```bash
python3 build_site.py
python3 -m http.server 4173 --directory dist
```

Open `http://localhost:4173`.

## Vercel

- Root Directory: `website`
- Framework Preset: Other
- Build Command: leave blank (generated static HTML is committed in `dist/`)
- Output Directory: `dist`
- Install Command: leave blank

The Vercel configuration retains security headers but does not apply a site-wide `X-Robots-Tag: noindex`. Indexability is controlled per-page by the generated robots meta tags.

## Before enabling the repair workspace

1. Integrate the finished browser repair application.
2. Reconcile capability claims with the actual evidence ledger and release tests.
3. Complete the privacy and network audit, then replace the pre-release privacy notice.
4. Complete the software licensing review and publish the final inventory.
5. Publish complete terms and verified contact details.
6. Test the user journey, mobile layout, accessibility, performance and failure handling.
7. Update relevant copy to describe only verified, available functionality.

The current site does not contain fake upload controls, simulated repair results, fabricated testimonials or claims that files are processed locally.
