#!/usr/bin/env python3
"""Generate Revora's static public website using only Python's standard library."""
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
        "title": "Video Repair & Recovery Guides for Damaged MP4 and MOV | Revora",
        "description": "Clear guidance for corrupted, truncated and interrupted MP4 and MOV videos. Understand common errors, preserve your original recording and learn what recovery may involve.",
        "label": "Video repair and recovery guidance",
        "h1": "Clear answers for damaged video files.",
        "lead": "Revora is online with practical guidance for people dealing with corrupted, truncated or interrupted MP4 and MOV recordings. Explore the guides today while our free repair workspace is prepared for release.",
        "type": "home",
        "content": """<section class="section"><div class="wrap"><div class="section-heading"><span class="eyebrow">A practical approach</span><h2>Understand the problem before attempting recovery.</h2><p>Video damage can have different causes. A missing container index is not the same as missing video data, and a repair attempt should never be presented as a guarantee.</p></div><div class="card-grid"><article class="info-card"><span class="card-index">01</span><h3>Understand the damage</h3><p>Learn what common MP4 and MOV errors mean and what they do — and do not — tell you about the recording.</p></article><article class="info-card"><span class="card-index">02</span><h3>Know what may be needed</h3><p>Some structural recovery methods may require a healthy reference clip recorded with compatible camera settings.</p></article><article class="info-card"><span class="card-index">03</span><h3>Judge the result carefully</h3><p>A file that opens is not necessarily fully recovered. Verification matters, and limitations should be explained.</p></article></div></div></section>
<section class="section section--flush-top"><div class="wrap"><div class="section-heading"><span class="eyebrow">Practical recovery guides</span><h2>Start with the problem in front of you.</h2><p>Understand common video errors, what they reveal about a recording and which precautions can help protect the original file.</p></div><div class="guide-list"><a class="guide-link" href="/moov-atom-not-found/"><div><strong>“Moov atom not found”</strong><span>What the message means and why it appears.</span></div><span class="guide-arrow" aria-hidden="true">↗</span></a><a class="guide-link" href="/recover-interrupted-recording/"><div><strong>Recover an interrupted recording</strong><span>What can happen when recording stops unexpectedly.</span></div><span class="guide-arrow" aria-hidden="true">↗</span></a><a class="guide-link" href="/reference-video/"><div><strong>What is a reference video?</strong><span>When a healthy clip from the same camera may help.</span></div><span class="guide-arrow" aria-hidden="true">↗</span></a><a class="guide-link" href="/compatibility/"><div><strong>Formats and compatibility</strong><span>Why device names alone cannot guarantee recovery.</span></div><span class="guide-arrow" aria-hidden="true">↗</span></a></div></div></section>
<section class="section section--flush-top"><div class="wrap"><div class="honesty-band"><h2>Recovery advice without false promises.</h2><p>Different faults need different approaches. A missing container index may be recoverable when the encoded media remains intact; missing or overwritten footage cannot simply be recreated. We explain the distinction before making claims about what a tool can do.</p></div></div></section>""",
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
<h2>What should you do next?</h2><ol><li>Make a separate copy of the damaged file and preserve the original.</li><li>Note the camera or device, recording mode and circumstances surrounding the interruption.</li><li>Check whether the file is truly empty or whether it contains data despite the playback error.</li><li>Use a repair method that explains its requirements and validates the resulting file.</li></ol><p>Revora's free repair workspace is being prepared for release. This guide is available now; file uploads and automated repair are not enabled yet.</p>""",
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
<h2>Revora status</h2><p>Revora's free repair workspace is being prepared for release. This guide explains the recovery considerations; it does not currently process or repair files.</p>""",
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
<h2>Will every repair need a reference?</h2><p>No. The need for a reference depends on the damage pattern and the recovery method. Some container repairs may not need one; other index-reconstruction approaches may depend on a compatible sample. The application should explain this requirement before attempting a repair.</p><p>Revora's free repair workspace is being prepared for release. This guide is available now; uploads are not enabled yet.</p>""",
    },
    "/how-it-works/": {
        "title": "How Video Repair Works: Diagnose, Repair and Verify | Revora",
        "description": "Learn the stages of video repair, from inspecting MP4 and MOV structure to identifying damage, choosing a recovery method and checking the output.",
        "label": "Video repair explained",
        "h1": "How does video repair work?",
        "lead": "Video repair starts by identifying what is damaged. The right recovery path depends on whether the problem is a missing container index, an interrupted write, a truncated stream or missing media data.",
        "content": """<h2>1. Inspect the file structure</h2><p>MP4 and MOV recordings contain track information, timing data and encoded audio or video samples. An inspection checks which parts of that structure are present and whether the file can be parsed. A playback error alone does not explain exactly what is damaged.</p>
<h2>2. Identify the type of damage</h2><p>A missing or incomplete container index is different from a truncated media stream. Some recordings are left unfinished when power or storage is interrupted; others may contain damaged or missing encoded data. The distinction matters because a structural repair cannot recreate video frames that were never written or have been overwritten.</p>
<h2>3. Choose a recovery method</h2><p>The method should match the diagnosed problem. Some container-level repairs can be attempted without a reference file. Other reconstruction approaches may need a healthy recording from the same camera and compatible settings to identify stream parameters.</p>
<h2>4. Verify the output</h2><p>A successful repair command is not proof that a video is fully recovered. The resulting file should be checked for container structure, expected tracks, duration and decodable audio and video. Where possible, the output should also be played through to check for missing sections or synchronisation problems.</p>
<h2>5. Preserve the original</h2><p>Recovery should be attempted on a copy, not by overwriting the only damaged recording. Keep the original unchanged and retain any healthy reference clip separately.</p>
<div class="article-callout"><p><strong>Important:</strong> no repair method can guarantee recovery. The result depends on which data remains in the damaged recording and whether a suitable recovery method exists.</p></div>
<h2>Revora's repair workspace</h2><p>Revora's free repair workspace is being prepared for release. The guidance on this page is available now; automated file inspection and repair are not enabled yet.</p>""",
    },
    "/compatibility/": {
        "title": "Video Repair Format and Device Compatibility | Revora",
        "description": "Understand Revora's initial MP4/MOV focus and why video repair compatibility depends on container, codec, recording settings and damage type.",
        "label": "Compatibility is more than a file extension",
        "h1": "Formats, devices and compatibility",
        "lead": "A video file's extension or camera brand is not enough to predict whether it can be repaired. The container, codecs, recording settings and exact damage pattern all matter.",
        "content": """<h2>Initial format focus</h2><p>The current project baseline targets MP4 and MOV container repair. This should not be interpreted as a promise that every MP4 or MOV file — or every device that creates them — can be recovered.</p>
<table class="status-table"><thead><tr><th>Area</th><th>What is currently established</th></tr></thead><tbody><tr><td>MP4 / MOV containers</td><td>Initial target formats; individual repair cases require validation.</td></tr><tr><td>Other containers</td><td>Not confirmed for the first release.</td></tr><tr><td>Specific camera models</td><td>We do not publish model-level guarantees without scenario-specific evidence.</td></tr><tr><td>Damage patterns</td><td>Must be tested separately; successful truncation repair does not prove missing-index recovery.</td></tr></tbody></table>
<h2>Why the camera model is not the whole story</h2><p>The same camera can create different media streams depending on resolution, frame rate, codec, bit depth, HDR mode, audio settings and firmware. Two files can both end in <code>.MP4</code> while having different internal structures.</p>
<h2>What compatibility evidence should include</h2><p>A useful compatibility claim should identify the actual device and recording mode, the original file type, the damage introduced or observed, whether a reference was used, the repair result and how the output was independently checked. Synthetic test files are useful for controlled testing but should not be described as proof of real-camera compatibility.</p>
<h2>Unsupported and unverified cases</h2><p>Zero-byte files, deleted-file recovery, physically damaged storage and missing encoded media are different problems from rebuilding a damaged MP4/MOV index. They should not be implied to be supported unless separately implemented and validated.</p>
<div class="article-callout"><p><strong>We will publish compatibility by tested scenario, not by marketing category.</strong> A brand name alone is not evidence that every model or recording mode works.</p></div>
<h2>Compatibility updates</h2><p>A model-by-model compatibility matrix will be published only when the corresponding device, recording mode and damage scenario have been tested and documented.</p>""",
    },
    "/about/": {
        "title": "About Revora: Free Video Repair and Recovery | Revora",
        "description": "Revora is a free video repair project focused on clear guidance, careful recovery methods and honest explanations of what damaged footage may be possible to restore.",
        "label": "About Revora",
        "h1": "Video recovery should be clear, not mysterious.",
        "lead": "Revora is a free video-repair project focused on helping people understand damaged footage, protect their original recordings and make informed recovery decisions.",
        "content": """<h2>A focused utility</h2><p>When an important recording will not open, people often have little information beyond an error message. Revora is intended to provide a focused first step for supported MP4 and MOV recovery scenarios, without registration or payment barriers.</p>
<h2>Useful outcomes over impressive promises</h2><p>Not every damaged recording can be recovered. A missing container index may sometimes be rebuilt when the media data remains intact; missing or overwritten footage cannot be recreated simply by changing the container. The product should explain that difference clearly.</p>
<h2>Evidence before broad claims</h2><p>Device and damage-pattern support should be based on reproducible tests. We aim to describe the exact conditions tested, whether a healthy reference was required and how a repaired output was validated.</p>
<h2>Where the project stands</h2><p>Revora's website and recovery guides are online. The free browser-based repair workspace is being prepared for release and will be opened after the supported workflows have been validated.</p>""",
    },
    "/privacy/": {
        "index": False,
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
        "index": False,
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
        "index": False,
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
<div class="preview-bar"><strong>Revora is online</strong> · Explore practical video-recovery guidance. The free repair workspace is being prepared for release.</div>
<header class="site-header"><div class="wrap header-inner"><a class="brand" href="/" aria-label="Revora home">{icon_svg()}<span class="brand-name">Revora</span></a>
<button class="menu-toggle" type="button" data-menu-toggle aria-expanded="false" aria-controls="primary-navigation"><span aria-hidden="true">☰</span><span>Menu</span></button>
<nav class="site-nav" id="primary-navigation" data-site-nav>{''.join(nav_items)}</nav></div></header>'''


def footer() -> str:
    return f'''<footer class="site-footer"><div class="wrap"><div class="footer-grid"><div class="footer-brand"><a class="brand" href="/">{icon_svg()}<span class="brand-name">Revora</span></a><p>Free video-recovery guidance for damaged MP4 and MOV recordings. Clear explanations, careful methods and honest outcomes.</p></div><div class="footer-col"><h2>Explore</h2><a href="/moov-atom-not-found/">Moov atom not found</a><a href="/recover-interrupted-recording/">Interrupted recordings</a><a href="/reference-video/">Reference video guide</a><a href="/compatibility/">Compatibility</a></div><div class="footer-col"><h2>Revora</h2><a href="/how-it-works/">How it works</a><a href="/about/">About</a><a href="/privacy/">Privacy information</a><a href="/terms/">Terms information</a><a href="/licenses/">Third-party licenses</a></div></div><div class="footer-bottom"><span>© 2026 Revora. Video repair and recovery guidance.</span><span>Recovery depends on the condition of the original recording.</span></div></div></footer>'''


def page_html(path: str, page: dict) -> str:
    canonical = BASE_URL + (path if path == "/" else path)
    title = escape(page["title"])
    desc = escape(page["description"])
    robots_directive = "index, follow" if page.get("index", True) else "noindex, nofollow, noarchive"
    if page.get("type") == "home":
        main = f'''<main id="main"><section class="home-hero"><div class="wrap hero-grid"><div><span class="eyebrow">{escape(page['label'])}</span><h1>{escape(page['h1'])}</h1><p class="hero-copy">{escape(page['lead'])}</p><div class="hero-note"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7.5v5.2m0 3.5h.01" stroke-linecap="round"/></svg><span><strong>Guides are available now.</strong> The free repair workspace is being prepared for release; video uploads are not enabled yet.</span></div></div><div class="hero-art"><svg class="reel-large" viewBox="0 0 64 64" aria-hidden="true"><circle cx="32" cy="32" r="28" fill="#B43F68"/><g fill="#FBE8EF"><circle cx="32" cy="15" r="7"/><circle cx="15" cy="32" r="7"/><circle cx="49" cy="32" r="7"/><circle cx="32" cy="49" r="7"/><circle cx="32" cy="32" r="5"/></g></svg><span class="art-caption">Understand · Recover · Verify</span></div></div></section>{page['content']}</main>'''
    else:
        main = f'''<main id="main"><section class="page-hero"><div class="wrap"><div class="breadcrumbs"><a href="/">Home</a> <span aria-hidden="true">/</span> {escape(page['label'])}</div><span class="eyebrow">{escape(page['label'])}</span><h1>{escape(page['h1'])}</h1><p class="lead">{escape(page['lead'])}</p></div></section><div class="wrap article-layout"><article class="article-body">{page['content']}</article><aside class="article-aside" aria-label="Related guides"><h2>Related guides</h2><a href="/moov-atom-not-found/">Moov atom not found</a><a href="/recover-interrupted-recording/">Interrupted recordings</a><a href="/reference-video/">Choosing a reference video</a><a href="/compatibility/">Formats and compatibility</a><a href="/how-it-works/">How video repair works</a></aside></div></main>'''
    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="{robots_directive}">
  <meta name="googlebot" content="{robots_directive}">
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
    # Publish only substantive, useful pages. Incomplete legal placeholders remain noindex.
    (DIST / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\nSitemap: " + BASE_URL + "/sitemap.xml\n",
        encoding="utf-8",
    )
    sitemap_urls = []
    for path, page in PAGES.items():
        if page.get("index", True):
            loc = BASE_URL + path
            sitemap_urls.append(f"  <url><loc>{escape(loc)}</loc></url>")
    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(sitemap_urls)
        + "\n</urlset>\n"
    )
    (DIST / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    print(f"Generated {len(PAGES)} static pages in {DIST}")


if __name__ == "__main__":
    main()
