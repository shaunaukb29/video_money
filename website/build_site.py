#!/usr/bin/env python3
"""Generate Revora's static, crawlable website using only Python's standard library."""
from pathlib import Path
from html import escape
import shutil
import datetime
import json

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
BASE_URL = "https://revora-tech.vercel.app"
SITE_NAME = "Revora"

NAV = [
    ("/#repair-workspace", "Check a video"),
    ("/#guides", "Guides"),
    ("/how-it-works/", "How it works"),
    ("/compatibility/", "Compatibility"),
]

SITE_REVIEWED_DATE = "2026-12-22"

PAGES = {
    "/": {
        "title": "Free Online MP4 & MOV Video Repair | Revora",
        "description": "Inspect an MP4 or MOV container in your browser, explore practical video-recovery guides and review documented Canon, GoPro and iPhone recovery tests.",
        "label": "Free online video repair · MP4 and MOV",
        "h1": "Free online video repair for damaged MP4 and MOV.",
        "lead": "Revora brings file-structure checks, practical recovery guidance and documented test evidence together in one browser-first video-recovery project. Start with a local container pre-check, then explore the exact recovery conditions we have tested.",
        "type": "home",
        "content": """<section class="section"><div class="wrap"><div class="section-heading"><span class="eyebrow">A practical approach</span><h2>Understand the problem before attempting recovery.</h2><p>Video damage can have different causes. A missing container index is not the same as missing video data, and a repair attempt should never be presented as a guarantee.</p></div><div class="card-grid"><article class="info-card"><span class="card-index">01</span><h3>Understand the damage</h3><p>Learn what common MP4 and MOV errors mean and what they do — and do not — tell you about the recording.</p></article><article class="info-card"><span class="card-index">02</span><h3>Know what may be needed</h3><p>Some structural recovery methods may require a healthy reference clip recorded with compatible camera settings.</p></article><article class="info-card"><span class="card-index">03</span><h3>Judge the result carefully</h3><p>A file that opens is not necessarily fully recovered. Verification matters, and limitations should be explained.</p></article></div></div></section>
<section class="section section--flush-top"><div class="wrap"><div class="section-heading"><span class="eyebrow">Video repair guides</span><h2>Start with the issue you're seeing.</h2><p>These practical guides explain common structural problems without promising that every recording can be restored.</p></div><div class="guide-list"><a class="guide-link" href="/moov-atom-not-found/"><div><strong>“Moov atom not found”</strong><span>What the message means and why it appears.</span></div><span class="guide-arrow" aria-hidden="true">↗</span></a><a class="guide-link" href="/recover-interrupted-recording/"><div><strong>Recover an interrupted recording</strong><span>What can happen when recording stops unexpectedly.</span></div><span class="guide-arrow" aria-hidden="true">↗</span></a><a class="guide-link" href="/reference-video/"><div><strong>What is a reference video?</strong><span>When a healthy clip from the same camera may help.</span></div><span class="guide-arrow" aria-hidden="true">↗</span></a><a class="guide-link" href="/compatibility/"><div><strong>Formats and compatibility</strong><span>Why device names alone cannot guarantee recovery.</span></div><span class="guide-arrow" aria-hidden="true">↗</span></a></div></div></section>
<section class="section section--flush-top"><div class="wrap"><div class="honesty-band"><h2>Built around honest outcomes.</h2><p>Revora's aim is to explain what was attempted, what was validated and what remains uncertain. The public repair workflow and its supported cases will be documented only after the final application has been tested.</p></div></div></section>""",
    },
    "/moov-atom-not-found/": {
        "title": "Moov Atom Not Found: MP4/MOV Diagnosis & Recovery Guide | Revora",
        "description": "Understand the “moov atom not found” error in MP4 and MOV videos, why it can happen, and when a reference recording may be needed.",
        "label": "MP4 and MOV container errors",
        "h1": "What does “moov atom not found” mean?",
        "lead": "The message usually points to a problem with the container index in an MP4 or MOV file. It does not, by itself, prove that every frame of video has been lost.",
        "content": """<h2>What is the moov atom?</h2><p>MP4 and MOV files are structured containers made up of data units often called atoms or boxes. The <strong>moov</strong> atom stores information a media player uses to understand the tracks in the file, including timing and sample locations. The actual encoded video and audio samples are commonly stored elsewhere in the container.</p><p>When the moov atom is missing, incomplete or damaged, a player may be unable to locate and interpret the media samples, even when some of that underlying data remains in the file.</p>
<h2>Why might it be missing?</h2><p>Some recordings are not fully finalised until recording stops. If power is lost, a battery is removed, a device crashes or storage is interrupted, the final container index may not be written correctly. File copying or storage damage can also leave the container structure incomplete.</p>
<h2>Does that mean the video is recoverable?</h2><p>Not necessarily. Recovery depends on whether the encoded media data is still present and whether enough information is available to rebuild a usable container. A damaged index and missing media payload are different problems. A repair attempt cannot recreate footage that was never written or has been overwritten.</p><div class="article-callout"><p><strong>Important:</strong> keep the original file unchanged. Work from a copy and avoid recording new footage onto the same storage card until you understand what happened.</p></div>
<h2>When might a reference video be needed?</h2><p>Some recovery approaches need a healthy recording made by the same camera using compatible settings. The reference can help identify stream parameters; it does not contain the missing picture or sound from the damaged recording. See the <a href="/reference-video/">reference video guide</a> for practical matching advice.</p>
<h2>What should you do next?</h2><ol><li>Make a separate copy of the damaged file and preserve the original.</li><li>Note the camera or device, recording mode and circumstances surrounding the interruption.</li><li>Check whether the file is truly empty or whether it contains data despite the playback error.</li><li>Use a repair method that explains its requirements and validates the resulting file.</li></ol><p>The homepage includes a local top-level structure pre-check; it does not perform recovery. The separate browser recovery engine is the final software integration step. Its development tests and limitations are documented in the <a href="/recovery-evidence/">recovery evidence library</a>.</p>""",
    },
    "/recover-interrupted-recording/": {
        "title": "Recover an Interrupted MP4/MOV Video Recording | Revora",
        "description": "Learn why a video recording may become unreadable after a battery, power or storage interruption, and what to preserve before attempting recovery.",
        "label": "Recording stopped unexpectedly",
        "h1": "When a video recording is interrupted",
        "lead": "A camera that loses power or stops writing unexpectedly may leave an MP4 or MOV file unfinished. The right next step depends on what was successfully written before the interruption.",
        "content": """<h2>Why an interrupted recording may not open</h2><p>Many camera formats write media data as recording happens but finalise important container information when the recording ends. If the device loses power, the battery is removed, the card is pulled out or the camera crashes, that finalisation step may not complete.</p><p>The resulting file may have an incomplete index, missing metadata or a truncated media stream. Different causes require different recovery approaches.</p>
<h2>What to do first</h2><ol><li><strong>Stop using the recording media.</strong> Avoid making new recordings or copying large files onto the same card.</li><li><strong>Preserve the original.</strong> Copy the damaged file to another storage device and keep an untouched original where possible.</li><li><strong>Record the circumstances.</strong> Note the camera model, recording mode, battery or power event and whether the camera displayed an error.</li><li><strong>Keep healthy samples.</strong> A short, normally completed recording from the same device and settings may be useful for some recovery methods.</li></ol>
<h2 id="truncation">What can and cannot be reconstructed?</h2><p>If the video and audio data was written successfully but the file's index was not finalised, a structural repair may be possible. If parts of the encoded media were never recorded, overwritten or physically damaged, software cannot reliably recreate the missing original content.</p><p>A generated file should also be checked beyond whether it simply opens. Duration, track presence, audio/video synchronisation and full playback are all relevant to judging the result.</p>
<div class="article-callout"><p><strong>Do not format the card just because the camera prompts you to.</strong> Formatting or continued use can make later recovery harder, especially when the underlying issue is storage-related.</p></div>
<h2>Will a reference recording help?</h2><p>Sometimes. Certain structural recovery methods need a healthy clip from the same camera and compatible recording settings. A reference is not a replacement for the damaged clip; it cannot supply the missing scenes. Read <a href="/reference-video/">how to choose a reference video</a>.</p>
<h2>Revora status</h2><p>The homepage currently offers a local MP4/MOV structure pre-check. It reads top-level box headers but does not repair or decode the file. The full recovery engine is the final software integration step. Development tests are documented in the <a href="/recovery-evidence/">public recovery evidence library</a>; they do not establish support for every naturally damaged recording.</p>""",
    },
    "/reference-video/": {
        "title": "Video Repair Reference File: How to Choose a Compatible Clip | Revora",
        "description": "Learn what a healthy reference video is, why some MP4/MOV recovery methods need one, and how to choose a compatible sample.",
        "label": "A healthy sample from the same camera",
        "h1": "What is a reference video?",
        "lead": "A reference video is a healthy recording that can help some recovery methods identify how a camera encoded and packaged its media streams.",
        "content": """<h2>Why would a repair method need one?</h2><p>When an MP4 or MOV index is missing or badly damaged, a recovery method may need additional information about the video and audio streams to rebuild a playable container. A healthy reference clip can provide clues about the camera's stream configuration.</p><p>The reference is not used as replacement footage. It does not restore the scenes, frames or audio that are absent from the damaged recording.</p>
<section class="video-tutorial" aria-labelledby="watch-reference-video" style="margin:2rem 0;max-width:100%">
  <h2 id="watch-reference-video">Watch: How to choose a reference video</h2>
  <p>A 70-second overview explaining what a reference recording is, which camera settings matter, common mistakes to avoid, and what a reference can and cannot recover.</p>
  <figure style="margin:1rem 0 0;max-width:100%">
    <video controls playsinline preload="metadata" poster="/assets/videos/revora-reference-video-thumbnail.jpg" aria-label="How to Choose a Reference Video for MP4 and MOV Repair" style="width:100%;max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;border-radius:12px;display:block;background:#0d1b2a">
      <source src="/assets/videos/revora-reference-video.mp4" type="video/mp4" />
      <track kind="captions" src="/assets/videos/revora-reference-video-captions.vtt" srclang="en" label="English" default />
      Your browser does not support HTML5 video playback. Use the transcript below instead.
    </video>
    <figcaption style="margin-top:0.5rem;font-size:0.9rem;opacity:0.85">How to Choose a Reference Video for MP4 &amp; MOV Repair (1:10, English captions included).</figcaption>
  </figure>
  <details style="margin-top:1rem;padding:0.9rem 1rem;border:1px solid rgba(13,27,42,0.16);border-radius:10px;max-width:100%">
    <summary style="cursor:pointer;font-weight:600">Read full video transcript</summary>
    <div style="margin-top:0.75rem;line-height:1.6">
      <p><strong>Scene 1 — Introduction:</strong> Sometimes, repairing a damaged video requires more than the damaged file itself. A compatible healthy recording can help identify the structure of the original video.</p>
      <p><strong>Scene 2 — Find a healthy recording:</strong> A reference video is a separate, healthy recording that can help identify how a camera encoded and structured its footage. Ideally, use another recording made with the same camera and recording mode.</p>
      <p><strong>Scene 3 — Match the important settings:</strong> Matching the camera model alone isn't always enough. Resolution, frame rate, codec profile, bit depth, HDR settings and audio configuration can all matter. The closer the recording conditions match, the more useful the reference may be.</p>
      <p><strong>Scene 4 — Avoid common mistakes:</strong> Choose an untouched recording straight from the camera whenever possible. Avoid edited or converted reference clips. And don't record new footage onto a card containing important damaged recordings.</p>
      <p><strong>Scene 5 — Set realistic expectations:</strong> A reference recording can help reconstruct missing structural information. It cannot recreate missing video frames or guarantee that every damaged recording can be recovered. The result still needs to be verified.</p>
      <p><strong>Scene 6 — Closing:</strong> Understand your recording before attempting recovery. Explore Revora's video-recovery guides and documented testing.</p>
    </div>
  </details>
</section>
<h2>How to choose a better reference</h2><p>The closest match is generally the safest starting point. Prefer a clip from the <strong>same camera model</strong>; when practical, use the same physical camera and the same recording mode and settings. Where possible, match:</p><ul><li>Camera model and firmware, if known.</li><li>Resolution and frame rate.</li><li>Video codec and profile.</li><li>Colour mode, bit depth or HDR setting, where relevant.</li><li>Audio configuration and recording settings.</li></ul><p>A clip from another camera that happens to produce an MP4 file may still be incompatible. The file extension alone does not establish that two recordings have the same stream structure.</p>
<h2>How long should the reference be?</h2><p>A short, normally completed clip is often sufficient for identifying stream configuration. It should contain the same type of video and audio streams as the damaged recording. Avoid using a reference that is itself corrupted or only partially recorded.</p>
<div class="article-callout"><p><strong>Keep the files separate.</strong> Label the damaged recording and the healthy reference clearly. Never overwrite the original damaged file with a reference clip or a repaired output.</p></div>
<h2>Common reference-video mistakes</h2><ul><li>Using a clip from a different camera model or recording mode.</li><li>Matching resolution but not codec, frame rate or HDR settings.</li><li>Providing another damaged or incomplete recording.</li><li>Assuming the reference contains or can recreate missing footage.</li></ul>
<h2>Will every repair need a reference?</h2><p>No. The need for a reference depends on the damage pattern and the recovery method. Some container repairs may not need one; other index-reconstruction approaches may depend on a compatible sample. The application should explain this requirement before attempting a repair.</p><p>The homepage pre-check does not use a reference recording; it only inspects top-level box headers. The full recovery workflow may require a reference depending on the damage and method. The evidence library distinguishes independent references, self-references and no-reference tests.</p>""",
    },
    "/how-it-works/": {
        "title": "How Revora Video Repair Is Intended to Work | Revora",
        "description": "An overview of Revora's evidence-led video recovery workflow: inspect a damaged recording, understand recovery requirements, attempt repair and verify the output.",
        "label": "Recovery workflow",
        "h1": "How Revora is intended to work",
        "lead": "The planned experience is designed to make each stage understandable: inspect the file, explain the recovery path, attempt repair and report what validation can actually confirm.",
        "content": """<div class="article-callout"><p><strong>Current workspace:</strong> the homepage provides a local MP4/MOV structure pre-check. The full recovery engine will connect to the same workspace as the final software integration step; the method and validation standards below explain how the recovery workflow is designed.</p></div>
<h2>1. Inspect the recording</h2><p>The first step is to check whether the uploaded file is a supported video container and inspect the structure that remains. A diagnosis should distinguish a healthy file, a potentially repairable structure, a case that may need a reference clip and a case where no safe recovery method is available.</p>
<h2>2. Explain the recovery requirements</h2><p>Before a repair attempt, the tool should explain the likely issue, the proposed method and whether a compatible healthy reference recording is needed. The goal is to help people understand what will happen rather than presenting every damaged file as recoverable.</p>
<h2>3. Attempt a bounded repair</h2><p>When a supported recovery method is available, the application should work on a separate copy and preserve the original. It should provide clear failure handling for unsupported inputs, incompatible references, timeouts and interrupted jobs.</p>
<h2>4. Verify the result</h2><p>A successful command is not enough to prove that a recording is fully recovered. The output should be inspected for container and track information and checked for decodable media. Any remaining errors, missing tracks or uncertainty should be reflected in the result label.</p>
<h2>5. Explain limitations and next steps</h2><p>Some damage cannot be repaired by reconstructing container metadata. If essential encoded data is absent or corrupted, a tool should say so plainly. Results should distinguish full validation, partial validation and inconclusive verification.</p>
<div class="article-callout"><p><strong>Our standard:</strong> preserve the source, attempt only a supported operation, verify the output independently and describe uncertainty clearly.</p></div>
<h2>What can be used today?</h2><p>The homepage pre-check reads top-level MP4/MOV box headers locally in the browser. It does not repair, decode or certify the file. The full recovery engine is the final software integration step. The public evidence library documents development-engine tests separately from this pre-check.</p>""",
    },
    "/compatibility/": {
        "title": "Video Repair Format and Device Compatibility | Revora",
        "description": "Understand Revora's initial MP4/MOV focus and why video repair compatibility depends on container, codec, recording settings and damage type.",
        "label": "Compatibility is more than a file extension",
        "h1": "Formats, devices and compatibility",
        "lead": "A video file's extension or camera brand is not enough to predict whether it can be repaired. The container, codecs, recording settings and exact damage pattern all matter.",
        "content": """<h2>Initial format focus</h2><p>The current project baseline targets MP4 and MOV container repair. This should not be interpreted as a promise that every MP4 or MOV file — or every device that creates them — can be recovered.</p>
<table class="status-table"><thead><tr><th>Area</th><th>Current evidence status</th></tr></thead><tbody><tr><td>MP4 / MOV containers</td><td>Initial target formats; individual repair cases require validation.</td></tr><tr><td>Other containers</td><td>Not confirmed for the first release.</td></tr><tr><td>Specific camera models</td><td>No model-level guarantee is published in the current public evidence.</td></tr><tr><td>Damage patterns</td><td>Must be tested separately; successful truncation repair does not prove missing-index recovery.</td></tr></tbody></table>
<h2>Why the camera model is not the whole story</h2><p>The same camera can create different media streams depending on resolution, frame rate, codec, bit depth, HDR mode, audio settings and firmware. Two files can both end in <code>.MP4</code> while having different internal structures.</p>
<h2>What compatibility evidence should include</h2><p>A useful compatibility claim should identify the actual device and recording mode, the original file type, the damage introduced or observed, whether a reference was used, the repair result and how the output was independently checked. Synthetic test files are useful for controlled testing but should not be described as proof of real-camera compatibility.</p>
<h2>Unsupported and unverified cases</h2><p>Zero-byte files, deleted-file recovery, physically damaged storage and missing encoded media are different problems from rebuilding a damaged MP4/MOV index. They should not be implied to be supported unless separately implemented and validated.</p>
<div class="article-callout"><p><strong>We will publish compatibility by tested scenario, not by marketing category.</strong> A brand name alone is not evidence that every model or recording mode works.</p></div>
<h2>Compatibility updates</h2><p>The public compatibility matrix will expand only when exact test evidence is available. Current device-specific test records are listed in the <a href="/recovery-evidence/">recovery evidence library</a>.</p>""",
    },
    "/about/": {
        "title": "About Revora: Video Recovery Project & Testing Standards",
        "description": "Learn about Revora's goal: make video recovery more understandable with clear diagnostics, careful repair attempts and honest validation.",
        "label": "Why Revora is being built",
        "h1": "Video recovery should be clear, not mysterious.",
        "lead": "Revora is built around a simple idea: people with damaged footage deserve an honest explanation of what may be wrong, what can be attempted and what the result actually proves.",
        "content": """<h2>A focused utility</h2><p>When an important recording will not open, people often have little information beyond an error message. Revora provides a local MP4/MOV structure pre-check and practical recovery guidance, with the full recovery engine connecting to the same workspace as the final software integration step.</p>
<h2>Useful outcomes over impressive promises</h2><p>Not every damaged recording can be recovered. A missing container index may sometimes be rebuilt when the media data remains intact; missing or overwritten footage cannot be recreated simply by changing the container. The product should explain that difference clearly.</p>
<h2>Evidence before broad claims</h2><p>Device and damage-pattern support should be based on reproducible tests. We aim to describe the exact conditions tested, whether a healthy reference was required and how a repaired output was validated.</p>
<h2>Where the project stands</h2><p>The homepage includes a local MP4/MOV structure pre-check. It is a preliminary diagnostic, not a repair. The browser recovery engine will connect to this workspace as the final software integration step; published development tests are documented separately from the live pre-check.</p>""",
    },
    "/privacy/": {
        "title": "Privacy Information Preview — Revora",
        "description": "Privacy information for the Revora website and its local MP4/MOV structure pre-check. Full recovery-engine privacy details will be published after production audit.",
        "label": "Privacy information",
        "h1": "Privacy at Revora",
        "lead": "This notice describes the current website and local structure pre-check. It is not the final privacy notice for the full recovery engine.",
        "content": """<div class="preview-notice"><strong>Current scope:</strong> the homepage offers a local MP4/MOV structure pre-check. The full recovery engine will be covered by a more complete privacy notice before that software is integrated for public use.</div>
<h2>Information handled by the website</h2><p>The public site is delivered as static HTML, CSS, JavaScript and image assets. The site source does not include user accounts, advertising tags or a third-party analytics product. Visiting the website sends ordinary requests to the hosting platform so it can deliver pages and assets. The hosting provider may process technical request and security information as part of operating the service; see <a href="https://vercel.com/legal/privacy-policy">Vercel's privacy policy</a> for its practices.</p>
<h2>How the structure pre-check handles a selected file</h2><p>The homepage pre-check uses the browser's local File API to read small ranges containing top-level MP4/MOV box headers. It does not send the selected file or its media payload to Revora's server. It does not upload the file, repair it, decode its video/audio or make a complete integrity assessment. The selected file remains under the control of the current browser tab; closing or refreshing the page clears the current selection.</p>
<h2>Full recovery engine</h2><p>The separate browser recovery engine will use browser storage and media-processing APIs. Its final privacy notice will be based on a production network audit and will explain file handling, temporary browser storage, cancellation, cleanup, export behaviour, hosting requests and any third-party requests. The current pre-check description should not be taken as a complete statement about the future recovery engine until that audit is complete.</p>
<h2>Analytics, advertising and cookies</h2><p>The public website source does not add an advertising tag or third-party analytics script. This notice does not make claims about technical storage that may be used by the hosting platform or the visitor's browser.</p>
<h2>Questions and corrections</h2><p>For a website-content or privacy-notice correction, use the <a href="https://github.com/shaunaukb29/video_money/issues">public project issue tracker</a>. Do not include private recordings, passwords or other sensitive information in a public issue.</p>
<p><strong>Last reviewed:</strong> 22 December 2026. This is a current website notice, not the final privacy policy for the full repair application.</p>""",
    },
    "/terms/": {
        "title": "Terms of Use Preview — Revora",
        "description": "Terms information for Revora's current guides and local MP4/MOV structure pre-check. Full recovery-service terms will be published before engine integration.",
        "label": "Service terms",
        "h1": "Terms of use",
        "lead": "These preview terms describe the informational website and local structure pre-check. Full service terms will accompany the integrated recovery application.",
        "content": """<div class="preview-notice"><strong>Current scope:</strong> the homepage provides a local MP4/MOV container-header pre-check. It does not repair, decode or certify a video. The full recovery engine will be covered by complete service terms before public integration.</div>
<h2>Using the website and pre-check</h2><p>You may use the guides and the local structure pre-check for general diagnostic information. The pre-check reads top-level box headers in your browser and reports limited structural observations. It is not a substitute for a full media inspection, backup or professional recovery advice.</p>
<h2>No recovery guarantee</h2><p>A file that contains expected container boxes may still fail to play or decode. A missing <code>moov</code> box does not prove that the underlying media samples are intact or recoverable. The guides and test records describe specific conditions and do not guarantee a result for any other file.</p>
<h2>Preserve important recordings</h2><p>Keep an untouched copy of important source media. Do not overwrite the original recording or the affected storage device while investigating a problem. You are responsible for ensuring that you have the rights to any file you inspect.</p>
<h2>Future recovery service</h2><p>Before the full recovery engine is integrated for public use, Revora will publish complete terms describing supported inputs, user responsibilities, file handling, limitations, intellectual property, liability and contact information.</p>
<h2>Corrections</h2><p>Report factual errors through the <a href="https://github.com/shaunaukb29/video_money/issues">public project issue tracker</a>. Do not share private files or sensitive information in public issues.</p>""",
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


PAGES["/"] = {
    "title": "Free Online MP4 & MOV Video Repair | Revora",
    "description": "Inspect MP4/MOV container structure in your browser, read practical recovery guides and review documented Canon, GoPro and iPhone video-repair tests.",
    "label": "Free online video repair · MP4 and MOV",
    "h1": "Free online video repair for damaged MP4 and MOV.",
    "lead": "Revora brings file-structure checks, practical recovery guidance and documented test evidence together in one browser-first video-recovery project. Start with a local container pre-check, then explore the exact recovery conditions we have tested.",
    "type": "home",
    "content": (ROOT / "homepage.html").read_text(encoding="utf-8"),
}


# Practical diagnostic additions: read-only inspection only; no repair command is suggested here.
PAGES["/moov-atom-not-found/"]["content"] += r"""
<h2>Check what the file contains before trying a repair</h2>
<p>Keep the original untouched and run diagnostic checks against a separate copy. If FFmpeg is installed, <code>ffprobe</code> can report container and stream information when it can parse the file:</p>
<pre><code>ffprobe -v error -show_format -show_streams -of json "damaged-copy.mov"</code></pre>
<p>This command reads the file and prints format and stream information; it does not repair or modify it. The result may be incomplete or may contain an error when the container index is missing. A failed probe is not, by itself, proof that the encoded media payload is gone. See the official <a href="https://ffmpeg.org/ffprobe.html">FFprobe documentation</a> for the available inspection options.</p>
<h2>What the moov atom describes</h2>
<p>In QuickTime files, the <code>moov</code> atom is a container for information describing the movie. It includes track and metadata structures that refer to media samples; it is not generally the location of the encoded audio and video samples themselves. The actual layout depends on the file and its recording or muxing process. Apple describes <a href="https://developer.apple.com/documentation/quicktime-file-format/movie_atoms">QuickTime movie atoms</a>, and the Library of Congress provides a <a href="https://www.loc.gov/preservation/digital/formats/fdd/fdd000052.shtml">QuickTime format description</a>.</p>
<h2>Why changing the extension is not a repair</h2>
<p>Renaming <code>.mov</code> to <code>.mp4</code>, or the reverse, changes the filename but not the bytes or container structure. It cannot rebuild a missing index or replace missing media samples. Likewise, a remux operation that helps one type of truncation does not prove that a missing-<code>moov</code> file can be reconstructed without a compatible reference.</p>
<h2>Before using a recovery tool</h2>
<ul><li>Preserve an untouched copy of the original file.</li><li>Record the exact file size and calculate a SHA-256 hash if you need to confirm that the source remains unchanged.</li><li>Note the camera model and the recording mode, including resolution, frame rate, codec, bit depth/HDR and audio settings where known.</li><li>Keep any healthy sample from the same recording setup separate from the damaged file.</li><li>Do not treat a successful command exit or a file that opens once as proof that the whole recording is complete.</li></ul>
<p>For reference matching, see <a href="/reference-video/">how to choose a compatible reference recording</a>. For the specific test conditions Revora has documented, see the <a href="/recovery-evidence/">recovery evidence library</a>.</p>
"""
PAGES["/recover-interrupted-recording/"]["content"] += r"""
<h2>A safe first-response checklist</h2>
<ol><li><strong>Stop recording to the affected card.</strong> New writes may overwrite data or make a storage problem harder to investigate.</li><li><strong>Do not format the card just to clear a camera warning.</strong> First preserve the media and understand whether the problem is the file, card or camera.</li><li><strong>Copy the damaged file to another drive.</strong> Keep the original in place and work from a duplicate. If copying causes read errors, avoid repeated attempts that may stress failing media.</li><li><strong>Record the exact symptoms.</strong> Save the filename, file size, camera model, recording mode, error message and what happened immediately before recording stopped.</li><li><strong>Keep a healthy sample.</strong> A short completed recording from the same camera and settings may help a recovery method identify stream structure.</li></ol>
<h2>Separate container damage from missing media</h2>
<p>An unfinished MP4/MOV container can have an incomplete index even when some media samples were written. A truncated stream may also be missing its final frames. If the camera never wrote a portion of the scene, or if those bytes were overwritten, a container repair cannot recreate them. Revora's Canon truncation tests are labelled partially recovered because frames at the end remained missing, even though native decoding reported zero errors.</p>
<h2>Read-only inspection with FFprobe</h2>
<p>On a copy of the file, FFprobe may provide information about the container and streams:</p>
<pre><code>ffprobe -v error -show_format -show_streams -of json "damaged-copy.mov"</code></pre>
<p>It is a diagnostic command, not a repair. An error or incomplete output can be consistent with a damaged index; it does not identify every possible cause. Consult the <a href="https://ffmpeg.org/ffprobe.html">FFprobe documentation</a>.</p>
<h2>When to stop experimenting</h2>
<p>If the storage card is failing, the file cannot be copied reliably, or the recording is important and irreplaceable, avoid repeated writes and consider professional media or data-recovery help before trying repair utilities. This guide does not establish SD-card or deleted-file recovery support.</p>
<p>For the difference between an independent reference clip and a copy of the original recording, read the <a href="/reference-video/">reference-video guide</a>. Revora's current camera tests are controlled fault injections, not tests on naturally damaged field recordings.</p>
"""
PAGES["/reference-video/"]["content"] += r"""
<h2>Compare the recordings instead of relying on filenames</h2>
<p>If FFprobe can read both files, inspect each one separately and compare the reported streams. For example:</p>
<pre><code>ffprobe -v error -show_format -show_streams -of json "damaged-copy.mov"
ffprobe -v error -show_format -show_streams -of json "healthy-reference.mov"</code></pre>
<p>Compare the container, video codec and profile, resolution, frame rate, pixel format or bit depth, HDR/colour information, audio codec and sample rate, and any additional data or metadata tracks. FFprobe's <a href="https://ffmpeg.org/ffprobe.html">official documentation</a> explains the format and stream reporting options. If the damaged file cannot be probed, use the known camera recording settings as additional context; do not assume the two files match because both use the same extension.</p>
<h2>Independent reference versus self-reference</h2>
<p>An <strong>independent reference</strong> is a different healthy recording made with the same camera and matching settings. A <strong>self-reference</strong> in a controlled test means the intact original copy of the very recording that was later damaged is used as the donor reference. Those are different evidence conditions. Revora's Canon missing-index test used a distinct EOS 6D clip; the documented GoPro and iPhone missing-index tests used self-reference.</p>
<h2>What a reference cannot do</h2>
<p>A reference can help identify how tracks were encoded or packaged. It cannot supply the missing images, audio or moments from the damaged recording. If a section of media was never written or has been overwritten, a reference file cannot restore that original content.</p>
<p>See the exact reference types and results in the <a href="/recovery-evidence/">public recovery evidence library</a>.</p>
"""

PAGES["/recover-interrupted-recording/"]["content"] += r"""
<h2>Technical references</h2><ul><li><a href="https://developer.apple.com/documentation/quicktime-file-format/movie_atoms">Apple QuickTime movie atoms</a> — background on movie metadata and track structure.</li><li><a href="https://ffmpeg.org/ffprobe.html">FFmpeg FFprobe documentation</a> — read-only container and stream inspection.</li><li><a href="https://www.loc.gov/preservation/digital/formats/fdd/fdd000052.shtml">Library of Congress: QuickTime File Format</a> — format description and preservation context.</li></ul>
"""
PAGES["/reference-video/"]["content"] += r"""
<h2>Technical references</h2><ul><li><a href="https://developer.apple.com/documentation/quicktime-file-format/movie_atoms">Apple QuickTime File Format documentation</a> — describes movie atoms and track/sample metadata.</li><li><a href="https://ffmpeg.org/ffprobe.html">FFmpeg FFprobe documentation</a> — inspect file formats, streams and media parameters.</li></ul>
"""

PAGES["/how-it-works/"]["title"] = "How MP4 & MOV Video Recovery Works | Revora"
PAGES["/how-it-works/"]["description"] = "See how a careful MP4/MOV recovery workflow diagnoses file structure, identifies reference requirements and verifies repair outputs."
PAGES["/how-it-works/"]["h1"] = "How the video-recovery workflow works"
PAGES["/how-it-works/"]["lead"] = "See how the workflow distinguishes container diagnosis, reference requirements, bounded recovery attempts and output verification."
PAGES["/how-it-works/"]["content"] = (ROOT / "how-it-works.html").read_text(encoding="utf-8")
PAGES["/compatibility/"]["title"] = "MP4 and MOV Repair Compatibility: Tested Cases | Revora"
PAGES["/compatibility/"]["description"] = "Review exact Canon, GoPro and iPhone recording tests, reference requirements, browser verification results and formats that remain untested."
PAGES["/compatibility/"]["content"] = (ROOT / "compatibility.html").read_text(encoding="utf-8")
PAGES["/about/"]["title"] = "About Revora: An Evidence-Led Video Recovery Project"
PAGES["/about/"]["description"] = "Meet Revora, an independent video-recovery project publishing practical MP4/MOV guidance, documented tests, methods and limitations."
PAGES["/about/"]["content"] = (ROOT / "about.html").read_text(encoding="utf-8")

PAGES["/recovery-evidence/"] = {
    "title": "Video Repair Evidence & Test Results: Canon, GoPro, iPhone | Revora",
    "description": "Inspect controlled MP4/MOV recovery tests for Canon, GoPro and iPhone recordings, including reference requirements, decode checks, failed cases and limitations.",
    "label": "Public recovery evidence",
    "h1": "Recovery results, with the details left in.",
    "lead": "Explore the exact recordings, controlled damage scenarios, recovery methods and verification results behind Revora's current tests. Successful, failed and inconclusive cases are all documented.",
    "content": (ROOT / "recovery-evidence.html").read_text(encoding="utf-8"),
}


def icon_svg() -> str:
    return '''<svg class="brand-mark" viewBox="0 0 64 64" aria-hidden="true" focusable="false"><rect width="64" height="64" rx="16" fill="#B43F68"/><circle cx="32" cy="32" r="21" fill="#FFE7EF"/><g fill="#B43F68"><circle cx="32" cy="18" r="5.5"/><circle cx="18" cy="32" r="5.5"/><circle cx="46" cy="32" r="5.5"/><circle cx="32" cy="46" r="5.5"/><circle cx="32" cy="32" r="4.2"/></g></svg>'''


PUBLIC_PATHS = [
    "/", "/moov-atom-not-found/", "/recover-interrupted-recording/",
    "/reference-video/", "/how-it-works/", "/compatibility/",
    "/about/", "/recovery-evidence/",
]
NOINDEX_PATHS = {"/privacy/", "/terms/", "/licenses/"}


def header(path: str) -> str:
    nav_items = []
    for href, label in NAV:
        current = ' aria-current="page"' if path == href else ""
        nav_items.append(f'<a href="{href}"{current}>{escape(label)}</a>')
    return f'''<a class="skip-link" href="#main">Skip to content</a>
<div class="announcement-bar"><span class="announcement-dot" aria-hidden="true"></span><span>Free MP4/MOV video recovery · Browser-first tools · Documented test results</span></div>
<header class="site-header"><div class="wrap header-inner"><a class="brand" href="/" aria-label="Revora home">{icon_svg()}<span class="brand-name">Revora</span></a>
<button class="menu-toggle" type="button" data-menu-toggle aria-expanded="false" aria-controls="primary-navigation"><span aria-hidden="true">☰</span><span>Menu</span></button>
<nav class="site-nav" id="primary-navigation" data-site-nav aria-label="Main navigation">{''.join(nav_items)}<a class="nav-cta" href="/#repair-workspace">Check a video <span aria-hidden="true">↓</span></a></nav></div></header>'''


def footer() -> str:
    return f'''<footer class="site-footer"><div class="wrap"><div class="footer-grid"><div class="footer-brand"><a class="brand" href="/">{icon_svg()}<span class="brand-name">Revora</span></a><p>Free MP4/MOV video-recovery tools and guidance, grounded in documented tests and honest result reporting.</p><p class="footer-disclaimer">Recovery depends on the condition of the original recording. Test results apply only to the exact files and settings documented.</p></div><div class="footer-col"><h2>Recovery guides</h2><a href="/moov-atom-not-found/">Moov atom not found</a><a href="/recover-interrupted-recording/">Interrupted recordings</a><a href="/reference-video/">Reference video guide</a><a href="/compatibility/">Formats and compatibility</a></div><div class="footer-col"><h2>Revora</h2><a href="/recovery-evidence/">Recovery evidence</a><a href="/how-it-works/">How it works</a><a href="/about/">About and editorial standards</a><a href="https://github.com/shaunaukb29/video_money/issues">Report a correction ↗</a><a href="/privacy/">Privacy information</a><a href="/terms/">Terms</a><a href="/licenses/">Third-party licenses</a><a href="https://github.com/shaunaukb29/video_money">Public project repository ↗</a></div></div><div class="footer-bottom"><span>© 2026 Revora.</span><span>Independent video-recovery project · Free by design</span></div></div></footer>'''


def page_html(path: str, page: dict) -> str:
    canonical = BASE_URL + (path if path == "/" else path)
    title = escape(page["title"])
    desc = escape(page["description"])
    noindex = path in NOINDEX_PATHS
    robots = "noindex, nofollow, noarchive" if noindex else "index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1"
    if page.get("type") == "home":
        main = f'''<main id="main">{page['content']}</main>'''
    else:
        main = f'''<main id="main"><section class="page-hero"><div class="wrap"><div class="breadcrumbs"><a href="/">Home</a> <span aria-hidden="true">/</span> {escape(page['label'])}</div><span class="eyebrow">{escape(page['label'])}</span><h1>{escape(page['h1'])}</h1><p class="lead">{escape(page['lead'])}</p><div class="article-byline"><span>Maintained by the <a href="/about/">Revora project</a></span><span>Last reviewed <time datetime="{SITE_REVIEWED_DATE}">22 December 2026</time></span><a href="/about/#editorial-standards">Editorial and testing standards</a></div></div></section><div class="wrap article-layout"><article class="article-body">{page['content']}</article><aside class="article-aside" aria-label="Explore Revora"><h2>Explore Revora</h2><a href="/recovery-evidence/">Recovery test evidence</a><a href="/moov-atom-not-found/">Moov atom not found</a><a href="/recover-interrupted-recording/">Interrupted recordings</a><a href="/reference-video/">Choosing a reference video</a><a href="/compatibility/">Formats and compatibility</a><a href="/how-it-works/">How it works</a></aside></div></main>'''
    og_image = BASE_URL + "/assets/og-image.png"
    jsonld = ""
    if path == "/":
        jsonld_data = {
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "Organization",
                    "@id": BASE_URL + "/#project",
                    "name": "Revora",
                    "url": BASE_URL + "/",
                    "description": "An independently maintained MP4/MOV video-recovery project publishing a local browser pre-check, practical guides and documented test evidence.",
                    "logo": {"@type": "ImageObject", "url": BASE_URL + "/assets/apple-touch-icon.png", "width": 180, "height": 180},
                    "sameAs": ["https://github.com/shaunaukb29/video_money"],
                },
                {
                    "@type": "WebSite",
                    "@id": BASE_URL + "/#website",
                    "name": "Revora",
                    "url": BASE_URL + "/",
                    "description": "Free MP4/MOV video-recovery guidance, a local browser structure pre-check and documented tests.",
                    "publisher": {"@id": BASE_URL + "/#project"},
                },
            ],
        }
        jsonld = '<script type="application/ld+json">' + json.dumps(jsonld_data, ensure_ascii=False, separators=(",", ":")) + '</script>' 
    else:
        crumbs = [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE_URL + "/"},
            {"@type": "ListItem", "position": 2, "name": page.get("label", page.get("h1", "Revora")), "item": canonical},
        ]
        project_ref = {"@id": BASE_URL + "/#project"}
        graph = [
            {"@type": "WebPage", "name": page["title"], "description": page["description"], "url": canonical, "dateModified": SITE_REVIEWED_DATE, "publisher": project_ref},
            {"@type": "BreadcrumbList", "itemListElement": crumbs},
        ]
        if path in {"/moov-atom-not-found/", "/recover-interrupted-recording/", "/reference-video/", "/how-it-works/", "/compatibility/", "/recovery-evidence/"}:
            graph.append({
                "@type": "TechArticle",
                "headline": page["h1"],
                "description": page["description"],
                "mainEntityOfPage": canonical,
                "dateModified": SITE_REVIEWED_DATE,
                "author": {"@type": "Organization", "name": "Revora project", "url": BASE_URL + "/about/"},
                "publisher": project_ref,
                "image": og_image,
            })
        schema = {"@context": "https://schema.org", "@graph": graph}
        jsonld = '<script type="application/ld+json">' + json.dumps(schema, ensure_ascii=False, separators=(",", ":")) + '</script>'
    author_meta = '<meta name="author" content="Revora project">'
    google_verification = (
        '<meta name="google-site-verification" content="i-4yPYO57ObTX9pnbY3SBp6mOIJd_WH2_1hmpg1Kt5Y">'
        if path == "/" else ""
    )
    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  {google_verification}
  {author_meta}
  <meta name="robots" content="{robots}">
  <meta name="googlebot" content="{robots}">
  <title>{title}</title>
  <meta name="description" content="{desc}">
  <link rel="canonical" href="{escape(canonical)}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Revora">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{desc}">
  <meta property="og:url" content="{escape(canonical)}">
  <meta property="og:image" content="{escape(og_image)}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="Revora — free video repair and recovery evidence">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{title}">
  <meta name="twitter:description" content="{desc}">
  <meta name="twitter:image" content="{escape(og_image)}">
  <meta name="theme-color" content="#171d2b">
  <link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
  <link rel="preload" href="/assets/site.css" as="style">
  <link rel="stylesheet" href="/assets/site.css">
  <script src="/assets/site.js" defer></script>
  {jsonld}
</head>
<body>{header(path)}{main}{footer()}</body>
</html>
'''


def main() -> None:
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / "assets", DIST / "assets")
    if (ROOT / "data").exists():
        shutil.copytree(ROOT / "data", DIST / "data")
    today = SITE_REVIEWED_DATE
    for path, page in PAGES.items():
        destination = DIST / ("index.html" if path == "/" else path.strip("/") / Path("index.html"))
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(page_html(path, page), encoding="utf-8")
    (DIST / "404.html").write_text(f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Page not found | Revora</title><link rel="icon" href="/assets/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="/assets/site.css"></head><body>{header("")}<main id="main"><section class="page-hero"><div class="wrap"><span class="eyebrow">404 · Page not found</span><h1>This page isn't here.</h1><p class="lead">The address may have changed or the page may not exist. Head back to Revora or explore the recovery guides.</p><p class="return-link"><a class="button button--dark" href="/">Return to Revora</a></p></div></section></main>{footer()}</body></html>''', encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE_URL}/sitemap.xml\n", encoding="utf-8")
    urls = "\n".join(f'  <url><loc>{BASE_URL}{path}</loc><lastmod>{today}</lastmod></url>' for path in PUBLIC_PATHS)
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>\n', encoding="utf-8")
    print(f"Generated {len(PAGES)} static pages in {DIST}; {len(PUBLIC_PATHS)} indexable URLs; base URL {BASE_URL}")


if __name__ == "__main__":
    main()
