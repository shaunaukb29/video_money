#!/usr/bin/env python3
"""Generate Revora's static, noindex preview website using only Python's stdlib."""
from pathlib import Path
from html import escape
import shutil

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
BASE_URL = "https://revora.vercel.app"
SITE_NAME = "Revora"

NAV = [
    ("/how-it-works/", "How it works"),
    ("/compatibility/", "Compatibility"),
    ("/about/", "About"),
]

PAGES = {
    "/": {
        "title": "Free Online Video Repair — Revora",
        "description": "Revora is being built as a free video repair utility. Explore practical guides to damaged MP4 and MOV recordings while the repair workspace is prepared.",
        "label": "A clearer path through damaged footage",
        "h1": "A second chance for damaged footage.",
        "lead": "Revora is being built as a free video repair utility for people facing corrupted, truncated or interrupted recordings. Start with clear guidance; the repair workspace is not live yet.",
        "type": "home",
        "content": """<section class="section"><div class="wrap"><div class="section-heading"><span class="eyebrow">A practical approach</span><h2>Understand the problem before attempting recovery.</h2><p>Video damage can have different causes. A missing container index is not the same as missing video data, and a repair attempt should never be presented as a guarantee.</p></div><div class="card-grid"><article class="info-card"><span class="card-index">01</span><h3>Understand the damage</h3><p>Learn what common MP4 and MOV errors mean and what they do — and do not — tell you about the recording.</p></article><article class="info-card"><span class="card-index">02</span><h3>Know what may be needed</h3><p>Some structural recovery methods may require a healthy reference clip recorded with compatible camera settings.</p></article><article class="info-card"><span class="card-index">03</span><h3>Judge the result carefully</h3><p>A file that opens is not necessarily fully recovered. Verification matters, and limitations should be explained.</p></article></div></div></section>
<section class="section section--flush-top"><div class="wrap"><div class="section-heading"><span class="eyebrow">Video repair guides</span><h2>Start with the issue you're seeing.</h2><p>These preview guides explain common structural problems without promising that every recording can be restored.</p></div><div class="guide-list"><a class="guide-link" href="/moov-atom-not-found/"><div><strong>“Moov atom not found”</strong><span>What the message means and why it appears.</span></div><span class="guide-arrow" aria-hidden="true">↗</span></a><a class="guide-link" href="/recover-interrupted-recording/"><div><strong>Recover an interrupted recording</strong><span>What can happen when recording stops unexpectedly.</span></div><span class="guide-arrow" aria-hidden="true">↗</span></a><a class="guide-link" href="/reference-video/"><div><strong>What is a reference video?</strong><span>When a healthy clip from the same camera may help.</span></div><span class="guide-arrow" aria-hidden="true">↗</span></a><a class="guide-link" href="/compatibility/"><div><strong>Formats and compatibility</strong><span>Why device names alone cannot guarantee recovery.</span></div><span class="guide-arrow" aria-hidden="true">↗</span></a></div></div></section>
<section class="section section--flush-top"><div class="wrap"><div class="honesty-band"><h2>Built around honest outcomes.</h2><p>Revora's aim is to explain what was attempted, what was validated and what remains uncertain. The public repair workflow and its supported cases will be documented only after the final application has been tested.</p></div></div></section>""",
    },
    "/moov-atom-not-found/": {
        "title": "“Moov Atom Not Found” — What It Means | Revora",
        "description": "Understand the “moov atom not found” error in MP4 and MOV videos, why it can happen, and when a reference recording may be needed.",
        "label": "MP4 and MOV container errors",
        "h1": "What does “moov atom not found” mean?",
        "lead": "The message usually points to a problem with the container index in an MP4 or MOV file. It does not, by itself, prove that every frame of video has been lost.",
        "content": """<h2>What is the moov atom?</h2><p>MP4 and MOV files are structured containers made up of data units often called atoms or boxes. The <strong>moov</strong> atom stores information a media player uses to understand the tracks in the file, including timing and sample locations. The actual encoded video and audio samples are commonly stored elsewhere in the container.</p><p>When the moov atom is missing, incomplete or damaged, a player may be unable to locate and interpret the media samples, even when some of that underlying data remains in the file.</p>
<h2>Why might it be missing?</h2><p>Some recordings are not fully finalised until recording stops. If power is lost, a battery is removed, a device crashes or storage is interrupted, the final container index may not be written correctly. File copying or storage damage can also leave the container structure incomplete.</p>
<h2>Does that mean the video is recoverable?</h2><p>Not necessarily. Recovery depends on whether the encoded media data is still present and whether enough information is available to rebuild a usable container. A damaged index and missing media payload are different problems. A repair attempt cannot recreate footage that was never written or has been overwritten.</p><div class="article-callout"><p><strong>Important:</strong> keep the original file unchanged. Work from a copy and avoid recording new footage onto the same storage card until you understand what happened.</p></div>
<h2>When might a reference video be needed?</h2><p>Some recovery approaches need a healthy recording made by the same camera using compatible settings. The reference can help identify stream parameters; it does not contain the missing picture or sound from the damaged recording. See the <a href="/reference-video/">reference video guide</a> for practical matching advice.</p>
<h2>What should you do next?</h2><ol><li>Make a separate copy of the damaged file and preserve the original.</li><li>Note the camera or device, recording mode and circumstances surrounding the interruption.</li><li>Check whether the file is truly empty or whether it contains data despite the playback error.</li><li>Use a repair method that explains its requirements and validates the resulting file.</li></ol><p>Revora's repair workspace is still being prepared. This preview page is informational and does not accept video uploads.</p>""",
    },
    "/recover-interrupted-recording/": {
        "title": "Recover an Interrupted Video Recording | Revora",
        "description": "Learn why a video recording may become unreadable after a battery, power or storage interruption, and what to preserve before attempting recovery.",
        "label": "Recording stopped unexpectedly",
        "h1": "When a video recording is interrupted",
        "lead": "A camera that loses power or stops writing unexpectedly may leave an MP4 or MOV file unfinished. The right next step depends on what was successfully written before the interruption.",
        "content": """<h2>Why an interrupted recording may not open</h2><p>Many camera formats write media data as recording happens but finalise important container information when the recording ends. If the device loses power, the battery is removed, the card is pulled out or the camera crashes, that finalisation step may not complete.</p><p>The resulting file may have an incomplete index, missing metadata or a truncated media stream. Different causes require different recovery approaches.</p>
<h2>What to do first</h2><ol><li><strong>Stop using the recording media.</strong> Avoid making new recordings or copying large files onto the same card.</li><li><strong>Preserve the original.</strong> Copy the damaged file to another storage device and keep an untouched original where possible.</li><li><strong>Record the circumstances.</strong> Note the camera model, recording mode, battery or power event and whether the camera displayed an error.</li><li><strong>Keep healthy samples.</strong> A short, normally completed recording from the same device and settings may be useful for some recovery methods.</li></ol>
<h2>What can and cannot be reconstructed?</h2><p>If the video and audio data was written successfully but the file's index was not finalised, a structural repair may be possible. If parts of the encoded media were never recorded, overwritten or physically damaged, software cannot reliably recreate the missing original content.</p><p>A generated file should also be checked beyond whether it simply opens. Duration, track presence, audio/video synchronisation and full playback are all relevant to judging the result.</p>
<div class="article-callout"><p><strong>Do not format the card just because the camera prompts you to.</strong> Formatting or continued use can make later recovery harder, especially when the underlying issue is storage-related.</p></div>
<h2>Will a reference recording help?</h2><p>Sometimes. Certain structural recovery methods need a healthy clip from the same camera and compatible recording settings. A reference is not a replacement for the damaged clip; it cannot supply the missing scenes. Read <a href="/reference-video/">how to choose a reference video</a>.</p>
<h2>Revora status</h2><p>The Revora repair workspace is not live in this preview. We will publish its supported cases and processing details after the application has completed validation. This page is guidance only and does not provide a recovery service.</p>""",
    },
    "/reference-video/": {
        "title": "What Is a Video Repair Reference File? | Revora",
        "description": "Learn what a healthy reference video is, why some MP4/MOV recovery methods need one, and how to choose a compatible sample.",
        "label": "A healthy sample from the same camera",
        "h1": "What is a reference video?",
        "lead": "A reference video is a healthy recording that can help some recovery methods identify how a camera encoded and packaged its media streams.",
        "content": """<h2>Why would a repair method need one?</h2><p>When an MP4 or MOV index is missing or badly damaged, a recovery method may need additional information about the video and audio streams to rebuild a playable container. A healthy reference clip can provide clues about the camera's stream configuration.</p><p>The reference is not used as replacement footage. It does not restore the scenes, frames or audio that are absent from the damaged recording.</p>
<h2>How to choose a better reference</h2><p>The closest match is generally the safest starting point. Prefer a clip from the <strong>same camera model</strong>; when practical, use the same physical camera and the same recording mode and settings. Where possible, match:</p><ul><li>Camera model and firmware, if known.</li><li>Resolution and frame rate.</li><li>Video codec and profile.</li><li>Colour mode, bit depth or HDR setting, where relevant.</li><li>Audio configuration and recording settings.</li></ul><p>A clip from another camera that happens to produce an MP4 file may still be incompatible. The file extension alone does not establish that two recordings have the same stream structure.</p>
<h2>How long should the reference be?</h2><p>A short, normally completed clip is often sufficient for identifying stream configuration. It should contain the same type of video and audio streams as the damaged recording. Avoid using a reference that is itself corrupted or only partially recorded.</p>
<div class="article-callout"><p><strong>Keep the files separate.</strong> Label the damaged recording and the healthy reference clearly. Never overwrite the original damaged file with a reference clip or a repaired output.</p></div>
<h2>Common reference-video mistakes</h2><ul><li>Using a clip from a different camera model or recording mode.</li><li>Matching resolution but not codec, frame rate or HDR settings.</li><li>Providing another damaged or incomplete recording.</li><li>Assuming the reference contains or can recreate missing footage.</li></ul>
<h2>Will every repair need a reference?</h2><p>No. The need for a reference depends on the damage pattern and the recovery method. Some container repairs may not need one; other index-reconstruction approaches may depend on a compatible sample. The application should explain this requirement before attempting a repair.</p><p>Revora's repair workspace is still in development. This preview does not accept uploads.</p>""",
    },
    "/how-it-works/": {
        "title": "How Revora Video Repair Is Intended to Work | Revora",
        "description": "A preview of Revora's intended video repair workflow: inspect a damaged recording, understand recovery requirements, attempt repair and verify the output.",
        "label": "The intended workflow",
        "h1": "How Revora is intended to work",
        "lead": "The planned experience is designed to make each stage understandable: inspect the file, explain the recovery path, attempt repair and report what validation can actually confirm.",
        "content": """<div class="preview-notice"><strong>Workflow preview:</strong> the repair application is not live yet. The steps below describe the intended product experience; final behaviour and supported cases will be documented after release validation.</div>
<h2>1. Inspect the recording</h2><p>The first step is to check whether the uploaded file is a supported video container and inspect the structure that remains. A diagnosis should distinguish a healthy file, a potentially repairable structure, a case that may need a reference clip and a case where no safe recovery method is available.</p>
<h2>2. Explain the recovery requirements</h2><p>Before a repair attempt, the tool should explain the likely issue, the proposed method and whether a compatible healthy reference recording is needed. The goal is to help people understand what will happen rather than presenting every damaged file as recoverable.</p>
<h2>3. Attempt a bounded repair</h2><p>When a supported recovery method is available, the application should work on a separate copy and preserve the original. It should provide clear failure handling for unsupported inputs, incompatible references, timeouts and interrupted jobs.</p>
<h2>4. Verify the result</h2><p>A successful command is not enough to prove that a recording is fully recovered. The output should be inspected for container and track information and checked for decodable media. Any remaining errors, missing tracks or uncertainty should be reflected in the result label.</p>
<h2>5. Explain limitations and next steps</h2><p>Some damage cannot be repaired by reconstructing container metadata. If essential encoded data is absent or corrupted, a tool should say so plainly. Results should distinguish full validation, partial validation and inconclusive verification.</p>
<div class="article-callout"><p><strong>Our standard:</strong> preserve the source, attempt only a supported operation, verify the output independently and describe uncertainty clearly.</p></div>
<h2>What is available today?</h2><p>This site is currently a noindex preview containing educational content. It does not provide a working upload or repair interface.</p>""",
    },
    "/compatibility/": {
        "title": "Video Repair Format and Device Compatibility | Revora",
        "description": "Understand Revora's initial MP4/MOV focus and why video repair compatibility depends on container, codec, recording settings and damage type.",
        "label": "Compatibility is more than a file extension",
        "h1": "Formats, devices and compatibility",
        "lead": "A video file's extension or camera brand is not enough to predict whether it can be repaired. The container, codecs, recording settings and exact damage pattern all matter.",
        "content": """<h2>Initial format focus</h2><p>The current project baseline targets MP4 and MOV container repair. This should not be interpreted as a promise that every MP4 or MOV file — or every device that creates them — can be recovered.</p>
<table class="status-table"><thead><tr><th>Area</th><th>Preview status</th></tr></thead><tbody><tr><td>MP4 / MOV containers</td><td>Initial target formats; individual repair cases require validation.</td></tr><tr><td>Other containers</td><td>Not confirmed for the first release.</td></tr><tr><td>Specific camera models</td><td>No model-level guarantee is published on this preview site.</td></tr><tr><td>Damage patterns</td><td>Must be tested separately; successful truncation repair does not prove missing-index recovery.</td></tr></tbody></table>
<h2>Why the camera model is not the whole story</h2><p>The same camera can create different media streams depending on resolution, frame rate, codec, bit depth, HDR mode, audio settings and firmware. Two files can both end in <code>.MP4</code> while having different internal structures.</p>
<h2>What compatibility evidence should include</h2><p>A useful compatibility claim should identify the actual device and recording mode, the original file type, the damage introduced or observed, whether a reference was used, the repair result and how the output was independently checked. Synthetic test files are useful for controlled testing but should not be described as proof of real-camera compatibility.</p>
<h2>Unsupported and unverified cases</h2><p>Zero-byte files, deleted-file recovery, physically damaged storage and missing encoded media are different problems from rebuilding a damaged MP4/MOV index. They should not be implied to be supported unless separately implemented and validated.</p>
<div class="article-callout"><p><strong>We will publish compatibility by tested scenario, not by marketing category.</strong> A brand name alone is not evidence that every model or recording mode works.</p></div>
<h2>Compatibility updates</h2><p>This is a preview page. The public compatibility matrix will be updated only when the corresponding test evidence is available in the release documentation.</p>""",
    },
    "/about/": {
        "title": "About Revora — A Free Video Recovery Utility | Revora",
        "description": "Learn about Revora's goal: make video recovery more understandable with clear diagnostics, careful repair attempts and honest validation.",
        "label": "Why Revora is being built",
        "h1": "Video recovery should be clear, not mysterious.",
        "lead": "Revora is being built around a simple idea: people with damaged footage deserve an honest explanation of what may be wrong, what can be attempted and what the result actually proves.",
        "content": """<h2>A focused utility</h2><p>When an important recording will not open, people often have little information beyond an error message. Revora is intended to provide a focused first step for supported MP4 and MOV recovery scenarios, without registration or payment barriers.</p>
<h2>Useful outcomes over impressive promises</h2><p>Not every damaged recording can be recovered. A missing container index may sometimes be rebuilt when the media data remains intact; missing or overwritten footage cannot be recreated simply by changing the container. The product should explain that difference clearly.</p>
<h2>Evidence before broad claims</h2><p>Device and damage-pattern support should be based on reproducible tests. We aim to describe the exact conditions tested, whether a healthy reference was required and how a repaired output was validated.</p>
<h2>Where the project stands</h2><p>Revora's website and repair workspace are being prepared. This version is a preview for content and design review, not an active recovery service.</p>""",
    },
    "/privacy/": {
        "title": "Privacy Preview — Revora",
        "description": "Privacy information for the Revora website preview. The repair workspace is not active and this preview does not accept video uploads.",
        "label": "Privacy information",
        "h1": "Privacy at Revora",
        "lead": "This page is a temporary preview notice, not the final privacy policy for the repair service.",
        "content": """<div class="preview-notice"><strong>Preview only:</strong> this website does not currently provide an upload or video repair feature. Do not submit or send video recordings to this preview site.</div>
<h2>What this preview does</h2><p>This version of the Revora website contains informational pages only. It does not provide a video upload form, process recordings or offer an active repair workflow.</p>
<h2>Before the repair service launches</h2><p>A complete privacy notice will be published after the final application architecture, data flows, hosting, temporary storage, deletion behaviour and any third-party requests have been reviewed. It will explain what information is processed, where processing takes place, how long data is retained and how users can clear or remove it.</p>
<h2>Contact and questions</h2><p>A verified contact channel and the final privacy terms will be added before the public repair service is launched. This preview intentionally does not publish an unverified privacy or “processed locally” claim.</p>""",
    },
    "/terms/": {
        "title": "Terms Preview — Revora",
        "description": "Temporary terms notice for the Revora website preview. The repair service is not live and no video uploads are accepted.",
        "label": "Service terms",
        "h1": "Terms of use",
        "lead": "The full terms for the Revora repair service will be published before the service becomes available.",
        "content": """<div class="preview-notice"><strong>Preview only:</strong> this site is informational and does not currently provide video repair, file uploads or recovery results.</div>
<h2>Using this preview</h2><p>You may browse the informational material on this website. Do not attempt to submit recordings or rely on this preview as a functioning repair service.</p>
<h2>Future repair service</h2><p>Before the repair application launches, Revora will publish complete terms covering eligibility, permitted use, user responsibilities, service limitations, file handling, intellectual property, liability and contact details.</p>
<h2>Accuracy of information</h2><p>The guide content is general information, not a guarantee that a particular video can be repaired. Recovery depends on the condition and structure of the source recording.</p>""",
    },
    "/licenses/": {
        "title": "Third-Party Licenses Preview — Revora",
        "description": "A preview notice for Revora's third-party license inventory. Final shipped application dependencies and notices will be documented before launch.",
        "label": "Third-party notices",
        "h1": "Open-source licenses and attributions",
        "lead": "The final license inventory will describe the software and third-party components included in the released Revora application.",
        "content": """<div class="preview-notice"><strong>Preview only:</strong> this is not the final third-party license inventory for the browser-based application.</div>
<h2>Why this page exists</h2><p>Revora uses and evaluates open-source software. The exact components, versions, binary distributions and license obligations must be reviewed against the application that is actually shipped.</p>
<h2>What will be published</h2><p>Before launch, this page will identify the relevant third-party components and provide the required license texts, copyright notices and attribution information. The inventory will distinguish development dependencies from software distributed to users.</p>
<h2>Current project materials</h2><p>The uploaded source snapshot includes a third-party notices document for its existing server-side implementation. That snapshot is not the final browser-based product, so its notices must not be treated as a complete inventory for the future release.</p>""",
    },
}


def icon_svg() -> str:
    return '''<svg class="brand-mark" viewBox="0 0 64 64" aria-hidden="true" focusable="false"><rect width="64" height="64" rx="16" fill="#B43F68"/><circle cx="32" cy="32" r="21" fill="#FFE7EF"/><g fill="#B43F68"><circle cx="32" cy="18" r="5.5"/><circle cx="18" cy="32" r="5.5"/><circle cx="46" cy="32" r="5.5"/><circle cx="32" cy="46" r="5.5"/><circle cx="32" cy="32" r="4.2"/></g></svg>'''


def header(path: str) -> str:
    nav_items = []
    for href, label in NAV:
        current = ' aria-current="page"' if path == href else ""
        nav_items.append(f'<a href="{href}"{current}>{escape(label)}</a>')
    return f'''<a class="skip-link" href="#main">Skip to content</a>
<div class="preview-bar"><strong>Website preview</strong> · The repair workspace is not live yet. No video uploads are accepted.</div>
<header class="site-header"><div class="wrap header-inner"><a class="brand" href="/" aria-label="Revora home">{icon_svg()}<span class="brand-name">Revora</span></a>
<button class="menu-toggle" type="button" data-menu-toggle aria-expanded="false" aria-controls="primary-navigation"><span aria-hidden="true">☰</span><span>Menu</span></button>
<nav class="site-nav" id="primary-navigation" data-site-nav>{''.join(nav_items)}</nav></div></header>'''


def footer() -> str:
    return f'''<footer class="site-footer"><div class="wrap"><div class="footer-grid"><div class="footer-brand"><a class="brand" href="/">{icon_svg()}<span class="brand-name">Revora</span></a><p>A free video repair utility in development. Clear explanations, careful recovery attempts and honest outcomes.</p></div><div class="footer-col"><h2>Explore</h2><a href="/moov-atom-not-found/">Moov atom not found</a><a href="/recover-interrupted-recording/">Interrupted recordings</a><a href="/reference-video/">Reference video guide</a><a href="/compatibility/">Compatibility</a></div><div class="footer-col"><h2>Revora</h2><a href="/how-it-works/">How it works</a><a href="/about/">About</a><a href="/privacy/">Privacy preview</a><a href="/terms/">Terms preview</a><a href="/licenses/">Third-party licenses</a></div></div><div class="footer-bottom"><span>© 2026 Revora. Website preview.</span><span>Recovery depends on the condition of the original recording.</span></div></div></footer>'''


def page_html(path: str, page: dict) -> str:
    canonical = BASE_URL + (path if path == "/" else path)
    title = escape(page["title"])
    desc = escape(page["description"])
    if page.get("type") == "home":
        main = f'''<main id="main"><section class="home-hero"><div class="wrap hero-grid"><div><span class="eyebrow">{escape(page['label'])}</span><h1>{escape(page['h1'])}</h1><p class="hero-copy">{escape(page['lead'])}</p><div class="hero-note"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7.5v5.2m0 3.5h.01" stroke-linecap="round"/></svg><span><strong>Preview, not a live repair tool.</strong> The upload and recovery workspace is still being prepared. This site currently provides guidance only.</span></div></div><div class="hero-art"><svg class="reel-large" viewBox="0 0 64 64" aria-hidden="true"><circle cx="32" cy="32" r="28" fill="#B43F68"/><g fill="#FBE8EF"><circle cx="32" cy="15" r="7"/><circle cx="15" cy="32" r="7"/><circle cx="49" cy="32" r="7"/><circle cx="32" cy="49" r="7"/><circle cx="32" cy="32" r="5"/></g></svg><span class="art-caption">Understand · Recover · Verify</span></div></div></section>{page['content']}</main>'''
    else:
        main = f'''<main id="main"><section class="page-hero"><div class="wrap"><div class="breadcrumbs"><a href="/">Home</a> <span aria-hidden="true">/</span> {escape(page['label'])}</div><span class="eyebrow">{escape(page['label'])}</span><h1>{escape(page['h1'])}</h1><p class="lead">{escape(page['lead'])}</p></div></section><div class="wrap article-layout"><article class="article-body">{page['content']}</article><aside class="article-aside" aria-label="Related guides"><h2>Related guides</h2><a href="/moov-atom-not-found/">Moov atom not found</a><a href="/recover-interrupted-recording/">Interrupted recordings</a><a href="/reference-video/">Choosing a reference video</a><a href="/compatibility/">Formats and compatibility</a><a href="/how-it-works/">The intended workflow</a></aside></div></main>'''
    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex, nofollow, noarchive">
  <meta name="googlebot" content="noindex, nofollow, noarchive">
  <title>{title}</title>
  <meta name="description" content="{desc}">
  <link rel="canonical" href="{escape(canonical)}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Revora">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{desc}">
  <meta property="og:url" content="{escape(canonical)}">
  <meta property="og:image" content="{BASE_URL}/assets/og-image.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:image" content="{BASE_URL}/assets/og-image.png">
  <meta name="theme-color" content="#fcfaf9">
  <link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
  <link rel="stylesheet" href="/assets/site.css">
  <script src="/assets/site.js" defer></script>
</head>
<body>{header(path)}{main}{footer()}</body>
</html>
'''


def main() -> None:
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / "assets", DIST / "assets")
    for path, page in PAGES.items():
        destination = DIST / ("index.html" if path == "/" else path.strip("/") / Path("index.html"))
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(page_html(path, page), encoding="utf-8")
    (DIST / "404.html").write_text(f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Page not found | Revora</title><link rel="icon" href="/assets/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/assets/apple-touch-icon.png"><link rel="stylesheet" href="/assets/site.css"></head><body>{header('')}<main id="main"><section class="page-hero"><div class="wrap"><span class="eyebrow">404 · Page not found</span><h1>We couldn't find that page.</h1><p class="lead">The address may have changed or the page may not exist. Head back to the Revora homepage to continue browsing.</p><p class="return-link"><a href="/">Return to Revora</a></p></div></section></main>{footer()}</body></html>''', encoding="utf-8")
    # A staging preview must not submit draft/noindex URLs to search engines.
    (DIST / "robots.txt").write_text("User-agent: *\nAllow: /\n\n# Preview environment: pages carry a noindex directive.\n# Add a sitemap directive only when launch approval removes the noindex tags.\n", encoding="utf-8")
    (DIST / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n  <!-- Intentionally empty while this preview is noindex. Populate with approved canonical URLs before launch. -->\n</urlset>\n', encoding="utf-8")
    print(f"Generated {len(PAGES)} static pages in {DIST}")


if __name__ == "__main__":
    main()
