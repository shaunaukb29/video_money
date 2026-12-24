# Website integration notes

This folder contains the crawlable website and product content for Revora. The working browser repair engine is a separate application component; keep its deployment and integration paths aligned with the public website. Do not describe the product as a pre-check-only tool.

## Apply to the website branch

Copy the `website/` folder into the repository on the website branch. Then run:

```bash
python3 website/build_site.py
git status --short
```

Review and commit only website changes. Keep the legacy Streamlit app and Antigravity engine branch separate.

## Vercel

- Root Directory: `website`
- Framework Preset: Other
- Build Command: blank
- Output Directory: `dist`
- Install Command: blank
- Include files outside root directory: OFF

Canonical host: `https://revora-tech.vercel.app`. Eight public routes are listed in the sitemap. Legal notice pages remain noindex. The site generator has no global noindex header.

## Product boundary

The evidence page describes controlled engine tests and their exact environment. Keep claims scoped to those cases. For each release, verify the deployed browser workflow, supported browsers, network/privacy behaviour, file handling, cleanup and COOP/COEP headers.
