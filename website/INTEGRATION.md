# Website integration notes

This folder is a static website overlay. It does not contain or replace the separately developed Rust/WASM browser repair engine. It deliberately avoids a non-functional upload control.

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

The evidence page describes the development engine and exact test environment. It is not proof that the same tested build is deployed to the public website. Before integration, verify the release artifact, browser compatibility, network/privacy behaviour, file handling and live COOP/COEP headers.
