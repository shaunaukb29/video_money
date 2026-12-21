# Adding this website to the existing repository

The uploaded repository archive did not contain Git history, so this package is an overlay, not a Git commit. Apply it to a fresh clone of `shaunaukb29/video_money`.

```bash
git switch -c revora-website-foundation
# Extract the website-only ZIP at the repository root so it creates ./website/
python3 website/build_site.py
git status --short
```

Review the changes. The existing Streamlit app and its engine files should remain unchanged. Then commit only the website folder:

```bash
git add website
git commit -m "Add Revora static website foundation"
git push -u origin revora-website-foundation
```

Do not push credentials or tokens. Revoke the personal access token that was pasted into chat before using GitHub again.

## Vercel setup

Create a separate Vercel project connected to the repository:

- Project name: `revora` (the `revora.vercel.app` alias is subject to availability in your Vercel account)
- Root Directory: `website`
- Framework Preset: Other
- Build Command: blank
- Output Directory: `dist`
- Install Command: blank

The `website/vercel.json` file applies security headers. Substantive guide pages are indexable; the pre-release privacy, terms and license notices remain noindex in their page metadata. Do not describe the repair workspace as operational until the browser application is integrated and validated.
