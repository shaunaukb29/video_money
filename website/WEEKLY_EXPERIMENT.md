# Revora weekly homepage experiment

## Hypothesis

A diagnostic-first homepage will attract and convert people searching for specific MP4/MOV failures more effectively than a generic repair-tool landing page.

**Variant:** `diagnostic_first`  
**Experiment ID:** `video_repair_homepage_split_v1`  
**Status:** Starts only when this branch is merged and deployed to production.

## Hold conditions

- Keep the homepage positioning and layout unchanged for seven full days, unless there is a real usability or product defect.
- Do not add new indexable URLs during the initial measurement window.
- Do not change Unspool's page strategy to match Revora.
- Avoid multiple simultaneous SEO changes that would make the result impossible to interpret.

## Weekly search snapshot

Use the same English-language US market for the weekly comparison (the existing SEO project is configured for the United States). Keep device type and search depth consistent. Record which Revora URL appears, its position when visible, and which competitors occupy the results. A missing result in one manual search is not proof that a URL is deindexed.

Core query set:
1. `video file won't open`
2. `damaged video file`
3. `corrupted video recording`
4. `moov atom not found`
5. `ffmpeg moov atom not found`
6. `camera died while recording video won't play`
7. `free online MP4 MOV video repair`

Keep informational, diagnostic and tool-intent queries separate. Do not add new pages just because a query is absent from the current results.

## Product funnel events

The homepage sends coarse events to the existing Google Tag Manager data layer. The tracker does not transmit filenames, file sizes, file contents, video metadata or personal data.

- `revora_workspace_loaded`
- `revora_file_selected` — includes only `file_format` (mp4, mov or other)
- `revora_diagnosis_completed` — includes only `diagnosis_outcome` (healthy, repairable, reference_required or unsupported_or_error)
- `revora_recovery_started`
- `revora_verification_completed` — includes only the verification category
- `revora_export_requested`
- `revora_export_result` — saved, download_started, cancelled or failed

These are data-layer events. They appear in GA4 only if the existing GTM container has matching Custom Event triggers and GA4 event tags. Verify that mapping in GTM/GA4 before treating event counts as complete.

## Weekly scorecard

Copy this section into the review note each week.

- Review dates:
- Production deployment date and commit:
- SERP snapshot (US, English; device and depth):
- Homepage organic visits, if available:
- Workspace loads:
- File selections:
- Diagnoses by outcome:
- Recovery starts:
- Verification outcomes:
- Export requests and outcomes:
- Main observed user drop-off:
- Strongest query/page opportunity:
- One action for the next seven days:

Useful directional rates:
- File selection rate = file selections / homepage organic visits.
- Diagnosis completion rate = diagnoses / file selections.
- Recovery start rate = recovery starts / diagnoses.
- Export rate = saved/download-start outcomes / recovery starts.

Do not declare a winner from a handful of sessions. When data is sparse, record the result as directional and keep the variant stable.

## Decision rules

- **No meaningful search visibility yet:** do not respond by generating many pages. Check whether the homepage matches the actual problem queries and whether relevant external discovery is developing.
- **Impressions but weak clicks:** compare the displayed title/snippet and actual query intent before changing metadata.
- **Organic visits but few file selections:** improve the first-screen explanation and the route into the diagnosis workspace.
- **Files selected but few diagnoses:** investigate browser compatibility, storage preflight and diagnosis errors.
- **Diagnoses completed but few recovery starts:** make the outcome and next step clearer; do not pressure users to repair healthy or unsupported files.
- **Recovery starts but few exports:** inspect verification outcomes, browser/device errors and export usability.
- **A clear technical defect:** fix it immediately and annotate the experiment; do not wait for the weekly review.

At each weekly review, choose at most one material homepage/product change for the next cycle.