#!/usr/bin/env python3
"""Generate Revora's static, crawlable website using only Python's standard library."""
from pathlib import Path
from html import escape
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse, unquote
import shutil
import datetime
import json
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
BASE_URL = "https://revora-tech.vercel.app"
SITE_NAME = "Revora"

NAV = [
    ("/#repair-workspace", "Repair a video"),
    ("/#guides", "Guides"),
    ("/how-it-works/", "How it works"),
    ("/compatibility/", "Compatibility"),
]

SITE_REVIEWED_DATE = "2026-12-27"
PAGE_REVIEWED_DATES = {"/": "2026-12-27", "/moov-atom-not-found/": "2026-12-27", "/recover-interrupted-recording/": "2026-12-27", "/compatibility/": "2026-12-27", "/reference-video/": "2026-12-27", "/reference-video/watch/": "2026-12-27", "/recovery-evidence/": "2026-12-27", "/how-it-works/": "2026-12-27", "/about/": "2026-12-27", "/privacy/": "2026-12-24", "/terms/": "2026-12-24", "/licenses/": "2026-12-24"}

PAGES = {
    "/": {
        "title": "Free Online MP4 & MOV Video Repair Tool | Revora",
        "description": "Repair corrupted MP4 and MOV videos free in your browser. Diagnose moov errors and interrupted recordings, then review recovery checks and export the result.",
        "label": "Free online MP4 and MOV video repair",
        "h1": "Free online MP4 & MOV video repair.",
        "lead": "Diagnose a damaged MP4 or MOV in your browser, attempt a supported recovery method, verify the output and export it. Repair processing runs locally; the video is not uploaded to a remote server for repair. No account or payment is required, while practical limits depend on your browser, device, format support and the media data that remains.",
        "type": "home",
        "content": """<section class="section"><div class="wrap"><div class="section-heading"><span class="eyebrow">A practical approach</span><h2>Understand the problem before attempting recovery.</h2><p>Video damage can have different causes. A missing container index is not the same as missing video data, and a repair attempt should never be presented as a guarantee.</p></div><div class="card-grid"><article class="info-card"><span class="card-index">01</span><h3>Understand the damage</h3><p>Learn what common MP4 and MOV errors mean and what they do — and do not — tell you about the recording.</p></article><article class="info-card"><span class="card-index">02</span><h3>Know what may be needed</h3><p>Some structural recovery methods may require a healthy reference clip recorded with compatible camera settings.</p></article><article class="info-card"><span class="card-index">03</span><h3>Judge the result carefully</h3><p>A file that opens is not necessarily fully recovered. Verification matters, and limitations should be explained.</p></article></div></div></section>
<section class="section section--flush-top"><div class="wrap"><div class="section-heading"><span class="eyebrow">Video repair guides</span><h2>Start with the issue you're seeing.</h2><p>These practical guides explain common structural problems without promising that every recording can be restored.</p></div><div class="guide-list"><a class="guide-link" href="/moov-atom-not-found/"><div><strong>“Moov atom not found”</strong><span>What the message means and why it appears.</span></div><span class="guide-arrow" aria-hidden="true">↗</span></a><a class="guide-link" href="/recover-interrupted-recording/"><div><strong>Recover an interrupted recording</strong><span>What can happen when recording stops unexpectedly.</span></div><span class="guide-arrow" aria-hidden="true">↗</span></a><a class="guide-link" href="/reference-video/"><div><strong>What is a reference video?</strong><span>When a healthy clip from the same camera may help.</span></div><span class="guide-arrow" aria-hidden="true">↗</span></a><a class="guide-link" href="/compatibility/"><div><strong>Formats and compatibility</strong><span>Why device names alone cannot guarantee recovery.</span></div><span class="guide-arrow" aria-hidden="true">↗</span></a></div></div></section>
<section class="section section--flush-top"><div class="wrap"><div class="honesty-band"><h2>Built around honest outcomes.</h2><p>Revora's aim is to explain what was attempted, what was validated and what remains uncertain. The browser-based repair workflow is available now. Revora documents supported methods, tested recording samples, verification results and known limitations so users can judge each outcome.</p></div></div></section>""",
    },
    "/moov-atom-not-found/": {
        "title": "Moov Atom Not Found? Fix MP4 & MOV Video Files | Revora",
        "description": "Understand “moov atom not found” in MP4/MOV files, why recordings become unfinalized, when a matching reference may help and how to inspect the file safely.",
        "label": "MP4 and MOV container errors",
        "h1": "How to Fix “Moov Atom Not Found” in MP4 & MOV Files",
        "lead": "This FFmpeg error means the player or parser cannot find a usable movie-metadata index in an MP4 or MOV file. The encoded video and audio may still be present, but recovery depends on what data survived and whether the missing structure can be reconstructed.",
        "content": """<section class="article-callout"><p><strong>Seeing “moov atom not found”?</strong> Do not format the card, record more footage to it or overwrite the damaged file. If the file can be copied reliably, preserve the original and work from a separate copy. If the card produces read errors or disconnects, stop repeated attempts.</p></section>
<section class="article-callout" aria-label="Quick triage">
<p><strong>Choose the situation that best matches your file:</strong></p>
<ul>
<li><strong>The player or editor reports “moov atom not found”:</strong> the movie index may be missing or unreadable. File size alone cannot tell you whether the encoded video and audio samples are still present. Start by checking the container structure.</li>
<li><strong>The camera stopped while recording:</strong> the file may be truncated as well as missing final metadata. Follow the <a href="/recover-interrupted-recording/">interrupted-recording guide</a> before choosing a recovery method.</li>
<li><strong>The memory card or file copy produces read errors:</strong> stop repeated attempts and protect the source. Rebuilding a container index cannot repair failing storage or recover bytes that cannot be read.</li>
</ul>
<p><a href="/#repair-workspace">Use Revora’s free online MP4/MOV video repair tool</a> to diagnose a damaged recording and attempt a supported recovery. The available method depends on the damage pattern; some cases may require a compatible healthy reference video. Review the verification result before exporting.</p>
</section>
<h2>What the <code>moov</code> atom actually does</h2>
<p>MP4 and MOV are container formats. They hold encoded media (such as H.264 or HEVC video and AAC or PCM audio) alongside information that describes how those media samples are organised. In the QuickTime/ISO Base Media File Format family, this information is stored in boxes, traditionally also called atoms.</p>
<p>The <code>moov</code> box is the movie metadata index. It contains movie and track descriptions, timing information, sample tables and references that let a player locate and interpret the encoded samples. The media payload is commonly stored in one or more <code>mdat</code> boxes. In a simple file, you may see a layout resembling <code>ftyp</code>, <code>mdat</code>, <code>moov</code> — but box order varies, and this is not a rule for every MP4 or MOV.</p>
<p>This distinction matters: losing the index does not automatically mean every encoded frame has disappeared. But having a large <code>mdat</code> box does not prove that its contents are complete, readable or recoverable either.</p>
<h2>What does “moov atom not found” tell you?</h2>
<p>It tells you that the application or parser could not find a usable movie metadata box where it expected one. It does <strong>not</strong> identify the cause by itself. The box may be absent, truncated, corrupted, outside the portion of the file that was copied, or the file may not be the kind of MP4/MOV structure the tool expects.</p>
<ul>
<li><strong>Missing:</strong> the file may contain media data but no completed movie index.</li>
<li><strong>Truncated:</strong> the file may end before the complete metadata or media payload was written.</li>
<li><strong>Corrupted:</strong> box sizes or metadata contents may be damaged, making the structure impossible to parse reliably.</li>
<li><strong>Incomplete copy:</strong> the source recording may be healthy while the copied file is shorter or damaged.</li>
<li><strong>Different container layout:</strong> fragmented MP4 and other specialised recording workflows use additional structures; a simple missing-<code>moov</code> explanation may not fit every file.</li>
</ul>
<p>A file extension is not enough to identify the internal layout. Renaming <code>.mov</code> to <code>.mp4</code>, or the reverse, does not rebuild missing metadata.</p>
<h2>Why can this happen to a camera recording?</h2>
<p>Many cameras write media while recording and finalise or update container metadata as the clip is closed. A battery failure, power loss, crash, forced shutdown, card removal or interrupted write can leave a recording unfinished. The exact behaviour depends on the camera, firmware, recording mode and file format; not every interrupted recording loses its <code>moov</code> box.</p>
<p>Other causes are less dramatic: a failing memory card, a faulty card reader, an interrupted transfer, filesystem damage or a file copied from a device before it had finished writing. If the card itself is unstable, container repair is not the first problem to solve.</p>
<h2>Camera models Revora has actually tested</h2>
<p>The following are controlled development tests on authentic camera-origin recordings. The damaged files were created from disposable copies by deliberately removing or truncating data. These results are evidence for the exact samples and settings below, not a guarantee for every recording from the same model.</p>
<div class="record-table-wrap"><table class="evidence-table"><thead><tr><th>Camera model and tested recording</th><th>Damage introduced</th><th>Reference used</th><th>What the test established</th></tr></thead><tbody>
<tr><td><strong>Canon EOS 6D</strong><br>MOV · H.264 High · 1920×1080 · 25 fps · PCM 48 kHz</td><td>Atom-aware removal of the <code>moov</code> box</td><td>Different healthy EOS 6D clip (<code>mvi_9113.mov</code>)</td><td>Three tracks rebuilt. Native FFmpeg full decode reported zero errors. Browser WebCodecs decoded 10 sampled frames; overall status remains partially validated.</td></tr>
<tr><td><strong>GoPro HERO5 Black</strong><br>MP4 · H.264 · 848×480 · 29.97 fps</td><td>Trailing <code>moov</code> box removed</td><td>Intact copy of the same original recording</td><td>Five tracks rebuilt; GPMF telemetry was preserved byte-for-byte; native video/audio decode passed. Browser sampling remained partial.</td></tr>
<tr><td><strong>GoPro HERO6 Black</strong><br>MP4 · H.264 · 848×480 · 29.97 fps</td><td>Trailing <code>moov</code> box removed</td><td>Intact copy of the same original recording</td><td>Five tracks rebuilt; GPMF telemetry was preserved byte-for-byte; native video/audio decode passed. Browser sampling remained partial.</td></tr>
<tr><td><strong>Apple iPhone 14</strong><br>MOV · HEVC Main 10 HDR HLG · 1920×1080 · 30 fps · AAC</td><td>Trailing <code>moov</code> box removed</td><td>Intact copy of the same original recording</td><td>Three tracks rebuilt and native FFmpeg full decode reported zero errors. Browser verification was inconclusive because the test browser lacked an HEVC Main 10 decoder.</td></tr>
</tbody></table></div>
<p><strong>Important distinction:</strong> the Canon test used an independent clip from the same camera model. The GoPro and iPhone tests used a healthy copy of the same recording as the reference. A same-file reference test does not prove that an independently recorded donor clip will work equally well.</p>
<p>There are also no-reference tests, but they are not all successes. The GoPro HERO5 no-reference profile selector chose 1920×1080 at 60 fps for an 848×480 at 29.97 fps source. The HERO6 selector chose 3840×2160 at 24 fps. The verifier blocked both mismatched outputs rather than offering them as repaired files.</p>
<p>See the <a href="/recovery-evidence/#canon-independent">Canon EOS 6D missing-index record</a>, <a href="/recovery-evidence/#gopro">GoPro HERO5/HERO6 records</a>, <a href="/recovery-evidence/#iphone">iPhone 14 record</a> and the <a href="/compatibility/">full compatibility and limitations page</a> for the underlying evidence.</p>
<h2>What about DJI, Sony, Blackmagic, dashcams and other phones?</h2>
<p>They are not covered by the model tests above. Revora has not validated DJI drone recordings, Sony camera recordings, Blackmagic camera files, modern dashcam footage or other iPhone/Android models in this specific missing-<code>moov</code> recovery workflow. That does not mean those files are impossible to recover; it means we do not have evidence to make a model-specific claim.</p>
<p>Even within one product line, recording modes can differ. Resolution, frame rate, codec, bit depth, HDR mode, audio format, metadata tracks, firmware and container layout can all affect whether a reconstruction method has enough information. “Works with GoPro” or “supports iPhone MOV” would be too broad a claim based on the tests currently published.</p>
<h2>When is a reference video needed?</h2>
<p>Some recovery methods need a healthy reference recording to infer stream parameters and rebuild the container structure. A useful reference is usually made by the same camera and, as closely as possible, the same recording mode:</p>
<ul>
<li>same camera model and preferably the same firmware/configuration;</li>
<li>same resolution, frame rate and frame-rate mode (including variable-frame-rate settings, if applicable);</li>
<li>same codec and profile, such as H.264 or HEVC, and the same bit depth/HDR mode;</li>
<li>same audio configuration and relevant in-camera recording options;</li>
<li>a normally completed clip that plays correctly and has not itself been edited or converted.</li>
</ul>
<p>A reference helps describe the structure of the recording. It does not contain the missing scene, replace damaged frames or recreate audio that was never written. A reference from a different model or mode may be incompatible even when both files use the same <code>.MP4</code> or <code>.MOV</code> extension.</p>
<p>Read <a href="/reference-video/">how to choose a compatible reference video</a> before using a donor clip. Keep the donor file unchanged too.</p>
<h2>How to investigate the file safely</h2>
<ol>
<li><strong>Protect the source.</strong> Stop using the affected card. Do not format it, record new footage or run filesystem repair on it before preserving the available data.</li>
<li><strong>Make a copy only if it reads reliably.</strong> Copy the damaged file to a different drive and inspect a working copy. If the card disconnects or produces I/O errors, stop repeated attempts and consider specialist data-recovery help.</li>
<li><strong>Record the exact camera settings.</strong> Note model, firmware if known, resolution, frame rate, codec, HDR/bit depth, audio settings, file size and what happened before the error appeared.</li>
<li><strong>Check whether the file is actually truncated.</strong> Compare its size and duration with other clips from the same session, if available. A large file is not proof that all media samples are present.</li>
<li><strong>Use diagnostics on a copy.</strong> FFprobe can inspect readable container and stream metadata, but it cannot reconstruct a missing index.</li>
</ol>
<p>Example diagnostic command:</p>
<pre><code>ffprobe -v error -show_format -show_streams -of json "damaged-copy.mov"</code></pre>
<p>This is an inspection command, not a repair command. An error or missing stream information is a clue, not proof that the encoded media is gone. See the <a href="https://ffmpeg.org/ffprobe.html">official FFprobe documentation</a>.</p>
<h2>How to fix “moov atom not found” in an MP4 or MOV file</h2>
<p>There is no single command that can recreate a missing movie index from nothing. The right approach is to protect the original, establish whether the file is incomplete or structurally damaged, and use a recovery method that can rebuild the required track and sample information when enough evidence remains.</p>
<ol>
<li><strong>Preserve the source first.</strong> Stop recording to the affected card. If the file reads reliably, make a separate working copy and leave the original unchanged. If the card reports read errors or disconnects, stop repeated copy attempts.</li>
<li><strong>Confirm the file and container.</strong> Check that the copy is complete and really is an MP4/MOV recording. Renaming the extension does not change its internal structure.</li>
<li><strong>Inspect what remains.</strong> Use FFprobe on the working copy if possible. An error can indicate that the index is unavailable; it does not establish whether the encoded media samples are intact.</li>
<li><strong>Determine whether a reference is needed.</strong> Some missing-index recovery methods need a healthy clip from the same camera and closely matched recording mode to infer codec, timing, track and sample-table details. A random MP4 or MOV is not a suitable substitute.</li>
<li><strong>Verify the recovered output.</strong> Check duration, playback at the beginning, middle and end, audio/video synchronisation, seeking and expected tracks. Keep the result separate from the original.</li>
</ol>
<p>If the camera stopped unexpectedly, the file may also be truncated. A repair can sometimes make the portion already written playable, but it cannot recreate frames or audio that were never saved. See the <a href="/recover-interrupted-recording/">interrupted-recording recovery guide</a> for preservation steps and truncation symptoms.</p>
<h2>Can FFmpeg fix “moov atom not found”?</h2>
<p>FFmpeg is useful for inspecting, remuxing and converting media that it can successfully read. But a normal remux command still needs enough valid input structure to identify the streams and their samples. If the <code>moov</code> metadata is genuinely missing, a command such as <code>ffmpeg -i damaged.mp4 -c copy output.mp4</code> will commonly fail at input parsing; it does not independently reconstruct the missing movie index.</p>
<p>Likewise, <code>-movflags +faststart</code> moves an existing <code>moov</code> box towards the beginning of an output file. It is not a missing-<code>moov</code> recovery option. Do not treat either command as a universal fix. A reconstruction workflow may need a compatible reference recording or a specialised scan of surviving media data, and its output still needs validation.</p>
<p>For read-only inspection, see the <a href="https://ffmpeg.org/ffprobe.html">official FFprobe documentation</a>. For choosing a donor clip, use the <a href="/reference-video/">reference-video matching guide</a>.</p>
<h2>What recovery can and cannot restore</h2>
<p>If the encoded media samples remain readable and enough structural information can be reconstructed, a repair may produce a file that players can open. The result still needs checking. If the recording stopped before the final frames were written, a repaired container may play only up to the point where data ends. If the card has unreadable sectors, rebuilding the index cannot make those bytes readable.</p>
<p>After any recovery, check the duration, playback at the beginning/middle/end, all expected audio and video tracks, audio sync, seeking and playback stability. Do not judge success solely by whether a new file was created or whether one decoder exits without errors.</p>
<p>Revora's separate Canon truncation tests illustrate this: native FFmpeg decoding reported zero errors, but the recovered outputs still lacked 12 frames in the mild case and 39 in the moderate case. Those outcomes are labelled <em>partially recovered</em>, not complete. See the <a href="/recovery-evidence/#canon-truncation">Canon truncation evidence</a>.</p>
<h2>What Revora can currently do</h2>
<p>Revora provides a browser-based MP4/MOV recovery workflow. It can diagnose supported file conditions, attempt an appropriate recovery method, verify the resulting file and let you export the output. Not every damaged recording can be recovered: results depend on the surviving media data, the damage pattern and, for some methods, a compatible reference recording. The model-specific results on this page come from controlled tests on damaged copies; they are not a guarantee for every naturally corrupted recording or every device model.</p>
<p>We publish exact test conditions and failures so readers can distinguish a demonstrated result from an untested possibility. For the complete dataset, see the <a href="/recovery-evidence/">recovery evidence library</a>.</p>
<h2>Technical references</h2>
<ul>
<li><a href="https://developer.apple.com/documentation/quicktime-file-format/movie_atoms">Apple QuickTime File Format: Movie atoms</a> — primary documentation for movie atoms and metadata structure.</li>
<li><a href="https://www.loc.gov/preservation/digital/formats/fdd/fdd000052.shtml">Library of Congress: QuickTime File Format</a> — format description and preservation context.</li>
<li><a href="https://ffmpeg.org/ffprobe.html">FFmpeg FFprobe documentation</a> — reference for inspecting container and stream metadata.</li>
</ul>""",
    },
    "/recover-interrupted-recording/": {
        "title": "Recover an Interrupted MP4 or MOV Recording | Revora",
        "description": "Recover an interrupted MP4 or MOV after battery loss, shutdown or a failed write. Learn what to preserve, what repair may restore and what it cannot.",
        "label": "Recording stopped unexpectedly",
        "h1": "How to Recover an Interrupted MP4 or MOV Recording",
        "lead": "A camera that loses power or stops writing unexpectedly may leave an MP4 or MOV file unfinished. The right next step depends on what was successfully written before the interruption.",
        "content": """<section class="article-callout"><p><strong>If this just happened:</strong> stop recording to the affected card, do not format it, and keep the damaged file separate from any repair attempt. If the card or file is showing read errors, stop trying to copy it repeatedly. The priority is preserving what remains, not making the camera ready for its next recording.</p></section>
<h2>First: protect the recording</h2>
<ol>
<li><strong>Stop using the affected card.</strong> Do not record more footage, delete files or format the card. New writes can overwrite data that may still be recoverable. If the camera is still on and behaving unpredictably, follow the device manufacturer's safe shutdown procedure rather than pulling storage while it is writing.</li>
<li><strong>Do not run repair or “fix” tools on the card.</strong> Avoid in-camera repair prompts, filesystem repair utilities and repeated recovery attempts until you have preserved the available data. These operations may write to the original media.</li>
<li><strong>Keep the original file untouched.</strong> If the file can be read reliably, copy it to a different drive and make a second working copy for inspection. Keep the card and original file unchanged. If copying produces I/O errors, the card disconnects, or the file size changes between attempts, stop and consider a specialist rather than repeatedly stressing the media.</li>
<li><strong>Keep related files.</strong> Preserve the whole recording folder, including sidecar, metadata, low-resolution proxy or companion files. Do not rename, trim, convert or re-export the damaged recording.</li>
<li><strong>Keep a healthy sample if you already have one.</strong> A normally completed clip from the same camera and recording mode can help some structural recovery methods. Do not make a new recording on the affected card just to create one.</li>
</ol>
<h2>What happened, and what does it suggest?</h2>
<p>An interrupted recording can leave more than one kind of damage. Many MP4 and MOV workflows write encoded media as recording proceeds, then write or update important container information when the recording is finalised. If power is lost, the camera crashes or storage is interrupted, the file may be left without a complete index. In other cases, the media stream itself may be truncated or the storage may have read errors.</p>
<div class="record-table-wrap"><table class="evidence-table"><thead><tr><th>What you notice</th><th>What it could mean</th><th>Prudent next step</th></tr></thead><tbody>
<tr><td>File exists and has a substantial size, but will not open</td><td>Container metadata may be incomplete, or the stream may be damaged. File size alone cannot tell which.</td><td>Preserve a copy; inspect the copy without modifying the original.</td></tr>
<tr><td>File is unusually small or zero bytes</td><td>The camera may not have written much media, or the directory entry may not reflect readable content.</td><td>Do not assume repair can recreate footage that was never recorded. Preserve the card.</td></tr>
<tr id="truncation"><td>Video plays but stops before the expected ending</td><td>The file may be truncated; later frames or audio may never have been written.</td><td>Check the actual duration and playback near the ending. Do not treat a playable file as complete.</td></tr>
<tr><td>Copying causes errors or the card disconnects</td><td>The issue may involve the card, reader or filesystem, not just the video container.</td><td>Stop repeated copy attempts. For important footage, seek data-recovery help before repair experiments.</td></tr>
<tr><td>Camera asks to repair or format the card</td><td>The camera may be unable to read the filesystem or recording structure.</td><td>Do not format simply to clear the warning. Preserve the card and investigate first.</td></tr>
</tbody></table></div>
<p>These are clues, not a diagnosis. The same symptom can have different causes, and a video repair utility cannot fix a physically failing card or recover bytes that are no longer present.</p>
<h2>Why the file may be unreadable</h2>
<p>MP4 and MOV are container formats. Alongside encoded picture and sound, the container stores information that describes tracks, timing and where media samples are located. If the recording stops before this information is written correctly, a player may not know how to navigate the media even when some encoded data remains.</p>
<p>That is different from a recording that is simply cut off. If the camera stopped writing halfway through a scene, a structural repair may make the written portion easier to play, but it cannot recreate the frames or sound that were never saved. Storage errors can create a third problem: some of the bytes may be unreadable regardless of the container structure.</p>
<p>For the specific <code>moov atom not found</code> message, see the <a href="/moov-atom-not-found/">plain-English explanation of the moov atom error</a>.</p>
<h2>Can an interrupted recording be repaired?</h2>
<p>Possibly, but the answer depends on what was actually written and what kind of damage occurred. If the media samples are intact and the main problem is unfinished container metadata, a compatible structural reconstruction may help. If the stream is truncated, the playable result may end early. If media data was never recorded, overwritten or cannot be read from the card, software cannot reliably restore the missing original scene.</p>
<p>Some reconstruction methods also need a healthy reference recording from the same camera and compatible settings. A reference can help identify stream structure; it is not a source of replacement footage. The <a href="/reference-video/">reference-video guide</a> explains how to choose one and what settings matter.</p>
<h2>How to inspect a copy without changing it</h2>
<p>If you have a separate copy of the damaged file and FFmpeg is installed, FFprobe can attempt to report its container and stream information:</p>
<pre><code>ffprobe -v error -show_format -show_streams -of json "damaged-copy.mov"</code></pre>
<p>This command reads the named file and prints diagnostic information; it does not repair it. If the container index is missing or damaged, FFprobe may return an error or incomplete information. That does not prove the media payload is gone. Read the <a href="https://ffmpeg.org/ffprobe.html">official FFprobe documentation</a> for details.</p>
<p>You can also record basic facts without running any tool: exact file size, filename, extension, camera model, resolution and frame rate if known, and the error shown by the player. Keep a note of what happened immediately before the recording stopped. Do not upload private footage to an unfamiliar website just to obtain a diagnosis.</p>
<h2>How to judge a recovered file</h2>
<p>A repair tool reporting “success” or producing a file is only the beginning. Check the output separately from the original:</p>
<ul>
<li><strong>Duration:</strong> does it cover the expected recording period, or does it stop early?</li>
<li><strong>Beginning, middle and end:</strong> play or inspect different parts, not only the first few seconds.</li>
<li><strong>Audio and video:</strong> are the expected tracks present, and do they remain in sync?</li>
<li><strong>Playback stability:</strong> do seeking and playback work beyond one media player?</li>
<li><strong>File integrity:</strong> keep the recovered output separate and retain the original until you have checked and backed up the result.</li>
</ul>
<p>A decoder completing without errors is useful evidence, but it does not prove that missing frames have been recreated or that every part of the recording is present. Revora's published Canon truncation tests are labelled partially recovered because frames at the end remained missing even though native FFmpeg decoding reported zero errors. See the <a href="/recovery-evidence/#canon-truncation">specific Canon truncation test records</a> and the <a href="/compatibility/">tested compatibility conditions</a>.</p>
<h2>When should you stop and get specialist help?</h2>
<p>Stop experimenting if the card is physically damaged, repeatedly disconnects, becomes unusually hot, cannot be read consistently, or contains footage that is irreplaceable. Also stop if the damaged file cannot be copied without read errors. A specialist may be able to assess the storage media before additional attempts reduce the available options. This guide does not claim that Revora can recover deleted files, repair SD-card hardware or reconstruct physically unreadable sectors.</p>
<h2>What Revora can currently do</h2>
<p>Revora provides a browser-based MP4/MOV recovery workflow that can diagnose supported damage patterns, attempt an appropriate recovery method, verify the output and export the result. The <a href="/recovery-evidence/">recovery evidence library</a> documents controlled fault-injection tests on copies of healthy source recordings. Those records demonstrate specific methods under specific conditions; they do not guarantee that every naturally interrupted recording or every device model can be recovered.</p>
<h2>Quick checklist before you do anything else</h2>
<ul>
<li>Stop recording to the affected card and do not format it.</li>
<li>Keep the original card and damaged file unchanged.</li>
<li>If the file copies reliably, make a working copy on another drive.</li>
<li>If copying produces errors, stop repeated attempts.</li>
<li>Keep the original folder and any companion files.</li>
<li>Write down the camera, settings, file size, error message and interruption circumstances.</li>
<li>Keep an already-existing healthy sample from the same recording setup, if available.</li>
<li>Only judge a repair after checking duration, tracks, sync and playback throughout.</li>
</ul>
<h2>Technical references</h2>
<ul>
<li><a href="https://developer.apple.com/documentation/quicktime-file-format/movie_atoms">Apple QuickTime File Format: Movie atoms</a> — primary technical background on movie metadata and track structure.</li>
<li><a href="https://ffmpeg.org/ffprobe.html">FFmpeg FFprobe documentation</a> — reference for read-only format and stream inspection.</li>
<li><a href="https://www.loc.gov/preservation/digital/formats/fdd/fdd000052.shtml">Library of Congress: QuickTime File Format</a> — format description and preservation context.</li>
</ul>"""
    },
    "/reference-video/": {
        "title": "Choose a Reference Video for MP4 & MOV Repair | Revora",
        "description": "Choose a compatible MP4/MOV reference video for recovery. Match camera mode, codec, frame rate, bit depth and audio, and learn what a reference can rebuild.",
        "label": "Choosing a compatible reference",
        "h1": "How to Choose a Reference Video for MP4 & MOV Repair",
        "lead": "A healthy reference can help some recovery methods rebuild a damaged container. The useful question is not simply whether two files are both MP4 or MOV, but how closely their camera, recording mode and media streams match.",
        "content": """<section class=\"article-callout\"><p><strong>Need a reference for a damaged MP4 or MOV?</strong> Use a healthy, unedited recording from the same camera and the same recording mode if you have one. Do not record a new clip onto the affected card just to create a reference. Preserve the damaged file and the storage it came from first.</p></section>\n\n<h2>What a reference video actually does</h2>\n<p>Some MP4/MOV recovery methods need information about how the original recording was encoded and organised. A healthy reference can provide clues about the camera's video and audio stream configuration, including codec parameters and track structure, when the damaged file's index is missing or unusable.</p>\n<p>A reference is <strong>not replacement footage</strong>. It cannot put missing scenes, frames or audio back into the damaged recording. If the camera stopped writing before the final part of a clip was saved, a reference cannot recreate that missing ending.</p>\n\n<section class=\"video-tutorial\" aria-labelledby=\"watch-reference-video\" style=\"margin:2rem 0;max-width:100%\">\n  <h2 id=\"watch-reference-video\">Watch: How to choose a reference video</h2>\n  <p>A 70-second overview explaining what a reference recording is, which camera settings matter, common mistakes to avoid, and what a reference can and cannot recover.</p>\n  <figure style=\"margin:1rem 0 0;max-width:100%\">\n    <video controls playsinline preload=\"metadata\" width=\"1920\" height=\"1080\" poster=\"https://revora-tech.vercel.app/assets/videos/revora-reference-video-thumbnail.jpg\" aria-label=\"How to Choose a Reference Video for MP4 and MOV Repair\" style=\"width:100%;max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;border-radius:12px;display:block;background:#0d1b2a\">\n      <source src=\"https://revora-tech.vercel.app/assets/videos/revora-reference-video.mp4\" type=\"video/mp4\" />\n      <track kind=\"captions\" src=\"https://revora-tech.vercel.app/assets/videos/revora-reference-video-captions.vtt\" srclang=\"en\" label=\"English\" default />\n      Your browser does not support HTML5 video playback. Use the transcript below instead.\n    </video>\n    <figcaption style=\"margin-top:0.5rem;font-size:0.9rem;opacity:0.85\">How to Choose a Reference Video for MP4 &amp; MOV Repair (1:10, English captions included). <a href="/reference-video/watch/">Open the dedicated video page</a>.</figcaption>\n  </figure>\n  <details style=\"margin-top:1rem;padding:0.9rem 1rem;border:1px solid rgba(13,27,42,0.16);border-radius:10px;max-width:100%\">\n    <summary style=\"cursor:pointer;font-weight:600\">Read full video transcript</summary>\n    <div style=\"margin-top:0.75rem;line-height:1.6\">\n      <p><strong>Scene 1 — Introduction:</strong> Sometimes, repairing a damaged video requires more than the damaged file itself. A compatible healthy recording can help identify the structure of the original video.</p>\n      <p><strong>Scene 2 — Find a healthy recording:</strong> A reference video is a separate, healthy recording that can help identify how a camera encoded and structured its footage. Ideally, use another recording made with the same camera and recording mode.</p>\n      <p><strong>Scene 3 — Match the important settings:</strong> Matching the camera model alone isn't always enough. Resolution, frame rate, codec profile, bit depth, HDR settings and audio configuration can all matter. The closer the recording conditions match, the more useful the reference may be.</p>\n      <p><strong>Scene 4 — Avoid common mistakes:</strong> Choose an untouched recording straight from the camera whenever possible. Avoid edited or converted reference clips. And don't record new footage onto a card containing important damaged recordings.</p>\n      <p><strong>Scene 5 — Set realistic expectations:</strong> A reference recording can help reconstruct missing structural information. It cannot recreate missing video frames or guarantee that every damaged recording can be recovered. The result still needs to be verified.</p>\n      <p><strong>Scene 6 — Closing:</strong> Understand your recording before attempting recovery. Explore Revora's video-recovery guides and documented testing.</p>\n    </div>\n  </details>\n</section>\n\n<h2>Choose the closest recording match</h2>\n<p>Start with a clip made by the <strong>same camera model</strong>. If possible, use the same physical camera, firmware and recording configuration. The model name alone is not enough: one camera may produce different stream structures when you change resolution, frame rate, codec, bit depth, HDR mode or audio settings.</p>\n<div class=\"record-table-wrap\"><table class=\"evidence-table\"><thead><tr><th>Setting to compare</th><th>What to match</th><th>Why it matters</th></tr></thead><tbody>\n<tr><td><strong>Camera and firmware</strong></td><td>Same model; same physical unit and firmware where practical.</td><td>Different models or firmware may use different encoding defaults or metadata layouts.</td></tr>\n<tr><td><strong>Resolution</strong></td><td>Exact frame dimensions, such as 1920×1080 or 3840×2160.</td><td>A matching extension does not imply matching video stream parameters.</td></tr>\n<tr><td><strong>Frame rate</strong></td><td>Exact rate and mode: for example 25, 29.97, 30, 50 or 59.94 fps; check whether the recording is variable-frame-rate.</td><td>Nominally similar settings can still describe different timing and stream configurations.</td></tr>\n<tr><td><strong>Video codec and profile</strong></td><td>H.264/AVC versus HEVC/H.265, plus profile and level where reported.</td><td>Different codecs and profiles are not interchangeable reference sources.</td></tr>\n<tr><td><strong>Bit depth and colour</strong></td><td>8-bit versus 10-bit, HDR/SDR, transfer characteristics and colour metadata where known.</td><td>HDR and high-bit-depth modes can produce materially different streams.</td></tr>\n<tr><td><strong>Audio</strong></td><td>Codec, sample rate, channel count and relevant camera audio options.</td><td>The donor may need to describe the audio track structure as well as the video.</td></tr>\n<tr><td><strong>Extra tracks</strong></td><td>Telemetry, timecode, metadata or other data tracks, if the camera records them.</td><td>Action cameras and specialist devices may store useful information beyond picture and sound.</td></tr>\n</tbody></table></div>\n<p>When you cannot match every setting, do not guess that the reference is compatible. Record the differences and treat the result as uncertain until a recovery tool can diagnose the match. A file ending in <code>.MP4</code> or <code>.MOV</code> is not enough.</p>\n\n<h2>How to find a suitable clip safely</h2>\n<ol>\n<li><strong>Look for an existing healthy recording first.</strong> Choose another clip already recorded with the same camera and mode. A clip from the same session or card may be useful if it was completed normally, but do not put the damaged card back into service to make one.</li>\n<li><strong>Use the original camera file.</strong> Prefer the untouched file copied directly from the camera or card. Avoid clips that have been edited, trimmed, stabilised, transcoded, exported from an editor or sent through a messaging service.</li>\n<li><strong>Check that it plays normally.</strong> The reference should open, seek and play through to its expected end, with the expected audio and other tracks present.</li>\n<li><strong>Keep it separate.</strong> Make a clearly labelled copy for the repair workflow. Do not rename it over the damaged file or overwrite either original.</li>\n<li><strong>Keep related media.</strong> Preserve the camera's folder structure and companion files. Some devices split recordings or create metadata, proxy or sidecar files; do not assume the main video is the only useful item.</li>\n</ol>\n<div class=\"article-callout\"><p><strong>No suitable reference already exists?</strong> Do not record onto the affected card. Check whether you have another card or an existing clip made with the same settings. If you cannot establish a close match, say so rather than choosing a random MP4/MOV file.</p></div>\n\n<h2>How close is close enough? What Revora's tests show</h2>\n<p>The current evidence illustrates why reference type must be reported, not hidden behind a simple “reference used” label.</p>\n<div class=\"record-table-wrap\"><table class=\"evidence-table\"><thead><tr><th>Tested recording</th><th>Reference actually used</th><th>What the test demonstrated</th></tr></thead><tbody>\n<tr><td><strong>Canon EOS 6D</strong><br>MOV · H.264 High · 1080p25 · PCM 48 kHz</td><td>A different healthy EOS 6D clip, <code>mvi_9113.mov</code>.</td><td>Three tracks rebuilt after controlled <code>moov</code> removal. Native FFmpeg full decode reported zero errors; browser WebCodecs sampled 10 frames and remained partially validated.</td></tr>\n<tr><td><strong>GoPro HERO5 Black</strong><br>MP4 · H.264 · 848×480 · 29.97 fps</td><td>An intact copy of the exact same original recording before damage.</td><td>Five tracks rebuilt and GPMF telemetry preserved byte-for-byte. Native video/audio decode passed; browser sample validation remained partial.</td></tr>\n<tr><td><strong>GoPro HERO6 Black</strong><br>MP4 · H.264 · 848×480 · 29.97 fps</td><td>An intact copy of the exact same original recording before damage.</td><td>Five tracks rebuilt and GPMF telemetry preserved byte-for-byte. Native video/audio decode passed; browser sample validation remained partial.</td></tr>\n<tr><td><strong>Apple iPhone 14</strong><br>MOV · HEVC Main 10 HDR HLG · 1080p30</td><td>An intact copy of the exact same original recording before damage.</td><td>Three tracks rebuilt and native FFmpeg decode passed. Browser verification was inconclusive because the test browser lacked an HEVC Main 10 decoder.</td></tr>\n</tbody></table></div>\n<p><strong>Important:</strong> the Canon test is the independent-reference example: its donor was a different recording from the same camera model. The GoPro and iPhone tests used <em>self-reference</em>—an intact copy of the same recording that was later damaged. Self-reference is a controlled test condition and does not prove that a separately recorded donor clip will work equally well.</p>\n<p>There were also no-reference attempts. The GoPro HERO5 and HERO6 profile selector chose incompatible resolution/frame-rate profiles, and the verifier blocked the outputs. The iPhone 14 no-reference selector chose an iPhone 12 Pro profile in a 99.9% tie and strict decoding reported errors. These are documented failures, not evidence that a reference is optional for those cases.</p>\n<p>Read the <a href=\"/recovery-evidence/#canon-independent\">Canon independent-reference record</a>, <a href=\"/recovery-evidence/#gopro\">GoPro records</a> and <a href=\"/recovery-evidence/#iphone\">iPhone 14 record</a>. The <a href=\"/compatibility/\">compatibility page</a> lists the exact tested modes and untested device categories.</p>\n\n<h2>Compare the two files with FFprobe</h2>\n<p>If FFprobe can parse the files, inspect the damaged copy and reference separately. Run these read-only commands against working copies:</p>\n<pre><code>ffprobe -v error -show_format -show_streams -of json \"damaged-copy.mov\"\nffprobe -v error -show_format -show_streams -of json \"healthy-reference.mov\"</code></pre>\n<p>Compare the reported container, video codec and profile, dimensions, frame rate, pixel format, bit depth and colour information, audio codec, sample rate, channel layout and any data tracks. FFprobe's <a href=\"https://ffmpeg.org/ffprobe.html\">official documentation</a> describes the format and stream inspection options.</p>\n<p>If the damaged file has a missing index, FFprobe may fail or return incomplete information. That does not automatically mean the encoded media is gone. Use the camera's known recording settings and a healthy reference to fill in context, but do not treat an assumed match as verified.</p>\n<p>These commands only inspect the files; they do not repair them or modify their contents.</p>

<h2>Make a side-by-side reference check</h2>
<p>For a quick comparison, run the following against the damaged working copy and the healthy donor separately. Replace the filenames with your own paths. The first command reports the first video stream's main encoding properties:</p>
<pre><code>ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,profile,level,width,height,pix_fmt,r_frame_rate,avg_frame_rate,color_space,color_transfer,color_primaries -of default=noprint_wrappers=1 "damaged-copy.mov"
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,profile,level,width,height,pix_fmt,r_frame_rate,avg_frame_rate,color_space,color_transfer,color_primaries -of default=noprint_wrappers=1 "healthy-reference.mov"</code></pre>
<p>Then compare the first audio stream, if present:</p>
<pre><code>ffprobe -v error -select_streams a:0 -show_entries stream=codec_name,sample_rate,channels,channel_layout -of default=noprint_wrappers=1 "damaged-copy.mov"
ffprobe -v error -select_streams a:0 -show_entries stream=codec_name,sample_rate,channels,channel_layout -of default=noprint_wrappers=1 "healthy-reference.mov"</code></pre>
<p>For the donor, look for agreement in codec/profile, dimensions, pixel format, frame-rate behaviour, colour/HDR fields and audio configuration. For example, <code>yuv420p</code> and <code>yuv420p10le</code> indicate different pixel formats; a 10-bit HDR recording should not be treated as equivalent to an 8-bit SDR clip just because both are HEVC. Compare both <code>r_frame_rate</code> and <code>avg_frame_rate</code>; variable-frame-rate material can make a single nominal frame-rate value misleading.</p>
<p><strong>Important limitations:</strong> if the damaged file's index is missing, FFprobe may not report its stream properties at all. In that case, use the camera's recorded settings, file provenance and other intact clips as clues—not as proof. These commands select only the first video or audio stream; use the earlier full <code>-show_streams</code> command to inspect all tracks, including telemetry or metadata. An absent audio stream is not automatically an error if the original recording was silent.</p>
<p>Use this small worksheet before choosing a donor:</p>
<div class="record-table-wrap"><table class="evidence-table"><thead><tr><th>Field</th><th>Damaged recording</th><th>Healthy donor</th><th>Decision</th></tr></thead><tbody>
<tr><td>Camera / firmware</td><td>Record from camera menu or file provenance</td><td>Record from donor's source</td><td>Same model is a starting point; same physical camera and firmware are preferable.</td></tr>
<tr><td>Video stream</td><td>Codec, profile, dimensions, pixel format</td><td>Compare the same fields</td><td>Prefer exact agreement; do not assume different profiles are interchangeable.</td></tr>
<tr><td>Timing</td><td>Frame-rate mode and reported rates</td><td>Compare both reported rates and camera mode</td><td>Investigate differences, especially variable-frame-rate or slow-motion modes.</td></tr>
<tr><td>Colour / HDR</td><td>Bit depth and colour fields, if readable</td><td>Compare bit depth, transfer and colour metadata</td><td>Do not pair HDR/10-bit footage with SDR/8-bit merely because the codec matches.</td></tr>
<tr><td>Audio and extra tracks</td><td>Codec, sample rate, channels, telemetry/timecode</td><td>Compare available tracks</td><td>Keep the original camera folder; a donor may need to match more than picture and sound.</td></tr>
</tbody></table></div>
<p>If a field cannot be read from the damaged file, mark it <em>unknown</em> rather than guessing. If important settings differ or cannot be established, do not describe the donor as compatible. A recovery tool should diagnose the match and reject a mismatch safely.</p>

<h2>How long should the reference be?</h2>\n<p>There is no universal minimum duration that guarantees a useful reference. The important point is that the clip is a normally completed, unedited example of the same recording mode and contains the relevant streams. Do not trim a longer camera-original file just to make it smaller unless the recovery workflow explicitly asks for that and you understand what metadata may be lost.</p>\n<p>A very short clip may not represent a camera mode that changes settings during recording, and some devices split footage into chapters or create companion files. Keep the original full clip and its associated files available.</p>\n\n<h2>What a reference cannot fix</h2>\n<ul>\n<li>It cannot recreate frames or audio that were never recorded, were overwritten or are missing from the damaged media payload.</li>\n<li>It cannot make unreadable sectors on a failing memory card readable.</li>\n<li>It cannot guarantee recovery just because the donor came from the same brand or has the same extension.</li>\n<li>It cannot prove the output is complete. The recovered file still needs playback and track verification.</li>\n</ul>\n\n<h2>Does every repair need a reference?</h2>\n<p>No. The need depends on the damage pattern and the recovery method. Some truncation/remux cases may be attempted without a donor. Reconstructing a missing movie index can require a compatible reference because the damaged file may no longer contain enough information to describe its tracks. A tool should identify that requirement before attempting the operation and reject a mismatched reference rather than silently forcing a profile.</p>\n<p>Revora's browser-based repair workflow can attempt supported MP4/MOV recovery operations, including reference-assisted reconstruction when required. The test results described above come from controlled damaged copies and document specific methods and verification outcomes. They do not guarantee recovery of naturally corrupted customer recordings or untested recording modes.</p>\n\n<h2>Quick checklist before you provide a reference</h2>\n<ul>\n<li>It is from the same camera model, ideally the same physical camera and firmware.</li>\n<li>Resolution, frame rate and recording mode match as closely as possible.</li>\n<li>Codec/profile, bit depth and HDR/colour mode match.</li>\n<li>Audio configuration and relevant data tracks match.</li>\n<li>It is a complete, healthy, original camera file—not an edited or converted export.</li>\n<li>The damaged original and reference are preserved separately.</li>\n<li>You understand that the reference cannot restore missing picture or sound data.</li>\n</ul>\n<p>If the recording was interrupted, first follow the preservation steps in <a href=\"/recover-interrupted-recording/\">the interrupted-recording guide</a>. For the exact recovery conditions and failures behind these examples, consult the <a href=\"/recovery-evidence/\">recovery evidence library</a>.</p>\n\n<h2>Technical references</h2>\n<ul>\n<li><a href=\"https://developer.apple.com/documentation/quicktime-file-format/movie_atoms\">Apple QuickTime File Format: Movie atoms</a> — background on movie and track metadata.</li>\n<li><a href=\"https://ffmpeg.org/ffprobe.html\">FFmpeg FFprobe documentation</a> — inspecting container and stream properties.</li>\n<li><a href=\"https://www.loc.gov/preservation/digital/formats/fdd/fdd000052.shtml\">Library of Congress: QuickTime File Format</a> — format description and preservation context.</li>\n</ul>\n<p>These references explain file formats and inspection tools. They are not endorsements of Revora and do not independently validate any recovery result.</p>""",
    },
    "/how-it-works/": {
        "title": "How Revora MP4 & MOV Video Repair Works | Revora",
        "description": "See how Revora diagnoses damaged MP4 and MOV recordings, selects a supported recovery method, uses a reference when required and verifies the exported result.",
        "label": "Recovery workflow",
        "h1": "How Revora's MP4 and MOV repair workflow works",
        "lead": "See how the workflow distinguishes container diagnosis, reference requirements, bounded recovery attempts and output verification.",
        "content": """<div class="article-callout"><p><strong>Current product:</strong> Revora is a working browser-based MP4/MOV video repair tool. Select a damaged recording, review its diagnosis and any reference requirement, run a supported recovery attempt, then verify and export the result. The steps below explain the workflow and its validation standards.</p></div>
<h2>1. Inspect the recording</h2><p>The first step is to check whether the uploaded file is a supported video container and inspect the structure that remains. A diagnosis should distinguish a healthy file, a potentially repairable structure, a case that may need a reference clip and a case where no safe recovery method is available.</p>
<h2>2. Explain the recovery requirements</h2><p>Before a repair attempt, the tool should explain the likely issue, the proposed method and whether a compatible healthy reference recording is needed. The goal is to help people understand what will happen rather than presenting every damaged file as recoverable.</p>
<h2>3. Attempt a bounded repair</h2><p>When a supported recovery method is available, the application should work on a separate copy and preserve the original. It should provide clear failure handling for unsupported inputs, incompatible references, timeouts and interrupted jobs.</p>
<h2>4. Verify the result</h2><p>A successful command is not enough to prove that a recording is fully recovered. The output should be inspected for container and track information and checked for decodable media. Any remaining errors, missing tracks or uncertainty should be reflected in the result label.</p>
<h2>5. Explain limitations and next steps</h2><p>Some damage cannot be repaired by reconstructing container metadata. If essential encoded data is absent or corrupted, a tool should say so plainly. Results should distinguish full validation, partial validation and inconclusive verification.</p>
<div class="article-callout"><p><strong>Our standard:</strong> preserve the source, attempt only a supported operation, verify the output independently and describe uncertainty clearly.</p></div>
<h2>What can Revora recover?</h2><p>Revora focuses on MP4 and MOV files and on the specific recovery methods documented in the compatibility and evidence pages. Some truncation cases may be recoverable without a reference; missing movie metadata may require a close reference recording. Unsupported codecs, unreadable storage, overwritten data and media that was never recorded remain outside what software reconstruction can restore.</p>""",
    },
    "/compatibility/": {
        "title": "MP4 & MOV Repair Compatibility | Revora",
        "description": "See exact Canon, GoPro and iPhone recording tests, reference types, recovery outcomes, verification limits and camera formats not yet validated.",
        "label": "Tested devices, formats and limits",
        "h1": "Which cameras and video formats has Revora tested?",
        "lead": "See the exact Canon, GoPro and iPhone recording configurations tested so far, how each damaged copy was reconstructed, which reference was used and where verification remains incomplete.",
        "content": """<h2>Initial format focus</h2><p>The current project baseline targets MP4 and MOV container repair. This should not be interpreted as a promise that every MP4 or MOV file — or every device that creates them — can be recovered.</p>
<table class="status-table"><thead><tr><th>Area</th><th>Current evidence status</th></tr></thead><tbody><tr><td>MP4 / MOV containers</td><td>Initial target formats; individual repair cases require validation.</td></tr><tr><td>Other containers</td><td>Not confirmed for the first release.</td></tr><tr><td>Specific camera models</td><td>No model-level guarantee is published in the current public evidence.</td></tr><tr><td>Damage patterns</td><td>Must be tested separately; successful truncation repair does not prove missing-index recovery.</td></tr></tbody></table>
<h2>Why the camera model is not the whole story</h2><p>The same camera can create different media streams depending on resolution, frame rate, codec, bit depth, HDR mode, audio settings and firmware. Two files can both end in <code>.MP4</code> while having different internal structures.</p>
<h2>What compatibility evidence should include</h2><p>A useful compatibility claim should identify the actual device and recording mode, the original file type, the damage introduced or observed, whether a reference was used, the repair result and how the output was independently checked. Synthetic test files are useful for controlled testing but should not be described as proof of real-camera compatibility.</p>
<h2>Unsupported and unverified cases</h2><p>Zero-byte files, deleted-file recovery, physically damaged storage and missing encoded media are different problems from rebuilding a damaged MP4/MOV index. They should not be implied to be supported unless separately implemented and validated.</p>
<div class="article-callout"><p><strong>We will publish compatibility by tested scenario, not by marketing category.</strong> A brand name alone is not evidence that every model or recording mode works.</p></div>
<h2>Compatibility updates</h2><p>The public compatibility matrix will expand only when exact test evidence is available. Current device-specific test records are listed in the <a href="/recovery-evidence/">recovery evidence library</a>.</p>""",
    },
    "/about/": {
        "title": "About Revora: Free Online MP4 & MOV Video Repair",
        "description": "Learn about Revora's free browser-based MP4/MOV video repair tool, its recovery methods, controlled tests and transparent limitations.",
        "label": "Why Revora is being built",
        "h1": "Video recovery should be clear, not mysterious.",
        "lead": "Revora is built around a simple idea: people with damaged footage deserve an honest explanation of what may be wrong, what can be attempted and what the result actually proves.",
        "content": """<h2>A focused utility</h2><p>When an important recording will not open, people often have little information beyond an error message. Revora provides a browser-based MP4/MOV video repair workflow with diagnosis, supported recovery attempts, output verification and export.</p>
<h2>Useful outcomes over impressive promises</h2><p>Not every damaged recording can be recovered. A missing container index may sometimes be rebuilt when the media data remains intact; missing or overwritten footage cannot be recreated simply by changing the container. The product should explain that difference clearly.</p>
<h2>Evidence before broad claims</h2><p>Device and damage-pattern support should be based on reproducible tests. We aim to describe the exact conditions tested, whether a healthy reference was required and how a repaired output was validated.</p>
<h2>Where the project stands</h2><p>The browser-based repair workflow is available to visitors. It diagnoses supported MP4/MOV damage patterns, attempts an appropriate recovery method and checks the resulting output. Published evidence records show the exact test inputs, reference conditions and validation limits.</p>""",
    },
    "/privacy/": {
        "title": "Privacy Information — Revora Video Repair",
        "description": "Privacy information for Revora's browser-based MP4/MOV repair workflow, including browser-managed job data and website hosting requests.",
        "label": "Privacy information",
        "h1": "Privacy at Revora",
        "lead": "This notice explains the browser-based repair workflow, temporary browser-managed job data and ordinary website hosting requests.",
        "content": """<div class="preview-notice"><strong>Current scope:</strong> Revora provides a browser-based MP4/MOV repair workflow. Video processing uses the browser recovery engine and browser-managed job storage. The website also makes hosting requests to deliver the application and its assets.</div>
<h2>Information handled by the website</h2><p>The public site is delivered as static HTML, CSS, JavaScript and image assets. The site source does not include user accounts, advertising tags or a third-party analytics product. Visiting the website sends ordinary requests to the hosting platform so it can deliver pages and assets. The hosting provider may process technical request and security information as part of operating the service; see <a href="https://vercel.com/legal/privacy-policy">Vercel's privacy policy</a> for its practices.</p>
<h2>How the repair workflow handles a selected file</h2><p>The browser application imports the selected recording into a recovery job and uses browser-managed storage to keep input, working data and output separate. The repair process runs in the browser. Temporary job data may remain in browser-managed storage while a job is active; the application performs cleanup as part of job completion or cancellation. Users should keep their own untouched copy of important footage and export any recovered output they want to retain.</p>
<h2>Network and hosting requests</h2><p>Revora's media-processing workflow runs in the browser, but the website must still request its pages, scripts, styles and application assets from its hosting provider. This notice does not claim that the entire website makes no network requests. Hosting providers may process technical request and security information; see <a href="https://vercel.com/legal/privacy-policy">Vercel's privacy policy</a> for its practices. Review this notice alongside the deployed application's actual network behaviour.</p>
<h2>Analytics, advertising and cookies</h2><p>The public website source does not add an advertising tag or third-party analytics script. This notice does not make claims about technical storage that may be used by the hosting platform or the visitor's browser.</p>
<h2>Questions and corrections</h2><p>For a website-content or privacy-notice correction, use the <a href="https://github.com/shaunaukb29/video_money/issues">public project issue tracker</a>. Do not include private recordings, passwords or other sensitive information in a public issue.</p>
<p><strong>Last reviewed:</strong> 22 December 2026. This is a current website notice, not the final privacy policy for the full repair application.</p>""",
    },
    "/terms/": {
        "title": "Terms of Use — Revora Video Repair",
        "description": "Terms information for Revora's free browser-based MP4/MOV video repair tool and its documented recovery limitations.",
        "label": "Service terms",
        "h1": "Terms of use",
        "lead": "These terms describe use of Revora's browser-based MP4/MOV repair tool, the website and the limits of automated recovery.",
        "content": """<div class="preview-notice"><strong>Current scope:</strong> Revora provides a free browser-based MP4/MOV repair tool. It attempts supported recovery operations and reports verification results, but cannot guarantee recovery of every damaged recording.</div>
<h2>Using the website and repair tool</h2><p>You may use the guides and browser-based repair workflow for supported MP4/MOV recovery attempts. Keep an untouched copy of important footage. Review the diagnosis, any reference-video requirements and the verification status before relying on an exported result. Automated recovery is not a substitute for specialist data recovery where storage is physically failing or the footage is especially valuable.</p>
<h2>No recovery guarantee</h2><p>A file that contains expected container boxes may still fail to play or decode. A missing <code>moov</code> box does not prove that the underlying media samples are intact or recoverable. The guides and test records describe specific conditions and do not guarantee a result for any other file.</p>
<h2>Preserve important recordings</h2><p>Keep an untouched copy of important source media. Do not overwrite the original recording or the affected storage device while investigating a problem. You are responsible for ensuring that you have the rights to any file you inspect.</p>
<h2>Recovery limitations</h2><p>Recovery depends on the damage pattern and the data that remains readable. A reference recording may be required for some structural reconstruction methods. Software cannot recreate frames or audio that were never recorded, overwritten or lost from unreadable storage. Compatibility varies by codec, recording mode, browser and device resources; consult the <a href="/compatibility/">compatibility page</a> and <a href="/recovery-evidence/">test evidence</a>.</p>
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
    "description": "Free online MP4 and MOV video repair for corrupted or damaged recordings. Diagnose missing moov metadata, interrupted recordings and other file problems with Revora.",
    "label": "Free online MP4 and MOV video repair",
    "h1": "Free online MP4 & MOV video repair.",
    "lead": "Diagnose a damaged MP4 or MOV in your browser, attempt a supported recovery method, verify the output and export it. Repair processing runs locally; the video is not uploaded to a remote server for repair. No account or payment is required, while practical limits depend on your browser, device, format support and the media data that remains.",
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

PAGES["/reference-video/watch/"] = {
    "title": "Video Repair Reference Guide: Match a Healthy Clip | Revora",
    "description": "Watch Revora’s 70-second guide to matching camera, resolution, frame rate, codec, HDR and audio settings in a healthy reference clip for MP4/MOV repair.",
    "label": "Reference video tutorial",
    "type": "video-watch",
    "h1": "Watch the MP4 & MOV Video Repair Reference Guide",
    "lead": "Watch a 70-second walkthrough of how to choose a healthy reference clip for MP4/MOV repair, which recording settings need to match and what a reference cannot restore.",
    "content": r"""<section class="video-tutorial" aria-labelledby="watch-reference-video" style="margin:0 auto 2rem;max-width:960px">
  <h2 id="watch-reference-video">Watch the 70-second guide</h2>
  <figure style="margin:1rem 0 0;max-width:100%">
    <video controls playsinline preload="metadata" width="1920" height="1080" poster="https://revora-tech.vercel.app/assets/videos/revora-reference-video-thumbnail.jpg" aria-label="How to Choose a Reference Video for MP4 and MOV Repair" style="width:100%;max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;border-radius:12px;display:block;background:#0d1b2a">
      <source src="https://revora-tech.vercel.app/assets/videos/revora-reference-video.mp4" type="video/mp4" />
      <track kind="captions" src="https://revora-tech.vercel.app/assets/videos/revora-reference-video-captions.vtt" srclang="en" label="English" default />
      Your browser does not support HTML5 video playback. Use the transcript below instead.
    </video>
    <figcaption style="margin-top:0.5rem;font-size:0.9rem;opacity:0.85">70 seconds · 1080p · English captions available.</figcaption>
  </figure>
  <p>This tutorial explains how a healthy reference recording can help identify the structure of a damaged MP4 or MOV. It covers camera and recording-mode matching, safe handling of the original media, common reference mistakes and the limits of reconstruction.</p>
</section>
<section class="article-callout" aria-label="Video chapters">
  <h2>What the video covers</h2>
  <ol>
    <li><strong>00:00</strong> — What a reference video is.</li>
    <li><strong>00:10</strong> — Finding a healthy recording.</li>
    <li><strong>00:22</strong> — Matching camera and recording settings.</li>
    <li><strong>00:38</strong> — Mistakes to avoid.</li>
    <li><strong>00:50</strong> — What a reference can and cannot recover.</li>
    <li><strong>01:02</strong> — Safe next steps.</li>
  </ol>
</section>
<details style="margin-top:1rem;padding:0.9rem 1rem;border:1px solid rgba(13,27,42,0.16);border-radius:10px">
  <summary style="cursor:pointer;font-weight:600">Read the full video transcript</summary>
  <div style="margin-top:0.75rem;line-height:1.6">
    <p><strong>00:00 — Introduction:</strong> Sometimes, repairing a damaged video requires more than the damaged file itself. A compatible healthy recording can help identify the structure of the original video.</p>
    <p><strong>00:10 — Find a healthy recording:</strong> A reference video is a separate, healthy recording that can help identify how a camera encoded and structured its footage. Ideally, use another recording made with the same camera and recording mode.</p>
    <p><strong>00:22 — Match the important settings:</strong> Matching the camera model alone isn't always enough. Resolution, frame rate, codec profile, bit depth, HDR settings and audio configuration can all matter. The closer the recording conditions match, the more useful the reference may be.</p>
    <p><strong>00:38 — Avoid common mistakes:</strong> Choose an untouched recording straight from the camera whenever possible. Avoid edited or converted reference clips. And don't record new footage onto a card containing important damaged recordings.</p>
    <p><strong>00:50 — Set realistic expectations:</strong> A reference recording can help reconstruct missing structural information. It cannot recreate missing video frames or guarantee that every damaged recording can be recovered. The result still needs to be verified.</p>
    <p><strong>01:02 — Closing:</strong> Understand your recording before attempting recovery. Explore Revora's video-recovery guides and documented testing.</p>
  </div>
</details>
<p><a href="/reference-video/">Read the full guide to choosing a compatible reference video</a> for detailed matching advice, FFprobe commands and Revora’s documented test evidence.</p>""",
}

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


PAGES["/reference-video/"]["content"] += r"""
<h2>Technical references</h2><ul><li><a href="https://developer.apple.com/documentation/quicktime-file-format/movie_atoms">Apple QuickTime File Format documentation</a> — describes movie atoms and track/sample metadata.</li><li><a href="https://ffmpeg.org/ffprobe.html">FFmpeg FFprobe documentation</a> — inspect file formats, streams and media parameters.</li></ul>
"""

PAGES["/how-it-works/"]["title"] = "How Revora's Online MP4 & MOV Video Repair Works | Revora"
PAGES["/how-it-works/"]["description"] = "See how Revora repairs MP4/MOV in your browser: diagnose the damage, choose a supported method, use a reference when needed, then verify and export."
PAGES["/how-it-works/"]["h1"] = "How Revora's Browser-Based MP4 and MOV Repair Works"
PAGES["/how-it-works/"]["lead"] = "Follow the browser-based workflow from file diagnosis and recovery-method selection to independent checks, result labels and export."
PAGES["/how-it-works/"]["content"] = (ROOT / "how-it-works.html").read_text(encoding="utf-8")
PAGES["/compatibility/"]["title"] = "MP4 & MOV Repair Compatibility: Tested Cameras | Revora"
PAGES["/compatibility/"]["description"] = "Check Revora’s tested MP4/MOV camera samples, exact damage scenarios, reference types and verification results, plus formats and devices not yet validated."
PAGES["/compatibility/"]["h1"] = "MP4 and MOV Compatibility: The Camera Tests Revora Has Published"
PAGES["/compatibility/"]["lead"] = "Review exact camera samples, recording settings, damage scenarios, reference conditions and verification results. A model name alone is not a compatibility guarantee."
PAGES["/compatibility/"]["content"] = (ROOT / "compatibility.html").read_text(encoding="utf-8")
PAGES["/about/"]["title"] = "About Revora: Free Browser-Based MP4 & MOV Repair | Revora"
PAGES["/about/"]["description"] = "Learn who maintains Revora, how its free browser-based MP4/MOV repair workflow works, what has been tested and how recovery claims are checked and corrected."
PAGES["/about/"]["h1"] = "About Revora's Free Browser-Based Video Repair Project"
PAGES["/about/"]["lead"] = "Learn who maintains Revora, why the project focuses on MP4/MOV recovery, how its controlled tests are documented and how to question or correct a claim."
PAGES["/about/"]["content"] = (ROOT / "about.html").read_text(encoding="utf-8")

PAGES["/recovery-evidence/"] = {
    "title": "MP4 & MOV Video Repair Test Results & Evidence | Revora",
    "description": "Review controlled MP4/MOV recovery tests for Canon, GoPro and iPhone, including damage methods, reference conditions, hashes, decode checks and failed cases.",
    "label": "Public recovery evidence",
    "h1": "MP4 and MOV Recovery Test Results",
    "lead": "Inspect the exact camera-origin samples, controlled damage, recovery methods, reference types, output hashes and verification outcomes. Successful, failed, partial and inconclusive cases remain visible.",
    "content": (ROOT / "recovery-evidence.html").read_text(encoding="utf-8"),
}


# Situation-led entry points: short triage, not repeated keyword copy.
PAGES["/recover-interrupted-recording/"]["content"] = r"""<section class="article-callout" aria-label="Choose a safe next step">
<p><strong>What are you seeing now?</strong></p>
<ul>
<li><strong>The file exists but will not open:</strong> preserve it and inspect a separate copy. A missing or unfinished container index is one possibility; the file may also be truncated.</li>
<li><strong>The video plays but stops early:</strong> the ending may never have been written. A container repair can sometimes make the saved portion readable, but it cannot recreate missing frames or audio.</li>
<li><strong>The card disconnects or copying reports read errors:</strong> stop repeated attempts. This may be a storage problem, not a video-container problem.</li>
</ul>
<p>For a damaged MP4 or MOV, use Revora’s <a href="/#repair-workspace">browser-based repair tool</a> to diagnose the file and attempt an available recovery method. If the symptom is specifically <a href="/moov-atom-not-found/">“moov atom not found”</a>, see the dedicated guide to understand why a reference recording may be needed.</p>
</section>""" + PAGES["/recover-interrupted-recording/"]["content"]
PAGES["/reference-video/"]["content"] = r"""<section class="article-callout" aria-label="Reference video decision guide">
<p><strong>Before choosing a reference, check three things:</strong></p>
<ul>
<li><strong>Same camera is a starting point, not a match guarantee.</strong> Match the recording mode too: resolution, frame rate, codec/profile, bit depth or HDR, audio settings and any extra data tracks.</li>
<li><strong>Use a clip that was recorded normally.</strong> Avoid edited, trimmed, transcoded or exported copies where possible; those operations can change the stream structure.</li>
<li><strong>Do not create the reference on the affected card.</strong> Use an existing healthy recording or another safe storage device. Keep the damaged original untouched.</li>
</ul>
<p>A reference can help a supported method reconstruct stream and track structure. It cannot replace missing scenes or prove that the damaged media is intact. See <a href="/recovery-evidence/#canon-independent">the Canon independent-reference test</a> and <a href="/recovery-evidence/#gopro">the GoPro tests</a> for why reference conditions matter.</p>
</section>""" + PAGES["/reference-video/"]["content"]
PAGES["/compatibility/"]["content"] = r"""<section class="article-callout" aria-label="How to interpret compatibility">
<p><strong>Looking for your camera model?</strong> Use the matrix below as a record of specific tests, not a universal supported-device list.</p>
<ul>
<li><strong>Your exact model and recording mode are listed:</strong> check that the damage type and reference condition also match your file.</li>
<li><strong>Your model is listed, but your settings differ:</strong> treat the result as related evidence, not confirmation. Different modes can produce different streams and metadata.</li>
<li><strong>Your model is not listed:</strong> that means Revora has not established a model-specific result here. It does not prove the file is unrecoverable.</li>
</ul>
<p>Start with the <a href="/recovery-evidence/">underlying test records</a> for inputs, methods and verification details. Revora can attempt supported MP4/MOV recovery, but a device name alone does not establish compatibility; the damage type and recording settings matter too.</p>
</section>""" + PAGES["/compatibility/"]["content"]


# The homepage fragment is the source of truth for its complete, search-intent-led content.
PAGES["/"]["title"] = "Free Online MP4 & MOV Video Repair Tool | Revora"
PAGES["/"]["description"] = "Diagnose an MP4 or MOV video that will not play. Inspect its structure first, attempt a supported recovery and review verification before export."
PAGES["/"]["h1"] = "Video won’t play? Diagnose the MP4 or MOV first."
PAGES["/"]["content"] = (ROOT / "homepage.html").read_text(encoding="utf-8")
PAGE_REVIEWED_DATES["/"] = "2027-01-01"
PAGE_REVIEWED_DATES["/compatibility/"] = "2027-01-01"

# Device-specific landing pages must be backed by the exact recovery evidence published on the site.
PAGES["/gopro-video-repair/"] = {
    "title": "GoPro Video Repair: Fix a Corrupted MP4 | Revora",
    "description": "GoPro video won't play? Try GoPro's built-in file repair first, protect the MP4 and review Revora's tested HERO5/HERO6 recovery limits.",
    "label": "GoPro MP4 recovery guide",
    "h1": "GoPro video won't play? Check these steps before repair.",
    "lead": "A GoPro recording that will not open may be unfinished, truncated, missing MP4 metadata or affected by a storage problem. Start with the camera's own file-repair process, preserve the original and identify the actual failure. Revora is free and processes selected media locally in your browser, and accepts MP4/MOV recordings from different device sources. The published HERO5 Black and HERO6 Black cases below are specific test examples, not a device whitelist.",
    "content": r"""<section class="article-callout" aria-label="Important GoPro compatibility limit">
<p><strong>Format scope is broader than the published device tests:</strong> Revora’s repair workflow is intended for MP4 and MOV recordings from different devices. GoPro owners can submit MP4/MOV files for diagnosis and a supported recovery attempt; they do not need a HERO5 or HERO6. The published evidence below documents two specific controlled missing-index tests at 848×480, 29.97 fps, H.264. Both used an intact copy of the same original recording as the reference and browser validation was partial. These records are examples of tested outcomes, not a whitelist of supported camera models or a guarantee that every damage type can be reversed.</p>
<p><a href="/compatibility/">See the complete compatibility evidence</a> before treating a camera name as a support guarantee.</p>
</section>

<section class="article-callout" aria-label="First steps for a damaged GoPro recording">
<p><strong>If your GoPro just stopped recording:</strong> if the camera displays its own file-repair icon or “REPAIRING FILE” message, let that built-in process finish and follow the instructions for your model. Do not remove the card or interrupt the camera while it is repairing the file.</p>
<ul>
<li>After the camera finishes, copy the affected recording and related files to another storage device if they can be read reliably.</li>
<li>Keep the original microSD card and an untouched copy of every source file. Test only a separate working copy.</li>
<li>If the card disconnects, reports read errors or causes repeated I/O failures, stop repeated attempts and do not format it just to clear the warning.</li>
</ul>
<p>GoPro documents its on-camera file-repair indicator for recordings that were not properly saved. See <a href="https://community.gopro.com/s/article/The-File-Repair-Icon-is-Displayed-on-the-Camera?language=en_US" target="_blank" rel="noopener noreferrer">GoPro's file-repair instructions</a>.</p>
</section>

<h2>Why a GoPro MP4 might not open</h2>
<p>“Corrupted GoPro video” can describe several different problems. The correct next step depends on which one occurred; a repair tool cannot infer the exact cause from the camera brand or the <code>.MP4</code> extension alone.</p>
<div class="record-table-wrap"><table class="evidence-table"><thead><tr><th>What you notice</th><th>What it may indicate</th><th>What to do first</th></tr></thead><tbody>
<tr><td>The camera stopped abruptly and shows a repair message.</td><td>The last recording may not have been finalised correctly.</td><td>Let the camera's built-in file-repair process complete, following its model-specific instructions.</td></tr>
<tr><td>The MP4 exists but a player says it cannot open the file or reports a missing movie index.</td><td>The MP4 container metadata may be missing, incomplete or unreadable. Encoded media may or may not remain intact.</td><td>Preserve the original and inspect a separate copy. Read the <a href="/moov-atom-not-found/">moov atom guide</a> if that is the reported error.</td></tr>
<tr><td>The video plays but ends before the expected point.</td><td>The recording may be truncated, or later media data may be missing or damaged.</td><td>Keep all chapter files and compare the expected recording with the files that were actually saved.</td></tr>
<tr><td>Copying the MP4 causes read errors or the card repeatedly disconnects.</td><td>The storage or card-reader path may be unreliable; this is not simply a container-index problem.</td><td>Stop repeated reads and protect the card. A browser-based container repair cannot fix failing physical media.</td></tr>
</tbody></table></div>

<h2>Check GoPro's own file-repair process first</h2>
<p>GoPro cameras include an on-camera file-repair feature for certain recordings that were interrupted or not saved properly. Depending on the model and situation, the camera may show a file-repair icon or a “REPAIRING FILE” message. Allow the on-camera process to finish and follow the instructions for that camera.</p>
<p>This built-in step is different from using a separate desktop or browser repair utility. If the camera reports that its repair failed, or the file still will not open afterwards, preserve the original and continue with read-only checks on a copy. Do not assume that a completed camera message proves every frame or track is intact; play and verify the resulting clip.</p>
<p>GoPro's support article explains the <a href="https://community.gopro.com/s/article/The-File-Repair-Icon-is-Displayed-on-the-Camera?language=en_US" target="_blank" rel="noopener noreferrer">file-repair icon and camera recovery steps</a>. Exact controls can vary by camera generation, so use the manual for your model.</p>

<h2>Understand GoPro chaptered recordings</h2>
<p>GoPro cameras can split longer recordings into multiple file chapters. This is intentional camera behaviour, not automatically a sign of corruption. GoPro explains that chaptering helps limit the portion of a recording affected if a jolt or crash damages one file. The exact chapter behaviour depends on the camera model.</p>
<p>When one segment is unreadable, check the other files from the same recording session before concluding that the entire capture is lost. Preserve the complete folder and all chapter files. Do not rename, merge, trim or convert the only copies before you have backed them up.</p>
<p>See <a href="https://community.gopro.com/s/article/GoPro-Camera-File-Chaptering-Information?language=en_US" target="_blank" rel="noopener noreferrer">GoPro's camera file-chaptering information</a> for model-specific details. Revora's published recovery tests do not validate multi-chapter reconstruction or every companion-file workflow.</p>

<h2>What Revora has actually tested with GoPro files</h2>
<p>The published tests use GoPro-origin sample recordings from the <a href="https://github.com/gopro/gpmf-parser/tree/main/samples" target="_blank" rel="noopener noreferrer">GoPro GPMF parser sample repository</a>. The damaged inputs were disposable copies created by deliberately removing the trailing <code>moov</code> atom. These are controlled development tests, not naturally corrupted files recovered from a user's camera.</p>
<div class="record-table-wrap"><table class="evidence-table"><thead><tr><th>Test</th><th>Source configuration</th><th>Reference condition</th><th>Observed result</th></tr></thead><tbody>
<tr><td><strong>GoPro HERO5 Black</strong></td><td>MP4 · H.264 · 848×480 · 29.97 fps · AAC audio plus three data tracks</td><td>An intact copy of the same original recording, before damage was introduced.</td><td>Five tracks were rebuilt. The 164,664-byte GPMF telemetry payload was byte-identical to the original. Native video/audio decoding reported no errors; browser WebCodecs sampled 12 frames. Overall browser validation remained partial.</td></tr>
<tr><td><strong>GoPro HERO6 Black</strong></td><td>MP4 · H.264 · 848×480 · 29.97 fps · AAC audio plus three data tracks</td><td>An intact copy of the same original recording, before damage was introduced.</td><td>Five tracks were rebuilt. The 108,868-byte GPMF telemetry payload was byte-identical to the original. Native video/audio decoding reported no errors; browser WebCodecs sampled 12 frames. Overall browser validation remained partial.</td></tr>
</tbody></table></div>
<p><strong>How to interpret this evidence:</strong> MP4/MOV is the product’s input-format scope; the HERO5/HERO6 entries are published examples of specific GoPro recovery tests, not an exhaustive device list. These self-reference tests do not establish that a separately recorded donor clip will work for the same GoPro model. They also do not prove that every 4K, high-frame-rate, HEVC, 360-degree, multi-chapter or later-generation recording will recover successfully. The test environment sampled selected frames in the browser; it did not perform full-file visual verification. Each recovery outcome still depends on the actual structure and surviving media data in the file.</p>
<p>The no-reference profile-selection attempts also did not produce a successful recovery: the selected profiles did not match the source's 848×480, 29.97 fps configuration, so the verifier blocked the incompatible outputs. That is a safe rejection, not evidence of no-reference GoPro repair.</p>
<p>Read the <a href="/recovery-evidence/#gopro">HERO5 and HERO6 recovery records</a> for test provenance, track details and the rejected attempts. The <a href="/compatibility/">compatibility matrix</a> distinguishes recovery outcome from browser-verification status.</p>

<h2>How to prepare a GoPro file for diagnosis</h2>
<ol>
<li><strong>Finish any camera recovery prompt.</strong> Do not interrupt an in-camera repair that is already running.</li>
<li><strong>Preserve the recording session.</strong> Copy the affected full-resolution MP4, neighbouring chapter files and related companion files if they are readable. Keep the card structure intact in your backup.</li>
<li><strong>Work from a copy.</strong> Do not overwrite, rename, trim or re-export the original while investigating. If the card is unstable, stop and seek specialist storage help rather than repeatedly reading it.</li>
<li><strong>Record the camera details.</strong> Note the exact GoPro model, firmware if known, resolution, frame rate, codec or recording mode, approximate clip duration and what happened before the file failed.</li>
<li><strong>Identify the error.</strong> Record the exact message from the player, editor or camera. “Cannot play”, “moov atom not found”, a zero-duration display and read errors do not all mean the same thing.</li>
<li><strong>Use a reference carefully.</strong> Some structural recovery methods require a healthy reference file with closely matching camera settings. Revora's GoPro sample tests used an intact copy of the same source recording, not a separately recorded donor clip. Do not assume a different clip is validated by those tests. Read <a href="/reference-video/">how reference-video matching works</a>.</li>
</ol>

<h2>Try a free local MP4 diagnosis</h2>
<p>Revora's browser workflow can inspect a selected MP4 or MOV and attempt supported structural recovery. Processing runs locally in the browser; the selected video is not uploaded to a remote repair server for the repair operation. The website still makes normal network requests to deliver its pages and application files.</p>
<p>Use an untouched copy of the source recording. Review the diagnosis and any reference requirement before starting recovery. A file being created is not proof that the whole GoPro clip, every media track or every telemetry item has been restored. Check playback, duration, seeking and audio before relying on an export.</p>
<p><a class="button button--dark" href="/#repair-workspace">Diagnose a GoPro MP4 with Revora</a></p>
<p>Revora is free to use and is designed for MP4/MOV recordings from different device sources. It does not promise that every damaged file can be recovered; the published GoPro evidence applies to the exact HERO5/HERO6 sample files and test conditions described above.</p>

<h2>When software repair is not the right next step</h2>
<ul>
<li><strong>The card has physical or read errors:</strong> stop repeated attempts. A container repair tool cannot restore bytes that the storage device cannot supply.</li>
<li><strong>The clip is shorter than the event:</strong> a recovered container cannot recreate frames or sound that were never written.</li>
<li><strong>The file uses an unsupported container or codec:</strong> changing its extension does not convert the internal media structure.</li>
<li><strong>The footage is important for legal, insurance or safety purposes:</strong> preserve the original card and all copies. Do not rely on one repaired export as the only record; consider a qualified data-recovery specialist when storage integrity is in doubt.</li>
</ul>

<h2>GoPro video repair questions</h2>
<h3>Can I use Revora with MP4 or MOV footage from any GoPro model?</h3>
<p>GoPro owners can use Revora’s MP4/MOV diagnosis and supported recovery workflow; the file does not need to come from a HERO5 or HERO6. The published HERO5/HERO6 entries are specific controlled test examples, not a device whitelist or a guarantee that every GoPro file will recover. Outcomes depend on the file’s structure, damage pattern and media data that remains. See the <a href="/compatibility/">published compatibility evidence</a>.</p>
<h3>Should I let the GoPro repair the file itself first?</h3>
<p>Yes. If the camera displays its file-repair icon or “REPAIRING FILE” message, let that built-in process complete and follow the instructions for your exact model. Do not remove the card or interrupt the camera while it is working. GoPro's <a href="https://community.gopro.com/s/article/The-File-Repair-Icon-is-Displayed-on-the-Camera?language=en_US" target="_blank" rel="noopener noreferrer">file-repair support article</a> explains the indicator.</p>
<h3>My GoPro recording is split into several files. Is that corruption?</h3>
<p>Not necessarily. GoPro uses file chaptering for longer recordings. Preserve every segment from the session and check which file is actually unreadable. GoPro's <a href="https://community.gopro.com/s/article/GoPro-Camera-File-Chaptering-Information?language=en_US" target="_blank" rel="noopener noreferrer">chaptering guidance</a> explains that this is intentional camera behaviour.</p>
<h3>Can I use a different healthy GoPro recording as a reference?</h3>
<p>Some recovery methods require a healthy reference with closely matching recording settings. However, Revora's published HERO5/HERO6 tests used an intact copy of the same original recording as the reference. They do not prove that a separately recorded donor clip will work for your file. Keep the donor unchanged and review the <a href="/reference-video/">reference-video guide</a>.</p>
<h3>Will a repair restore missing GoPro frames or telemetry?</h3>
<p>Not in general. The two published controlled tests preserved their GPMF telemetry payload byte-for-byte, but that does not guarantee telemetry preservation for other files. A container rebuild cannot recreate frames or audio that were never saved, overwritten or cannot be read.</p>
<h3>Are my GoPro videos uploaded to Revora?</h3>
<p>The selected video is processed locally in your browser rather than uploaded to a remote server for the repair operation. The website still makes normal requests to load pages and application assets. See the <a href="/privacy/">privacy information</a>.</p>

<h2>Technical references</h2>
<ul>
<li><a href="https://community.gopro.com/s/article/The-File-Repair-Icon-is-Displayed-on-the-Camera?language=en_US" target="_blank" rel="noopener noreferrer">GoPro: The file-repair icon is displayed on the camera</a> — manufacturer guidance for the built-in file-repair process.</li>
<li><a href="https://community.gopro.com/s/article/GoPro-Camera-File-Chaptering-Information?language=en_US" target="_blank" rel="noopener noreferrer">GoPro: Camera file chaptering information</a> — explains why long recordings may be split into chapters.</li>
<li><a href="https://github.com/gopro/gpmf-parser" target="_blank" rel="noopener noreferrer">GoPro GPMF parser</a> — describes GoPro telemetry tracks in MP4 files.</li>
<li><a href="/recovery-evidence/#gopro">Revora's GoPro recovery test records</a> — exact sample provenance, reference conditions and verification limitations.</li>
</ul>
<p>GoPro is a trademark of its respective owner. Revora is an independent project and is not affiliated with or endorsed by GoPro. Manufacturer links are provided as technical references; they do not imply endorsement of Revora.</p>""",
}
PAGE_REVIEWED_DATES["/gopro-video-repair/"] = "2027-01-01"

PAGES["/canon-mov-video-repair/"] = {
    "title": "Canon MOV Video Repair: Fix a Damaged File | Revora",
    "description": "A Canon MOV won't play? Preserve the original, understand common file problems and review Revora's exact EOS 6D recovery tests before trying free local diagnosis.",
    "label": "Canon MOV recovery guide",
    "h1": "Canon MOV won't play? Diagnose the file before repair.",
    "lead": "A Canon MOV recording that will not open may have an incomplete movie index, truncated media data, a transfer problem or a playback/codec mismatch. Preserve the original first. Revora is a free browser-based MP4/MOV recovery tool; its published Canon evidence covers controlled damage tests on one authentic EOS 6D H.264 MOV configuration, not every Canon camera or recording mode.",
    "content": r"""<section class="article-callout" aria-label="Canon test evidence limits">
<p><strong>What Revora has actually tested:</strong> one authentic Canon EOS 6D MOV sample at 1920×1080, 25 fps, H.264 High, with 48 kHz PCM audio. Three controlled damage tests were run on disposable copies: missing-<code>moov</code> recovery with a different healthy EOS 6D reference clip, plus two truncated-file remux attempts without a reference. All three are classified as partial outcomes. This is evidence for those exact conditions, not a guarantee for every Canon EOS, PowerShot or Cinema EOS recording.</p>
<p><strong>Live browser recheck — 2 January 2027:</strong> a controlled copy of <code>mvi_9112.mov</code> with its top-level <code>moov</code> atom removed was paired with the different healthy clip <code>mvi_9113.mov</code>. The browser-local reference check reported “Compatible” and matched 96.5% of the first 2 MB of media data. Recovery rebuilt three tracks into an 18.68 MB output. WebCodecs sampled 10 video frames; the result was classified as “partially recovered” and “partially validated”. This reproduces the reference-assisted case on the live site, but sampled decoding does not prove that the entire clip or every audio sample is intact.</p>
<p>The repair tool accepts MP4 and MOV files from different device sources. A model not listed in the test matrix is not blocked from diagnosis, but its recovery outcome is not established by the EOS 6D tests. See the <a href="/compatibility/">format and test compatibility page</a>.</p>
</section>

<h2>First, protect the Canon recording</h2>
<ol>
<li><strong>Stop using the affected card for new recordings.</strong> New footage can overwrite data that may still be recoverable. Do not format the card to clear an error before you have a safe copy.</li>
<li><strong>Copy the complete file and recording folder.</strong> Use a compatible card reader or Canon's transfer software. Keep the original card, the unmodified source file and an untouched backup.</li>
<li><strong>Work from a separate copy.</strong> Do not trim, re-encode, rename over or resave the only copy of the MOV. Keep other files from the same recording session.</li>
<li><strong>Stop if the card reports read errors.</strong> Repeated disconnects, I/O errors or changing file sizes suggest a storage problem that a browser-based container repair cannot fix.</li>
</ol>
<p>Canon's <a href="https://support.usa.canon.com/kb/s/article/ART143848" target="_blank" rel="noopener noreferrer">playback-error guidance</a> discusses unsupported formats, modified or renamed files, and corrupted image or card data. Check the file on a computer and take care with card transfers. Do not follow a format prompt until important files are backed up.</p>

<h2>Why a Canon MOV file may not play</h2>
<div class="record-table-wrap"><table class="evidence-table"><thead><tr><th>Symptom</th><th>Possible explanation</th><th>Safe next step</th></tr></thead><tbody>
<tr><td>Player reports that the movie cannot be opened or that movie metadata is missing.</td><td>The MOV container's <code>moov</code> index may be missing, incomplete or unreadable even if media data remains.</td><td>Preserve the original and run a diagnosis on a copy. Read <a href="/moov-atom-not-found/">what “moov atom not found” means</a>.</td></tr>
<tr><td>The MOV plays but stops before the recording should end.</td><td>The file may be truncated. Some complete earlier samples may remain, while the missing ending is no longer present in the file.</td><td>Compare the copy size with the original if available, then inspect a separate copy. Do not expect a repair to recreate unwritten frames.</td></tr>
<tr><td>The file is split into multiple clips after a long recording.</td><td>This may be expected file-splitting behaviour for the card/file-system combination, not corruption.</td><td>Preserve and play every segment separately. Canon's EOS 6D documentation describes movie-file splitting for certain FAT32/SDHC recordings over 4 GB.</td></tr>
<tr><td>The MOV transfers but only some applications can play it.</td><td>The container may be intact while the codec, audio format or profile is unsupported by a particular player or browser.</td><td>Check the file with a compatible media player and compare its reported codecs. A decoder limitation is not proof of file corruption.</td></tr>
<tr><td>The file is 0 bytes or the card cannot read it consistently.</td><td>There may be no media data in the file, or the storage device may be failing.</td><td>Do not run repeated repair attempts against an empty or unreadable source. Restore from another copy or seek storage-recovery help.</td></tr>
</tbody></table></div>
<p>Canon's <a href="https://cam.start.canon/en/C004/manual/c004.pdf" target="_blank" rel="noopener noreferrer">EOS 6D instruction manual</a> explains that recordings exceeding 4 GB on camera-formatted FAT32 SDHC cards may be split into separate movie files. The manual also distinguishes SDHC/FAT32 and SDXC/exFAT card formats. Separate files from one long capture should not automatically be treated as damaged or concatenated blindly.</p>

<h2>What Revora tested with a Canon EOS 6D MOV</h2>
<p>The source was an authentic Canon EOS 6D recording, <code>mvi_9112.mov</code>, from the FFmpeg sample collection. Its recorded configuration was MOV, H.264 High, 1920×1080 at 25 fps and PCM audio at 48 kHz. The damage was created on disposable copies of this source. These were controlled tests, not videos collected from users with naturally occurring camera failures.</p>
<div class="record-table-wrap"><table class="evidence-table"><thead><tr><th>Controlled test</th><th>Reference</th><th>Observed output</th><th>Interpretation</th></tr></thead><tbody>
<tr><td><strong>Missing-<code>moov</code> index</strong><br>Atom-aware removal</td><td>Different healthy Canon EOS 6D clip, <code>mvi_9113.mov</code></td><td>Three tracks rebuilt. Input 19,383,100 bytes; output 19,585,648 bytes. Native FFmpeg full decode exited with code 0 and no reported errors. Browser WebCodecs decoded 10 sampled frames.</td><td><strong>Partially validated.</strong> Native decoding passed, but browser sampling covered only selected frames.</td></tr>
<tr><td><strong>Mild truncation</strong><br>92% of source retained</td><td>No reference</td><td>Input 17,900,259 bytes; output 18,421,232 bytes. FFmpeg reported no decode errors; 12 ending frames remained missing.</td><td><strong>Partially recovered.</strong> The exported file decoded, but the missing ending was not recreated.</td></tr>
<tr><td><strong>Moderate truncation</strong><br>70% of source retained</td><td>No reference</td><td>Input 13,619,762 bytes; output 14,002,064 bytes. FFmpeg reported no decode errors; 39 ending frames remained missing.</td><td><strong>Partially recovered.</strong> The output retained usable media but did not restore the missing tail.</td></tr>
</tbody></table></div>
<p>The terms matter: “partially recovered” describes what remained in the output; “partially validated” describes the limited browser checks. A clean FFmpeg exit is not proof that all original frames are present. Read the <a href="/recovery-evidence/#canon-independent">independent-reference test</a> and <a href="/recovery-evidence/#canon-truncation">two truncation records</a> for the recorded details.</p>
<p>Source sample: <a href="https://samples.ffmpeg.org/mov/canon_6d/mvi_9112.mov" target="_blank" rel="noopener noreferrer">Canon EOS 6D MOV file in the FFmpeg sample collection</a>. The sample is an authentic source recording; Revora's damaged inputs were separate test copies.</p>

<h2>When a reference MOV may help</h2>
<p>When the <code>moov</code> atom is missing, a repair method may need track descriptions, codec configuration and timing information that the damaged file no longer contains. A healthy reference can provide compatible structural information if it was recorded with sufficiently similar settings.</p>
<p>In Revora's Canon test, the reference was a <strong>different healthy clip from the same EOS 6D model</strong>, not the damaged source itself. It used a matching H.264 MOV configuration. This demonstrates that one independent same-model reference worked for that controlled test; it does not prove that any Canon MOV from any camera or mode can serve as a donor.</p>
<p>Keep the reference unchanged and match the camera, resolution, frame rate, codec/profile, audio format and other recording settings as closely as possible. Read <a href="/reference-video/">how to choose a reference video</a> before selecting one. Do not record new footage onto the affected card just to create a donor clip.</p>

<h2>Try free local MP4/MOV diagnosis</h2>
<p>Revora accepts MP4 and MOV files from different recording devices for diagnosis and applicable supported recovery attempts. Select an untouched copy in the browser workspace, read the detected structure and review any reference requirement before starting recovery. The selected video is processed locally in your browser rather than uploaded to a remote repair server for the repair operation.</p>
<p>A recovery attempt is not a guarantee. A repair can only work with media data that remains readable; it cannot reconstruct frames or audio that were never written or have been overwritten. The output is checked separately, and browser sample decoding is not the same as a full end-to-end review of every frame.</p>
<p><a class="button button--dark" href="/#repair-workspace">Diagnose a Canon MOV with Revora</a></p>
<p>Revora is free to use. It does not require a Canon camera model to be on the published device-test list before an MP4/MOV file can be checked. The EOS 6D test evidence above remains specific to the exact configuration and damage cases described.</p>

<h2>Canon MOV repair questions</h2>
<h3>Does Revora repair every Canon camera?</h3>
<p>No universal Canon-model guarantee is made. Revora accepts MP4 and MOV files from different devices for diagnosis and supported recovery attempts, but its published Canon test evidence is for one EOS 6D H.264 High 1080p25 MOV configuration. Other models and recording modes have not been established by that test.</p>
<h3>Can a Canon MOV with a missing moov atom be repaired without a reference?</h3>
<p>The published EOS 6D missing-index test used a different healthy clip from the same camera model as a reference. Revora's two Canon truncation tests did not use a reference, but those were different damage scenarios. Do not treat the truncation result as evidence that missing-index recovery never needs a reference.</p>
<h3>Will repair restore the missing ending of a truncated Canon video?</h3>
<p>No. The two EOS 6D truncation tests produced outputs that decoded without reported FFmpeg errors, but 12 and 39 ending frames respectively remained missing. A container repair cannot recreate media bytes that are absent.</p>
<h3>Why does my Canon recording appear as several files?</h3>
<p>That can be normal for some card/file-system combinations. Canon's EOS 6D manual states that recordings exceeding 4 GB on camera-formatted FAT32 SDHC cards may be split into new movie files. Preserve all segments and play them individually; do not assume they are separate corruption events.</p>
<h3>Can Revora repair a Canon MOV that is 0 KB?</h3>
<p>No video data is present in a zero-byte file. A repair tool cannot reconstruct footage that is not contained in the file. Check the source card, backups or recovery options before creating more data on the card.</p>
<h3>Are Canon MOV files uploaded to Revora?</h3>
<p>The selected video is processed locally in your browser and is not uploaded to a remote repair server for the repair operation. The website still makes normal requests to load its pages and application assets. See the <a href="/privacy/">privacy information</a>.</p>

<h2>Technical references</h2>
<ul>
<li><a href="https://cam.start.canon/en/C004/manual/c004.pdf" target="_blank" rel="noopener noreferrer">Canon EOS 6D instruction manual</a> — movie-file splitting behaviour for SDHC/FAT32 and SDXC/exFAT cards.</li>
<li><a href="https://support.usa.canon.com/kb/s/article/ART143848" target="_blank" rel="noopener noreferrer">Canon support: unidentified image and playback errors</a> — general causes and safe transfer guidance for camera playback problems.</li>
<li><a href="https://samples.ffmpeg.org/mov/canon_6d/mvi_9112.mov" target="_blank" rel="noopener noreferrer">FFmpeg sample: Canon EOS 6D MOV</a> — source recording used for the controlled development tests.</li>
<li><a href="/recovery-evidence/#canon-independent">Revora's Canon EOS 6D test record</a> — exact test methods, input/output measurements and validation limits.</li>
</ul>
<p>Canon is a trademark of Canon Inc. Revora is an independent project and is not affiliated with or endorsed by Canon. Manufacturer references are provided for technical context only.</p>""",
}
PAGE_REVIEWED_DATES["/canon-mov-video-repair/"] = "2027-01-02"

PAGES["/iphone-video-repair/"] = {
    "title": "iPhone Video Repair: Fix a Corrupted MOV or MP4 | Revora",
    "description": "iPhone video won't play? Check iCloud originals, HEVC compatibility and MOV file damage. Diagnose an MP4/MOV free in your browser with Revora.",
    "label": "iPhone MOV and MP4 recovery guide",
    "h1": "iPhone video won't play? Check the original file first.",
    "lead": "An iPhone video that will not open may be a valid HEVC recording your player cannot decode, an iCloud-optimised item whose original is not downloaded, an incomplete transfer or a damaged MOV/MP4 container. Preserve the original and identify which problem you have before attempting repair. Revora is free and processes selected MP4/MOV files locally in your browser.",
    "content": r"""<section class="article-callout" aria-label="iPhone recovery evidence limits">
<p><strong>Published iPhone test:</strong> one camera-original iPhone 14 MOV, HEVC Main 10 HDR HLG, 1920×1080 at 30 fps with AAC audio. A disposable copy had its trailing <code>moov</code> atom removed. Recovery used an intact copy of the <strong>same original recording</strong> as the reference. Three tracks were rebuilt and native FFmpeg full decode reported zero errors. Browser verification was inconclusive because the test Chromium build did not have an HEVC Main 10 WebCodecs decoder. This is one controlled test, not a guarantee for every iPhone, codec or damage scenario.</p>
<p>Revora accepts MP4 and MOV files from different device sources. The iPhone 14 test describes the evidence available; it is not a device whitelist.</p>
</section>

<h2>First make sure you have the original video</h2>
<p>An iPhone may show a video in Photos even when the full-resolution original is stored in iCloud and the device is keeping an optimised copy to save local space. A transfer, share or download may therefore produce a different file from the original camera recording. Check that the file you are diagnosing is fully downloaded and that its size and duration look plausible.</p>
<ol>
<li><strong>Download the original from iCloud Photos.</strong> If the item is not stored locally at full resolution, connect to a reliable network and let the original download. Apple explains that iCloud Photos can keep device-optimised versions on the iPhone while originals remain in iCloud.</li>
<li><strong>Export an unmodified original.</strong> In Photos, use the export option that preserves the original format rather than a converted or edited copy. Apple documents the “Export Unmodified Original” workflow.</li>
<li><strong>Keep the source untouched.</strong> Preserve the original iPhone library item, the exported file and a second backup. Run diagnosis on another copy where possible.</li>
<li><strong>Do not repeatedly re-share or re-encode the only copy.</strong> Messaging apps and editing tools may create a new compressed or converted file. That is not the same source for diagnosing the original recording.</li>
</ol>
<p>Apple's guidance: <a href="https://support.apple.com/en-us/108306" target="_blank" rel="noopener noreferrer">download and export unmodified copies from iCloud</a> and <a href="https://support.apple.com/en-us/120267" target="_blank" rel="noopener noreferrer">transfer photos and videos from iPhone to Mac or PC</a>.</p>

<h2>HEVC is not the same as corruption</h2>
<p>iPhone video can use HEVC (H.265) or H.264, depending on the camera format setting and recording mode. HEVC stores video more efficiently, but support varies between operating systems, browsers, editing applications and hardware. A player that cannot decode a particular HEVC profile may show an error or blank preview even when the container and encoded media are intact.</p>
<p>Apple documents HEVC support and notes that older devices can have limits based on resolution and frame rate. Before treating a valid MOV as corrupted, try a current compatible player. Do not rename <code>.MOV</code> to <code>.MP4</code>; changing the extension does not convert the codec or repair the container.</p>
<p>For future recordings where broad compatibility matters more than storage efficiency, Apple's <strong>Most Compatible</strong> camera format setting records new videos using H.264. Changing this setting does not convert existing files or fix damage already present.</p>
<p>References: <a href="https://support.apple.com/en-ae/116944" target="_blank" rel="noopener noreferrer">Apple: using HEIF or HEVC media on Apple devices</a> and <a href="https://support.apple.com/en-us/111850" target="_blank" rel="noopener noreferrer">iPhone 14 technical specifications</a>.</p>

<h2>Common reasons an iPhone video may not play</h2>
<div class="record-table-wrap"><table class="evidence-table"><thead><tr><th>Symptom</th><th>Possible explanation</th><th>Safe next step</th></tr></thead><tbody>
<tr><td>Video appears in Photos but will not download, share or transfer at full size.</td><td>The full-resolution original may still be in iCloud, or the transfer may be incomplete.</td><td>Download the original, export an unmodified copy and compare file size before diagnosing.</td></tr>
<tr><td>One player says the MOV is unsupported, but another device plays it.</td><td>The video may use HEVC, HDR or a codec profile the first player cannot decode.</td><td>Check the codec and try a current compatible player. A playback limitation is not proof of structural corruption.</td></tr>
<tr><td>The file reports a missing movie index or cannot open as a movie.</td><td>The MOV/MP4 container metadata, including the <code>moov</code> atom, may be missing or unreadable.</td><td>Preserve the original and diagnose a copy. Read <a href="/moov-atom-not-found/">the moov atom error guide</a>.</td></tr>
<tr><td>The recording stops earlier than expected.</td><td>The file may be truncated or the transfer may have stopped before all bytes were copied.</td><td>Compare size and duration with another copy. A repair cannot recreate frames that were never written.</td></tr>
<tr><td>The file is 0 bytes or copying produces read errors.</td><td>The export may be empty, the source may be unavailable, or storage/transfer may be failing.</td><td>Check iCloud and backups first. Do not overwrite the only available copy.</td></tr>
</tbody></table></div>

<h2>What Revora tested with an iPhone 14 MOV</h2>
<p>The published test used camera-original recording <code>IMG_1860_2.MOV</code>, HEVC Main 10 HDR HLG, 1920×1080 at 30 fps, with AAC audio. A disposable copy had its trailing <code>moov</code> atom removed. Recovery used an intact copy of that same recording as the reference, not a different iPhone clip as a donor.</p>
<div class="record-table-wrap"><table class="evidence-table"><thead><tr><th>Test detail</th><th>Recorded result</th></tr></thead><tbody>
<tr><td>Damaged input</td><td>11,327,191 bytes</td></tr>
<tr><td>Recovered output</td><td>11,336,998 bytes</td></tr>
<tr><td>Tracks rebuilt</td><td>3</td></tr>
<tr><td>Native FFmpeg full decode</td><td>Completed with zero reported errors</td></tr>
<tr><td>Browser verification</td><td>Inconclusive: the test Chromium build lacked an HEVC Main 10 WebCodecs decoder; only metadata-level checking was available</td></tr>
<tr><td>Reference</td><td>Intact copy of the same original recording</td></tr>
</tbody></table></div>
<p>This demonstrates one controlled container-reconstruction case. It does not show that every iPhone HEVC file will recover, that an independently recorded donor clip will work, or that the browser can play every recovered HEVC profile. See the <a href="/recovery-evidence/#iphone">full iPhone 14 test record</a> and the <a href="/compatibility/">compatibility and verification notes</a>.</p>

<h2>Prepare an iPhone MOV or MP4 for diagnosis</h2>
<ol>
<li><strong>Get the complete original.</strong> Wait for iCloud Photos to download the full-resolution file, or export the unmodified original to a computer or external drive.</li>
<li><strong>Preserve the iPhone copy.</strong> Keep the Photos item and a separate backup.</li>
<li><strong>Check the actual format.</strong> Confirm the exported file is MP4 or MOV and note whether it uses HEVC or H.264, its resolution, frame rate and HDR mode if known.</li>
<li><strong>Check whether the problem is only playback.</strong> If the file works in a compatible player but not a browser or older editor, the issue may be decoder support rather than file damage.</li>
<li><strong>Diagnose a copy locally.</strong> Select the MP4/MOV in Revora's browser workspace, review the structural diagnosis and any reference requirement, then choose whether to attempt a supported recovery.</li>
<li><strong>Verify the export separately.</strong> A generated file is not proof that all frames, HDR metadata or audio have been preserved.</li>
</ol>

<h2>Try free local iPhone video diagnosis</h2>
<p>Revora accepts MP4 and MOV files from different recording devices. The selected video is processed locally in your browser rather than uploaded to a remote repair server for the repair operation. The page and application assets still require normal network requests.</p>
<p>Diagnosis and recovery are separate steps. Some missing-index cases may require a healthy reference with closely matching stream settings. A recovery attempt cannot recreate video or audio bytes that are absent, overwritten or unreadable.</p>
<p><a class="button button--dark" href="/#repair-workspace">Diagnose an iPhone MOV or MP4 with Revora</a></p>
<p>Revora is free to use. Other iPhone models and recording modes can be checked, but their recovery outcomes are not established by the single iPhone 14 test above.</p>

<h2>iPhone video repair questions</h2>
<h3>Does Revora repair videos from every iPhone?</h3>
<p>Revora accepts MP4 and MOV files from iPhone and other device sources for diagnosis and applicable supported recovery attempts. The published iPhone evidence covers one controlled iPhone 14 HEVC Main 10 HDR HLG MOV missing-index test. It is not a guarantee for every model, codec, iOS version or damage type.</p>
<h3>Why does an iPhone MOV play on my iPhone but not my computer?</h3>
<p>The computer or application may not support the video's HEVC profile, HDR mode or resolution. Download the original, check the codec and try a current compatible player before assuming the MOV container is damaged.</p>
<h3>Can I use a video downloaded from iCloud?</h3>
<p>Yes, but make sure it is the full-resolution original and not an incomplete or optimised copy. Apple provides an Export Unmodified Original option. Keep a backup before testing.</p>
<h3>Can a missing moov atom be repaired without a reference video?</h3>
<p>It depends on the method and the information still present. Revora's published iPhone 14 test used an intact copy of the same original recording as its reference; that does not prove a no-reference method will work for other iPhone MOV files.</p>
<h3>Will repair restore missing frames from an interrupted iPhone recording?</h3>
<p>No. If video data was never written or has been overwritten, a container repair cannot recreate those frames. It may be possible to retain complete samples that remain in a truncated file, but the result can be partial.</p>
<h3>Are iPhone videos uploaded to Revora?</h3>
<p>The selected video is processed locally in your browser rather than uploaded to a remote repair server for repair. The website still makes normal requests to load pages and application assets. See the <a href="/privacy/">privacy information</a>.</p>

<h2>Technical references</h2>
<ul>
<li><a href="https://support.apple.com/en-ae/116944" target="_blank" rel="noopener noreferrer">Apple: using HEIF or HEVC media on Apple devices</a> — HEVC support and format settings.</li>
<li><a href="https://support.apple.com/en-us/108306" target="_blank" rel="noopener noreferrer">Apple: archive or make copies of iCloud information</a> — download originals and export unmodified files.</li>
<li><a href="https://support.apple.com/en-us/120267" target="_blank" rel="noopener noreferrer">Apple: transfer photos and videos from iPhone to Mac or PC</a> — original downloads and transfer options.</li>
<li><a href="https://support.apple.com/en-us/111850" target="_blank" rel="noopener noreferrer">Apple: iPhone 14 technical specifications</a> — recording and playback formats.</li>
<li><a href="/recovery-evidence/#iphone">Revora's iPhone 14 controlled recovery test</a> — exact reference and browser-verification limitation.</li>
</ul>
<p>iPhone is a product name of Apple Inc. Revora is independent and is not affiliated with or endorsed by Apple. Manufacturer links are provided for technical reference only.</p>""",
}
PAGE_REVIEWED_DATES["/iphone-video-repair/"] = "2027-01-01"

PAGES["/dji-video-repair/"] = {
    "title": "DJI Drone Video Repair: Fix a Corrupted MP4 | Revora",
    "description": "DJI drone video won't play? Find the original microSD footage, distinguish H.264 and H.265 exports, and diagnose an MP4/MOV free in your browser.",
    "label": "DJI drone video recovery guide",
    "h1": "DJI drone video won't play? Find the original file first.",
    "lead": "A DJI recording that will not open may be an incomplete transfer, a missing MP4 movie index, truncated media data, a storage-card problem or a codec playback mismatch. First locate the original full-resolution footage and preserve the card. Revora is a free browser-based MP4/MOV recovery tool; it accepts files from different recording devices, but its published model-specific tests do not yet include DJI drone footage.",
    "content": r"""<section class="article-callout" aria-label="DJI recovery evidence limits"><p><strong>Compatibility boundary:</strong> Revora can inspect MP4 and MOV files exported from DJI drones and may offer a supported recovery path when the file structure matches an existing method. No DJI drone model or recording mode has a published Revora recovery test. File acceptance is not a promise that its specific damage can be repaired.</p></section>

<h2>Find the original drone footage first</h2>
<p>DJI explains that original photos and videos may be stored in aircraft internal storage or on the microSD card installed in the aircraft. The correct source depends on the model and configuration. Before running a repair, identify where the original recording was saved and copy it to a computer or another storage device.</p>
<ol>
<li><strong>Check aircraft and card storage separately.</strong> Do not assume the clip shown in DJI Fly or a phone preview is the same file as the full-resolution original stored on the aircraft.</li>
<li><strong>Export the original recording.</strong> DJI documents QuickTransfer, app download, direct USB connection to a computer and card-reader methods. Use the method supported by your exact model.</li>
<li><strong>Keep a complete copy of the card contents.</strong> Preserve neighbouring clips and the folder structure. Do not rename, re-encode or overwrite the only copy while investigating.</li>
<li><strong>Stop if the card reports errors.</strong> If the aircraft or computer repeatedly loses the card, reports read errors or cannot copy the file consistently, avoid repeated attempts and do not format before backing up important data.</li>
</ol>
<p>DJI's <a href="https://support.dji.com/help/content?customId=01700006743&documentType=&lang=en&paperDocType=ARTICLE&re=US&spaceId=17" target="_blank" rel="noopener noreferrer">Drone Photo or Video Files Export Guide</a> describes the available export paths. It notes that certain smartphone export workflows support H.264, while H.265 footage requires a computer for export.</p>

<h2>H.264 and H.265 can behave differently</h2>
<p>DJI cameras may record H.264 or H.265 (HEVC), depending on product and settings. A smartphone app may not export every encoding through the same workflow. DJI's guide specifically directs H.265 users to a computer for some export paths.</p>
<p>Do not assume an H.265 recording is corrupted just because a phone app cannot export or preview it. First copy the original to a computer and check playback in a player that supports the codec. A playback or transfer limitation is different from a damaged MP4 container. Changing a file extension from <code>.MP4</code> to <code>.MOV</code> does not convert the codec or repair the file.</p>

<h2>Common DJI video problems</h2>
<div class="record-table-wrap"><table class="evidence-table"><thead><tr><th>What happened</th><th>What it may indicate</th><th>Safe next step</th></tr></thead><tbody>
<tr><td>The video appears in DJI Fly but the downloaded file is much smaller or shorter.</td><td>The file may be a preview/cache copy, an incomplete transfer or a lower-resolution export rather than the original recording.</td><td>Locate the original in internal storage or on the aircraft microSD card and export it again using the computer/card-reader method for your model.</td></tr>
<tr><td>QuickTransfer or app download stops before completion.</td><td>The phone may lack storage, the wireless connection may have dropped or the transfer may have been interrupted.</td><td>Do not diagnose the partial download as the original. Keep the source on the aircraft/card and make a fresh complete copy.</td></tr>
<tr><td>The computer reports an unsupported video.</td><td>The file may use H.265 or another codec/profile that the current player does not support.</td><td>Check the codec and try a compatible desktop player before assuming the container is damaged.</td></tr>
<tr><td>The MP4 reports a missing movie index or cannot open as a movie.</td><td>The container's <code>moov</code> metadata may be missing or unreadable even when some media data remains.</td><td>Keep the original and diagnose a separate copy. Read <a href="/moov-atom-not-found/">the moov atom error guide</a>.</td></tr>
<tr><td>The drone or app reports a microSD-card error.</td><td>The card may be incompatible, damaged or not recognised.</td><td>Back up readable files first. DJI's card-error guidance discusses compatible cards and checking whether another device can read the card. Do not format before preserving important footage.</td></tr>
</tbody></table></div>
<p>DJI's official troubleshooting includes <a href="https://repair.dji.com/help/content?customId=01700006779&lang=en&paperDocType=ARTICLE&re=US&spaceId=17" target="_blank" rel="noopener noreferrer">Aircraft Failure to Capture Photos/Record Videos</a>, <a href="https://repair.dji.com/help/content?customId=01700006806&lang=en&paperDocType=ARTICLE&re=US&spaceId=17" target="_blank" rel="noopener noreferrer">Aircraft MicroSD Card Recognition Error</a> and <a href="https://support.dji.com/help/content?customId=01700011149&lang=en&paperDocType=ARTICLE&re=ID&spaceId=17" target="_blank" rel="noopener noreferrer">QuickTransfer troubleshooting</a>.</p>

<h2>What Revora has and has not validated for DJI</h2>
<p>Revora's browser workflow accepts MP4 and MOV files from different device sources. Its current published device-specific recovery records cover Canon EOS 6D, GoPro HERO5/HERO6 and iPhone 14 sample files. They do not include a DJI drone recording. This guide provides DJI-specific file-preservation and export guidance; it does not claim that a DJI Neo, Mini, Air, Mavic or Avata model has passed a Revora recovery test.</p>
<p>Even where two devices create MP4 files, codec, resolution, frame rate, audio tracks, metadata and container layout can differ. A generic MP4 label does not guarantee that a particular damaged recording has a supported recovery path. See the <a href="/compatibility/">compatibility and test evidence</a>.</p>

<h2>Prepare a DJI MP4 or MOV for diagnosis</h2>
<ol>
<li><strong>Locate the full-resolution original.</strong> Identify whether the source is aircraft internal storage or microSD, following your model's instructions.</li>
<li><strong>Copy before troubleshooting.</strong> Make a complete copy to a computer or external drive. Preserve the card and related files.</li>
<li><strong>Confirm the transfer finished.</strong> Compare file size and duration with the source when possible. Do not use an interrupted download as though it were the original.</li>
<li><strong>Note recording settings.</strong> Record the drone model, resolution, frame rate, H.264/H.265 setting and what happened before the file became unreadable.</li>
<li><strong>Diagnose a copy locally.</strong> Select the MP4/MOV in Revora's browser workspace, read the diagnosis and any reference requirement, then choose whether to attempt a supported recovery.</li>
<li><strong>Check the output independently.</strong> Review duration, seeking, audio and playback in a compatible player. An export is not proof that every frame or metadata track is intact.</li>
</ol>

<h2>Try free local DJI video diagnosis</h2>
<p>Revora is free and processes the selected MP4/MOV locally in your browser rather than uploading the video to a remote repair server for the repair operation. The website and its application assets still require normal network requests.</p>
<p>Diagnosis comes before recovery. The tool inspects observable structure and recommends a supported method when it recognises one. It cannot recreate media bytes that were never written, overwritten or are unreadable because storage has failed.</p>
<p><a class="button button--dark" href="/#repair-workspace">Diagnose a DJI MP4 or MOV with Revora</a></p>

<h2>DJI video repair questions</h2>
<h3>Does Revora repair every DJI drone model?</h3>
<p>No DJI model-specific recovery test is currently published. Revora accepts MP4 and MOV files from different devices for diagnosis and applicable supported recovery attempts, but this is not a guarantee for every drone or recording mode.</p>
<h3>Where are original DJI videos stored?</h3>
<p>Depending on the product, footage may be saved to aircraft internal storage or the microSD card. DJI's export guide describes QuickTransfer, app downloads, USB connection and card-reader methods.</p>
<h3>Why can I export H.264 to my phone but not H.265?</h3>
<p>DJI's export guide notes that some smartphone export workflows support H.264 only and direct H.265 users to a computer. This is an export-path limitation, not proof the H.265 file is corrupt.</p>
<h3>Can I repair a partial QuickTransfer download?</h3>
<p>First obtain a complete copy from the aircraft or card. A partial phone download may simply be an incomplete transfer and should not replace the original for diagnosis.</p>
<h3>Should I format a DJI microSD card if the drone reports an error?</h3>
<p>Do not format before copying important footage. Follow the DJI card troubleshooting steps only after preserving the files that remain readable.</p>
<h3>Are DJI videos uploaded to Revora?</h3>
<p>The selected video is processed locally in your browser rather than uploaded to a remote repair server for repair. See the <a href="/privacy/">privacy information</a>.</p>

<h2>Technical references</h2>
<ul>
<li><a href="https://support.dji.com/help/content?customId=01700006743&documentType=&lang=en&paperDocType=ARTICLE&re=US&spaceId=17" target="_blank" rel="noopener noreferrer">DJI: Drone Photo or Video Files Export Guide</a> — original storage and export methods, with H.264/H.265 notes.</li>
<li><a href="https://repair.dji.com/help/content?customId=01700006779&lang=en&paperDocType=ARTICLE&re=US&spaceId=17" target="_blank" rel="noopener noreferrer">DJI: Aircraft Failure to Capture Photos/Record Videos</a> — storage-card and camera troubleshooting.</li>
<li><a href="https://repair.dji.com/help/content?customId=01700006806&lang=en&paperDocType=ARTICLE&re=US&spaceId=17" target="_blank" rel="noopener noreferrer">DJI: Aircraft MicroSD Card Recognition Error</a> — card recognition and backup-first guidance.</li>
<li><a href="https://support.dji.com/help/content?customId=01700011149&lang=en&paperDocType=ARTICLE&re=ID&spaceId=17" target="_blank" rel="noopener noreferrer">DJI: QuickTransfer troubleshooting</a> — interrupted transfers and device-storage checks.</li>
<li><a href="/compatibility/">Revora's compatibility and test records</a> — published model-specific recovery evidence and limits.</li>
</ul>
<p>DJI is a trademark of SZ DJI Technology Co., Ltd. Revora is independent and is not affiliated with or endorsed by DJI. Manufacturer links are provided for technical reference only.</p>""",
}
PAGE_REVIEWED_DATES["/dji-video-repair/"] = "2027-01-01"


PAGES["/dashcam-video-repair/"] = {
    "title": "Dashcam Video Repair: Fix a Corrupted MP4 | Revora",
    "description": "Dashcam video won't play? Preserve the memory card, prevent loop-recording overwrites and diagnose an MP4/MOV locally for free with Revora.",
    "label": "Dashcam video recovery guide",
    "h1": "Dashcam video won't play? Protect the original recording first.",
    "lead": "A dashcam video that will not open may be an incomplete transfer, a damaged MP4/MOV container, a truncated recording or an unsupported export format. Because dashcams often record in loops, protecting the source card and identifying the exact clip matters before repair. Revora is a free browser-based MP4/MOV recovery tool; its published tests do not yet include a dashcam model.",
    "content": r"""<section class="article-callout" aria-label="Dashcam recovery evidence limits"><p><strong>Compatibility boundary:</strong> Revora accepts MP4 and MOV files from different recording devices for diagnosis and applicable supported recovery attempts. No dashcam model-specific recovery result has been published. Device examples below explain storage workflows; they do not imply that every dashcam export format or recording mode is supported.</p></section>

<h2>Protect the footage before loop recording overwrites it</h2>
<p>Many dashcams record continuously to a memory card and reuse space when the card fills. Depending on camera and settings, the oldest unsaved footage may be overwritten to make room for new recordings. Event-detected or manually saved clips may be stored separately, but exact behaviour varies by model.</p>
<ol>
<li><strong>Stop using the camera if the footage is important.</strong> Turn off loop recording or power down the dashcam when safe. Avoid making new recordings over the section you need.</li>
<li><strong>Use the camera's save/lock control if the clip is still available.</strong> Some models protect event recordings or allow manual saving. Follow the manual for your exact device.</li>
<li><strong>Copy the complete card before troubleshooting.</strong> Preserve all folders, event clips, adjacent segments and metadata files. Keep the original card unchanged.</li>
<li><strong>Do not format the card just because the camera reports an error.</strong> Back up all readable recordings first. If the card repeatedly disconnects or produces read errors, stop repeated attempts and consider specialist storage recovery.</li>
</ol>
<p>For example, Garmin manuals describe continuous loop recording, automatic deletion of the oldest unsaved video when storage fills, and options to save or protect important clips. This is model-specific guidance, not a rule for every dashcam: <a href="https://www8.garmin.com/manuals/webhelp/GUID-C4D79BA0-3BA1-4AD4-8E26-9B5A95FB9350/EN-US/GUID-39BB7445-FF9C-4CC2-89AF-07311CAF07C9.html" target="_blank" rel="noopener noreferrer">Garmin dashcam recording behaviour</a> and <a href="https://www8.garmin.com/manuals/webhelp/GUID-C4D79BA0-3BA1-4AD4-8E26-9B5A95FB9350/EN-US/GUID-2283AB45-7127-4FAC-9216-5C3B05AA42BE.html" target="_blank" rel="noopener noreferrer">saving a video recording</a>.</p>

<h2>Check whether you have the original dashcam file</h2>
<p>A dashcam app may show a preview or let you download an edited clip. For diagnosis, use the original file copied from the camera's memory card or internal storage whenever possible. Some models store videos in folders for event, saved, parked or unsaved footage. Other brands use different folder structures or proprietary formats.</p>
<p>Check the file extension and actual container before selecting it. Revora's workflow is for MP4 and MOV files. Some dashcams export other containers; renaming one of those files to <code>.MP4</code> does not convert it.</p>
<p>Keep neighbouring clips from the same time period. A dashcam may deliberately split longer recordings into smaller files. Separate segments are not automatically corrupted, and deleting adjacent clips can make it harder to reconstruct the sequence of events.</p>

<h2>Common dashcam video problems</h2>
<div class="record-table-wrap"><table class="evidence-table"><thead><tr><th>What you notice</th><th>What it may indicate</th><th>Safe next step</th></tr></thead><tbody>
<tr><td>Important footage is missing after a drive.</td><td>The clip may not have been saved/locked, or loop recording may have overwritten unsaved footage.</td><td>Stop recording, copy the card and review event/saved/unsaved folders before creating new data.</td></tr>
<tr><td>A clip plays but ends early or stops between files.</td><td>The camera may have created separate segments, or a transfer/file write may have been interrupted.</td><td>Preserve all neighbouring clips and verify the original file size before diagnosing.</td></tr>
<tr><td>The app previews a clip but the downloaded video will not open.</td><td>The app may have exported a partial copy, proxy or different format from the original card recording.</td><td>Copy the original file directly from card/camera storage and compare it with the app export.</td></tr>
<tr><td>The file reports a missing movie index or cannot open as a movie.</td><td>The MP4/MOV container metadata, including the <code>moov</code> atom, may be missing or unreadable.</td><td>Preserve the source and diagnose a separate copy. Read <a href="/moov-atom-not-found/">the moov atom error guide</a>.</td></tr>
<tr><td>The card reports errors or copies inconsistently.</td><td>The card may be incompatible, worn or physically failing.</td><td>Stop repeated reads and preserve the source. A container repair tool cannot fix unreadable physical storage.</td></tr>
</tbody></table></div>

<h2>Use the correct file when the recording is evidence</h2>
<p>If footage relates to a collision, insurance claim, workplace incident or other dispute, keep the original card and an untouched copy. Do not trim, re-encode, add overlays or overwrite the source before preserving it. Store a repaired export separately from the source, and document the original file name and timestamps where possible.</p>
<p>Some dashcam systems save event clips separately from continuous-loop footage. Garmin, for example, describes event and saved folders alongside unsaved video that may be overwritten when the card fills. Other models behave differently, so refer to the camera's own manual.</p>

<h2>What Revora has and has not validated for dashcams</h2>
<p>Revora accepts MP4 and MOV files from different recording devices for diagnosis and applicable supported recovery attempts. The current published device-specific recovery tests cover Canon EOS 6D, GoPro HERO5/HERO6 and iPhone 14 samples. They do not include a dashcam model or dashcam-specific recording mode.</p>
<p>That does not mean a dashcam MP4/MOV cannot be checked. It means no model-specific result is published. The outcome depends on the actual container, codec, file structure, recording settings and media data that remains. See the <a href="/compatibility/">compatibility and verification page</a>.</p>

<h2>Prepare a dashcam MP4 or MOV for diagnosis</h2>
<ol>
<li><strong>Protect the memory card.</strong> Stop loop recording when safe and avoid creating footage over the incident.</li>
<li><strong>Copy the entire card structure.</strong> Include saved/event folders, adjacent segments and companion files where available.</li>
<li><strong>Confirm the format.</strong> Use an original MP4/MOV file, not a renamed proprietary export or app-generated preview.</li>
<li><strong>Keep an untouched original.</strong> Make a separate working copy for diagnosis.</li>
<li><strong>Run local diagnosis.</strong> Select the file in Revora's browser workspace, review the structural diagnosis and any reference requirement, then choose whether to attempt a supported recovery.</li>
<li><strong>Check the result independently.</strong> Review duration, playback, timestamps and audio. A generated file does not prove that every frame or evidentiary metadata has been preserved.</li>
</ol>

<h2>Try free local dashcam video diagnosis</h2>
<p>Revora is free to use. The selected MP4/MOV file is processed locally in your browser rather than uploaded to a remote repair server for the repair operation. The website still makes normal network requests to load pages and application assets.</p>
<p>Diagnosis comes before recovery. The tool inspects observable structure and recommends a supported method when it recognises one. It cannot recreate video that has already been overwritten, was never written or cannot be read from a failing card.</p>
<p><a class="button button--dark" href="/#repair-workspace">Diagnose a dashcam MP4 or MOV with Revora</a></p>

<h2>Dashcam video repair questions</h2>
<h3>Does Revora repair every dashcam?</h3>
<p>No dashcam model-specific recovery test is currently published. Revora accepts MP4 and MOV files from different sources for diagnosis and applicable supported recovery attempts, but that is not a guarantee for every dashcam, codec or proprietary export.</p>
<h3>Can loop recording overwrite a video I need?</h3>
<p>On some dashcams, the oldest unsaved video is overwritten when the memory card fills. Save or lock the required clip using the camera's controls, then copy the full card before continuing to record. Check the manual for your exact model.</p>
<h3>Why is my dashcam video split into several files?</h3>
<p>Many cameras record in short segments as a normal storage strategy. Separate files do not automatically indicate corruption. Preserve neighbouring clips and check the camera's manual for its segment length and folder structure.</p>
<h3>Can I repair a proprietary dashcam file by changing its extension to MP4?</h3>
<p>No. Renaming a file does not convert its container or codec. Revora's workflow is for actual MP4/MOV files; preserve the original before using any converter.</p>
<h3>Will repair restore footage that loop recording has overwritten?</h3>
<p>No. If new recordings replaced the old data, a container repair cannot recreate the overwritten frames. Stop using the card and seek suitable data-recovery advice if the recording is important.</p>
<h3>Are dashcam videos uploaded to Revora?</h3>
<p>The selected video is processed locally in your browser rather than uploaded to a remote repair server for repair. See the <a href="/privacy/">privacy information</a>.</p>

<h2>Technical references</h2>
<ul>
<li><a href="https://www8.garmin.com/manuals/webhelp/GUID-05C32B20-1E3D-4193-88A0-507B33C3434E/EN-US/GUID-39BB7445-FF9C-4CC2-89AF-07311CAF07C9.html" target="_blank" rel="noopener noreferrer">Garmin Dash Cam Live: dashcam recording</a> — loop recording and unsaved-clip handling.</li>
<li><a href="https://www8.garmin.com/manuals/webhelp/GUID-C4D79BA0-3BA1-4AD4-8E26-9B5A95FB9350/EN-US/GUID-2283AB45-7127-4FAC-9216-5C3B05AA42BE.html" target="_blank" rel="noopener noreferrer">Garmin Dash Cam 47/57/67W: saving a video recording</a> — protect and transfer saved event footage.</li>
<li><a href="https://www8.garmin.com/manuals/webhelp/GUID-C4D79BA0-3BA1-4AD4-8E26-9B5A95FB9350/EN-US/GUID-39BB7445-FF9C-4CC2-89AF-07311CAF07C9.html" target="_blank" rel="noopener noreferrer">Garmin Dash Cam 47/57/67W: recording behaviour</a> — loop storage and overwriting of unsaved clips.</li>
<li><a href="/compatibility/">Revora's compatibility and test records</a> — published device-specific recovery evidence and limits.</li>
</ul>
<p>Garmin is a trademark of Garmin Ltd. Revora is independent and is not affiliated with or endorsed by Garmin. These examples are model-specific and do not imply that every dashcam operates identically.</p>""",
}
PAGE_REVIEWED_DATES["/dashcam-video-repair/"] = "2027-01-01"




def icon_svg() -> str:
    return '''<svg class="brand-mark" viewBox="0 0 64 64" aria-hidden="true" focusable="false"><rect width="64" height="64" rx="16" fill="#B43F68"/><circle cx="32" cy="32" r="21" fill="#FFE7EF"/><g fill="#B43F68"><circle cx="32" cy="18" r="5.5"/><circle cx="18" cy="32" r="5.5"/><circle cx="46" cy="32" r="5.5"/><circle cx="32" cy="46" r="5.5"/><circle cx="32" cy="32" r="4.2"/></g></svg>'''


PUBLIC_PATHS = [
    "/", "/moov-atom-not-found/", "/recover-interrupted-recording/",
    "/reference-video/", "/reference-video/watch/", "/how-it-works/", "/compatibility/",
    "/gopro-video-repair/", "/canon-mov-video-repair/", "/iphone-video-repair/",
    "/dji-video-repair/", "/dashcam-video-repair/",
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
<nav class="site-nav" id="primary-navigation" data-site-nav aria-label="Main navigation">{''.join(nav_items)}<a class="nav-cta" href="/#repair-workspace">Repair a video <span aria-hidden="true">↓</span></a></nav></div></header>'''


def footer() -> str:
    return f'''<footer class="site-footer"><div class="wrap"><div class="footer-grid"><div class="footer-brand"><a class="brand" href="/">{icon_svg()}<span class="brand-name">Revora</span></a><p>Free MP4/MOV video-recovery tools and guidance, grounded in documented tests and honest result reporting.</p><p class="footer-disclaimer">Recovery depends on the condition of the original recording. Test results apply only to the exact files and settings documented.</p></div><div class="footer-col"><h2>Recovery guides</h2><a href="/moov-atom-not-found/">Moov atom not found</a><a href="/recover-interrupted-recording/">Interrupted recordings</a><a href="/gopro-video-repair/">GoPro video repair</a><a href="/canon-mov-video-repair/">Canon MOV video repair</a><a href="/dji-video-repair/">DJI video repair</a><a href="/dashcam-video-repair/">Dashcam video repair</a><a href="/iphone-video-repair/">iPhone video repair</a><a href="/reference-video/">Reference video guide</a><a href="/compatibility/">Formats and compatibility</a></div><div class="footer-col"><h2>Revora</h2><a href="/recovery-evidence/">Recovery evidence</a><a href="/how-it-works/">How it works</a><a href="/about/">About and editorial standards</a><a href="https://github.com/shaunaukb29/video_money/issues">Report a correction ↗</a><a href="/privacy/">Privacy information</a><a href="/terms/">Terms</a><a href="/licenses/">Third-party licenses</a><a href="https://github.com/shaunaukb29/video_money">Public project repository ↗</a></div></div><div class="footer-bottom"><span>© 2026 Revora.</span><span>Independent video-recovery project · Free by design</span></div></div></footer>'''


def page_html(path: str, page: dict) -> str:
    canonical = BASE_URL + (path if path == "/" else path)
    title = escape(page["title"])
    desc = escape(page["description"])
    noindex = path in NOINDEX_PATHS
    reviewed_date = PAGE_REVIEWED_DATES.get(path, SITE_REVIEWED_DATE)
    reviewed_display_date = datetime.date.fromisoformat(reviewed_date).strftime("%d %B %Y")
    robots = "noindex, nofollow, noarchive" if noindex else "index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1"
    content = page["content"]
    if path == "/reference-video/":
        video_start = content.find('<section class="video-tutorial"')
        if video_start >= 0:
            video_end = content.find("</section>", video_start)
            if video_end >= 0:
                video_end += len("</section>")
                video_section = content[video_start:video_end]
                content = video_section + "\n\n" + content[:video_start] + content[video_end:]
    if page.get("type") == "home":
        main = f'''<main id="main">{content}</main>'''
    elif page.get("type") == "video-watch":
        main = f'''<main id="main"><section class="page-hero"><div class="wrap"><div class="breadcrumbs"><a href="/">Home</a> <span aria-hidden="true">/</span> <a href="/reference-video/">Reference video guide</a> <span aria-hidden="true">/</span> Watch</div><span class="eyebrow">{escape(page['label'])}</span><h1>{escape(page['h1'])}</h1><p class="lead">{escape(page['lead'])}</p></div></section><div class="wrap"><article class="article-body" style="max-width:960px;margin:2rem auto">{content}</article></div></main>'''
    else:
        main = f'''<main id="main"><section class="page-hero"><div class="wrap"><div class="breadcrumbs"><a href="/">Home</a> <span aria-hidden="true">/</span> {escape(page['label'])}</div><span class="eyebrow">{escape(page['label'])}</span><h1>{escape(page['h1'])}</h1><p class="lead">{escape(page['lead'])}</p><div class="article-byline"><span>Maintained by the <a href="/about/">Revora project</a></span><span>Last reviewed <time datetime="{reviewed_date}">{reviewed_display_date}</time></span><a href="/about/#editorial-standards">Editorial and testing standards</a></div></div></section><div class="wrap article-layout"><article class="article-body">{content}</article><aside class="article-aside" aria-label="Explore Revora"><h2>Explore Revora</h2><a href="/recovery-evidence/">Recovery test evidence</a><a href="/moov-atom-not-found/">Moov atom not found</a><a href="/recover-interrupted-recording/">Interrupted recordings</a><a href="/gopro-video-repair/">GoPro video repair</a><a href="/reference-video/">Choosing a reference video</a><a href="/compatibility/">Formats and compatibility</a><a href="/how-it-works/">How it works</a></aside></div></main>'''
    og_image = BASE_URL + ("/assets/videos/revora-reference-video-thumbnail.jpg" if path == "/reference-video/watch/" else "/assets/og-image.png")
    og_image_width = "1280" if path == "/reference-video/watch/" else "1200"
    og_image_height = "720" if path == "/reference-video/watch/" else "630"
    og_image_alt = "How to Choose a Reference Video for MP4 and MOV Repair" if path == "/reference-video/watch/" else "Revora — free video repair and recovery evidence"
    og_type = "video.other" if path == "/reference-video/watch/" else "website"
    og_video_meta = (
        '<meta property="og:video" content="' + BASE_URL + '/assets/videos/revora-reference-video.mp4">\n'
        '<meta property="og:video:secure_url" content="' + BASE_URL + '/assets/videos/revora-reference-video.mp4">\n'
        '<meta property="og:video:type" content="video/mp4">\n'
        '<meta property="og:video:width" content="1920">\n'
        '<meta property="og:video:height" content="1080">\n'
        '<meta property="og:video:image" content="' + BASE_URL + '/assets/videos/revora-reference-video-thumbnail.jpg">\n'
        '<meta property="og:video:duration" content="70">\n'
        if path == "/reference-video/watch/" else ""
    )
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
                    "description": "An independently maintained free browser-based MP4/MOV video repair tool with practical guides and documented recovery test evidence.",
                    "logo": {"@type": "ImageObject", "url": BASE_URL + "/assets/apple-touch-icon.png", "width": 180, "height": 180},
                    "sameAs": ["https://github.com/shaunaukb29/video_money"],
                },
                {
                    "@type": "WebSite",
                    "@id": BASE_URL + "/#website",
                    "name": "Revora",
                    "url": BASE_URL + "/",
                    "description": "Free online MP4/MOV video repair with browser-based recovery, practical guidance and documented test evidence.",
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
            {"@type": "WebPage", "name": page["title"], "description": page["description"], "url": canonical, "dateModified": reviewed_date, "publisher": project_ref},
            {"@type": "BreadcrumbList", "itemListElement": crumbs},
        ]
        if path in {"/moov-atom-not-found/", "/recover-interrupted-recording/", "/reference-video/", "/how-it-works/", "/compatibility/", "/recovery-evidence/", "/gopro-video-repair/", "/canon-mov-video-repair/", "/iphone-video-repair/", "/dji-video-repair/", "/dashcam-video-repair/"}:
            graph.append({
                "@type": "TechArticle",
                "headline": page["h1"],
                "description": page["description"],
                "mainEntityOfPage": canonical,
                "dateModified": reviewed_date,
                "author": {"@type": "Organization", "name": "Revora project", "url": BASE_URL + "/about/"},
                "publisher": project_ref,
                "image": og_image,
            })
        if path == "/reference-video/watch/":
            graph.append({
                "@type": "VideoObject",
                "name": "How to Choose a Reference Video for MP4 & MOV Repair",
                "description": "A 70-second guide to choosing a compatible healthy reference recording for MP4 and MOV repair. Learn which camera settings to match, which clips to avoid and what a reference can and cannot recover.",
                "thumbnailUrl": [BASE_URL + "/assets/videos/revora-reference-video-thumbnail.jpg"],
                "uploadDate": "2026-12-24",
                "duration": "PT1M10.25S",
                "contentUrl": BASE_URL + "/assets/videos/revora-reference-video.mp4",
                "encodingFormat": "video/mp4",
                "inLanguage": "en",
                "isFamilyFriendly": True,
                "mainEntityOfPage": canonical,
                "publisher": {
                    "@type": "Organization",
                    "name": "Revora",
                    "logo": {"@type": "ImageObject", "url": BASE_URL + "/assets/apple-touch-icon.png"},
                },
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
  <script async src="https://www.googletagmanager.com/gtm.js?id=GTM-K8HHRNL7"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){{dataLayer.push(arguments);}}
    gtag('js', new Date());
  </script>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  {google_verification}
  {author_meta}
  <meta name="robots" content="{robots}">
  <meta name="googlebot" content="{robots}">
  <title>{title}</title>
  <meta name="description" content="{desc}">
  <link rel="canonical" href="{escape(canonical)}">
  <meta property="og:type" content="{og_type}">
  <meta property="og:site_name" content="Revora">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{desc}">
  <meta property="og:url" content="{escape(canonical)}">
  {og_video_meta}
  <meta property="og:image" content="{escape(og_image)}">
  <meta property="og:image:width" content="{og_image_width}">
  <meta property="og:image:height" content="{og_image_height}">
  <meta property="og:image:alt" content="{og_image_alt}">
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
  {'<script src="/assets/weekly-experiment.js" defer></script>' if path not in NOINDEX_PATHS else ""}
  {jsonld}
</head>
<body>{header(path)}{main}{footer()}</body>
</html>
'''



class SearchReadinessParser(HTMLParser):
    """Small standard-library audit for generated pages and JSON-LD."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.titles = []
        self.descriptions = []
        self.canonicals = []
        self.robots = []
        self.h1_count = 0
        self.links = []
        self.ids = set()
        self.duplicate_ids = set()
        self.missing_image_alt = 0
        self.jsonld_blocks = []
        self._in_title = False
        self._in_jsonld = False
        self._jsonld_buffer = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        tag = tag.lower()
        if "id" in attrs:
            value = attrs["id"]
            if value in self.ids:
                self.duplicate_ids.add(value)
            self.ids.add(value)
        if tag == "title":
            self._in_title = True
            self.titles.append("")
        elif tag == "h1":
            self.h1_count += 1
        elif tag == "meta":
            name = (attrs.get("name") or "").lower()
            if name == "description":
                self.descriptions.append(attrs.get("content", "").strip())
            elif name == "robots":
                self.robots.append(attrs.get("content", "").strip().lower())
        elif tag == "link":
            rel = (attrs.get("rel") or "").lower().split()
            if "canonical" in rel:
                self.canonicals.append(attrs.get("href", "").strip())
        elif tag == "a":
            href = attrs.get("href")
            if href is not None:
                self.links.append(href.strip())
        elif tag == "img" and "alt" not in attrs:
            self.missing_image_alt += 1
        elif tag == "script" and (attrs.get("type") or "").lower() == "application/ld+json":
            self._in_jsonld = True
            self._jsonld_buffer = []

    def handle_data(self, data):
        if self._in_title and self.titles:
            self.titles[-1] += data
        if self._in_jsonld:
            self._jsonld_buffer.append(data)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag == "title":
            self._in_title = False
        elif tag == "script" and self._in_jsonld:
            self.jsonld_blocks.append("".join(self._jsonld_buffer).strip())
            self._jsonld_buffer = []
            self._in_jsonld = False


def validate_search_ready_output() -> None:
    """Fail the build on broken crawlability, metadata, links, anchors or structured data."""
    page_audits = {}
    page_files = {}
    unique_titles = {}
    unique_descriptions = {}
    public_routes = set(PUBLIC_PATHS)

    for route in PAGES:
        relative = Path("index.html") if route == "/" else Path(route.strip("/")) / "index.html"
        file_path = DIST / relative
        if not file_path.is_file():
            raise RuntimeError(f"Missing generated page for route {route}: {file_path}")
        source = file_path.read_text(encoding="utf-8")
        audit = SearchReadinessParser()
        audit.feed(source)
        audit.close()
        page_audits[route] = audit
        page_files[route] = file_path

        if audit.h1_count != 1:
            raise RuntimeError(f"{route} must have exactly one H1; found {audit.h1_count}")
        if audit.duplicate_ids:
            raise RuntimeError(f"{route} has duplicate HTML ids: {sorted(audit.duplicate_ids)}")
        if audit.missing_image_alt:
            raise RuntimeError(f"{route} has {audit.missing_image_alt} image(s) without an alt attribute")

        if route in public_routes:
            if len(audit.titles) != 1 or not audit.titles[0].strip():
                raise RuntimeError(f"{route} must have exactly one non-empty title element")
            if len(audit.descriptions) != 1 or not audit.descriptions[0]:
                raise RuntimeError(f"{route} must have exactly one non-empty meta description")
            if audit.canonicals != [BASE_URL + route]:
                raise RuntimeError(f"{route} must have one self-referencing canonical; found {audit.canonicals}")
            if len(audit.robots) != 1 or not audit.robots[0].startswith("index, follow"):
                raise RuntimeError(f"{route} must be explicitly indexable; found robots={audit.robots}")
            if not audit.jsonld_blocks:
                raise RuntimeError(f"{route} is missing its intended structured data")
            title_key = audit.titles[0].strip().casefold()
            description_key = audit.descriptions[0].casefold()
            if title_key in unique_titles:
                raise RuntimeError(f"Duplicate page title: {route} and {unique_titles[title_key]}")
            if description_key in unique_descriptions:
                raise RuntimeError(f"Duplicate page description: {route} and {unique_descriptions[description_key]}")
            unique_titles[title_key] = route
            unique_descriptions[description_key] = route

        for block in audit.jsonld_blocks:
            try:
                json.loads(block)
            except json.JSONDecodeError as error:
                raise RuntimeError(f"Invalid JSON-LD on {route}: {error}") from error

    # Check all site-owned links from both public and noindex pages.
    for source_route, audit in page_audits.items():
        for href in audit.links:
            if not href or href.startswith("#"):
                target_url = urljoin(BASE_URL + source_route, href or "")
            else:
                target_url = urljoin(BASE_URL + source_route, href)
            parsed = urlparse(target_url)
            if parsed.scheme and parsed.scheme.lower() not in {"http", "https"}:
                continue
            if parsed.netloc and parsed.netloc.lower() != urlparse(BASE_URL).netloc.lower():
                continue
            target_path = unquote(parsed.path or "/")
            candidate = DIST / target_path.lstrip("/")
            if target_path.endswith("/") or candidate.is_dir() or not candidate.suffix:
                candidate = candidate / "index.html"
            if not candidate.is_file():
                raise RuntimeError(f"Broken internal link on {source_route}: {href} (expected {candidate})")

            if parsed.fragment and candidate.suffix.lower() in {".html", ""}:
                target_route = target_path if target_path.endswith("/") else target_path + "/"
                target_audit = page_audits.get(target_route)
                if target_audit is None:
                    target_source = candidate.read_text(encoding="utf-8")
                    target_audit = SearchReadinessParser()
                    target_audit.feed(target_source)
                    target_audit.close()
                if unquote(parsed.fragment) not in target_audit.ids:
                    raise RuntimeError(
                        f"Broken internal anchor on {source_route}: {href} "
                        f"(missing id {unquote(parsed.fragment)} on {target_route})"
                    )

    # Only the intended, indexable routes may be listed in the sitemap.
    index_root = ET.parse(DIST / "sitemap.xml").getroot()
    sitemap_ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    listed_sitemaps = [node.text for node in index_root.findall("sm:sitemap/sm:loc", sitemap_ns)]
    expected_sitemaps = [f"{BASE_URL}/sitemap-home.xml", f"{BASE_URL}/sitemap-pages.xml"]
    if listed_sitemaps != expected_sitemaps:
        raise RuntimeError(f"Unexpected sitemap index entries: {listed_sitemaps}")

    home_root = ET.parse(DIST / "sitemap-home.xml").getroot()
    pages_root = ET.parse(DIST / "sitemap-pages.xml").getroot()
    listed_urls = (
        [node.text for node in home_root.findall("sm:url/sm:loc", sitemap_ns)]
        + [node.text for node in pages_root.findall("sm:url/sm:loc", sitemap_ns)]
    )
    expected_urls = [BASE_URL + route for route in PUBLIC_PATHS]
    if listed_urls != expected_urls:
        raise RuntimeError("Sitemap URLs do not exactly match the public indexable route list")

    legal_routes = {"/privacy/", "/terms/", "/licenses/"}
    for route in legal_routes:
        if route in page_audits and not any(value.startswith("noindex") for value in page_audits[route].robots):
            raise RuntimeError(f"Legal preview route must remain noindex: {route}")

    home_source = page_files["/"].read_text(encoding="utf-8")
    verification_tag = '<meta name="google-site-verification"'
    if home_source.count(verification_tag) != 1:
        raise RuntimeError("Google Search Console verification tag must appear exactly once on the homepage")

    print(
        f"Search-readiness audit passed: {len(PUBLIC_PATHS)} indexable pages, "
        f"{len(unique_titles)} unique titles, crawlable internal links, valid anchors and JSON-LD."
    )


def main() -> None:
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / "assets", DIST / "assets")
    if (ROOT / "data").exists():
        shutil.copytree(ROOT / "data", DIST / "data")
    if (ROOT / "repair").exists():
        shutil.copytree(ROOT / "repair", DIST / "repair")
    for path, page in PAGES.items():
        relative_path = Path("index.html") if path == "/" else Path(path.strip("/")) / "index.html"
        destination = DIST / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(page_html(path, page), encoding="utf-8")
    (DIST / "404.html").write_text(f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Page not found | Revora</title><link rel="icon" href="/assets/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="/assets/site.css"></head><body>{header("")}<main id="main"><section class="page-hero"><div class="wrap"><span class="eyebrow">404 · Page not found</span><h1>This page isn't here.</h1><p class="lead">The address may have changed or the page may not exist. Head back to Revora or explore the recovery guides.</p><p class="return-link"><a class="button button--dark" href="/">Return to Revora</a></p></div></section></main>{footer()}</body></html>''', encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE_URL}/sitemap.xml\n", encoding="utf-8")
    for key_file in ROOT.glob("*.txt"):
        if len(key_file.stem) == 32 and all(c in "0123456789abcdef" for c in key_file.stem):
            shutil.copy2(key_file, DIST / key_file.name)
    home_entries = []
    page_entries = []
    for path in PUBLIC_PATHS:
        entry = f'  <url><loc>{BASE_URL}{path}</loc><lastmod>{PAGE_REVIEWED_DATES.get(path, SITE_REVIEWED_DATE)}</lastmod>'
        if path == "/reference-video/watch/":
            entry += (
                '<video:video>'
                f'<video:thumbnail_loc>{BASE_URL}/assets/videos/revora-reference-video-thumbnail.jpg</video:thumbnail_loc>'
                '<video:title>How to Choose a Reference Video for MP4 and MOV Repair</video:title>'
                '<video:description>A 70-second guide to choosing a compatible healthy reference recording for MP4 and MOV repair, matching camera settings and understanding recovery limitations.</video:description>'
                f'<video:content_loc>{BASE_URL}/assets/videos/revora-reference-video.mp4</video:content_loc>'
                '<video:duration>70</video:duration>'
                '<video:publication_date>2026-12-24</video:publication_date>'
                '<video:family_friendly>yes</video:family_friendly>'
                '<video:requires_subscription>no</video:requires_subscription>'
                '<video:live>no</video:live>'
                '<video:tag>MP4 MOV video repair</video:tag>'
                '<video:tag>reference video</video:tag>'
                '</video:video>'
            )
        entry += '</url>'
        if path == "/":
            home_entries.append(entry)
        else:
            page_entries.append(entry)

    home_urls = "\n".join(home_entries)
    page_urls = "\n".join(page_entries)
    (DIST / "sitemap-home.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{home_urls}\n</urlset>\n',
        encoding="utf-8",
    )
    (DIST / "sitemap-pages.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">\n{page_urls}\n</urlset>\n',
        encoding="utf-8",
    )
    home_sitemap_lastmod = PAGE_REVIEWED_DATES.get("/", SITE_REVIEWED_DATE)
    pages_sitemap_lastmod = max(
        (PAGE_REVIEWED_DATES.get(path, SITE_REVIEWED_DATE) for path in PUBLIC_PATHS if path != "/"),
        default=SITE_REVIEWED_DATE,
    )
    (DIST / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'  <sitemap><loc>{BASE_URL}/sitemap-home.xml</loc><lastmod>{home_sitemap_lastmod}</lastmod></sitemap>\n'
        f'  <sitemap><loc>{BASE_URL}/sitemap-pages.xml</loc><lastmod>{pages_sitemap_lastmod}</lastmod></sitemap>\n'
        '</sitemapindex>\n',
        encoding="utf-8",
    )

    # Fail the deployment if generated output drifts from the source inputs.
    source_css = (ROOT / "assets" / "site.css").read_bytes()
    output_css = (DIST / "assets" / "site.css").read_bytes()
    if source_css != output_css:
        raise RuntimeError("Generated stylesheet differs from website/assets/site.css")

    sitemap_ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9", "video": "http://www.google.com/schemas/sitemap-video/1.1"}
    index_root = ET.parse(DIST / "sitemap.xml").getroot()
    index_locs = [node.text for node in index_root.findall("sm:sitemap/sm:loc", sitemap_ns)]
    expected_index = [f"{BASE_URL}/sitemap-home.xml", f"{BASE_URL}/sitemap-pages.xml"]
    if index_locs != expected_index:
        raise RuntimeError(f"Sitemap index mismatch: expected {expected_index}, found {index_locs}")

    home_root = ET.parse(DIST / "sitemap-home.xml").getroot()
    pages_root = ET.parse(DIST / "sitemap-pages.xml").getroot()
    sitemap_locs = (
        [node.text for node in home_root.findall("sm:url/sm:loc", sitemap_ns)]
        + [node.text for node in pages_root.findall("sm:url/sm:loc", sitemap_ns)]
    )
    expected_locs = [BASE_URL + path for path in PUBLIC_PATHS]
    if sitemap_locs != expected_locs:
        raise RuntimeError(f"Sitemap URL set/order mismatch: expected {len(expected_locs)}, found {len(sitemap_locs)}")

    video_entries = pages_root.findall("sm:url/video:video", sitemap_ns)
    if len(video_entries) != 1:
        raise RuntimeError(f"Expected one video sitemap entry, found {len(video_entries)}")

    for path in PUBLIC_PATHS:
        relative_path = Path("index.html") if path == "/" else Path(path.strip("/")) / "index.html"
        page_file = DIST / relative_path
        if not page_file.is_file():
            raise RuntimeError(f"Missing generated page: {page_file}")
        page_source = page_file.read_text(encoding="utf-8")
        canonical = BASE_URL + path
        if f'<link rel="canonical" href="{canonical}">' not in page_source:
            raise RuntimeError(f"Missing or incorrect canonical on {path}")
        if 'name="robots" content="index, follow' not in page_source:
            raise RuntimeError(f"Public page is not indexable: {path}")

    watch_page = (DIST / "reference-video" / "watch" / "index.html").read_text(encoding="utf-8")
    if "<video " not in watch_page or '"VideoObject"' not in watch_page:
        raise RuntimeError("Dedicated video watch page is missing its player or VideoObject schema")

    validate_search_ready_output()

    print(f"Validated {len(PUBLIC_PATHS)} indexable pages, 1 video sitemap entry, and source/dist CSS parity.")
    print(f"Generated {len(PAGES)} static pages in {DIST}; {len(PUBLIC_PATHS)} indexable URLs; base URL {BASE_URL}")


if __name__ == "__main__":
    main()
