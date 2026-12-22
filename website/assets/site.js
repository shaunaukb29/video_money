(() => {
  const toggle = document.querySelector('[data-menu-toggle]');
  const nav = document.querySelector('[data-site-nav]');
  if (toggle && nav) {
    toggle.addEventListener('click', () => {
      const expanded = toggle.getAttribute('aria-expanded') === 'true';
      toggle.setAttribute('aria-expanded', String(!expanded));
      nav.classList.toggle('is-open', !expanded);
    });
    nav.addEventListener('click', (event) => {
      if (event.target.closest('a')) {
        nav.classList.remove('is-open');
        toggle.setAttribute('aria-expanded', 'false');
      }
    });
  }

  const input = document.getElementById('revora-video-file');
  const inspectButton = document.getElementById('revora-inspect-button');
  const resetButton = document.getElementById('revora-reset-button');
  const selected = document.getElementById('revora-selected-file');
  const result = document.getElementById('revora-inspection-result');
  if (!input || !inspectButton || !selected || !result) return;

  let selectedFile = null;
  let isInspecting = false;
  const MAX_BOXES = 2048;
  const formatBytes = (bytes) => {
    if (!Number.isFinite(bytes) || bytes < 0) return 'Unknown size';
    const units = ['B', 'KB', 'MB', 'GB', 'TB'];
    let value = bytes;
    let unit = 0;
    while (value >= 1024 && unit < units.length - 1) {
      value /= 1024;
      unit += 1;
    }
    return `${value.toFixed(unit === 0 ? 0 : 1)} ${units[unit]}`;
  };
  const showResult = (kind, heading, paragraphs) => {
    result.replaceChildren();
    result.className = `workspace-result workspace-result--${kind}`;
    const title = document.createElement('h3');
    title.textContent = heading;
    result.appendChild(title);
    for (const message of paragraphs) {
      const p = document.createElement('p');
      p.textContent = message;
      result.appendChild(p);
    }
    result.hidden = false;
  };
  const reset = () => {
    selectedFile = null;
    input.value = '';
    selected.textContent = '';
    selected.hidden = true;
    inspectButton.disabled = true;
    result.hidden = true;
    result.replaceChildren();
    result.className = 'workspace-result';
    if (resetButton) resetButton.hidden = true;
  };

  input.addEventListener('change', () => {
    if (isInspecting) return;
    const file = input.files && input.files[0];
    result.hidden = true;
    result.replaceChildren();
    if (!file) {
      reset();
      return;
    }
    const name = file.name || 'Selected video';
    const lowerName = name.toLowerCase();
    if (!lowerName.endsWith('.mp4') && !lowerName.endsWith('.mov')) {
      selectedFile = null;
      selected.textContent = 'Choose an MP4 or MOV file to continue.';
      selected.hidden = false;
      inspectButton.disabled = true;
      showResult('warning', 'File type not recognised', ['This pre-check accepts MP4 and MOV filenames. The extension alone does not prove that a file contains a valid video.']);
      return;
    }
    selectedFile = file;
    selected.textContent = `${name} · ${formatBytes(file.size)}`;
    selected.hidden = false;
    inspectButton.disabled = false;
    if (resetButton) resetButton.hidden = false;
  });

  if (resetButton) resetButton.addEventListener('click', () => {
    if (isInspecting) return;
    reset();
  });

  inspectButton.addEventListener('click', async () => {
    if (!selectedFile || isInspecting) return;
    const file = selectedFile;
    isInspecting = true;
    input.disabled = true;
    if (resetButton) resetButton.disabled = true;
    inspectButton.disabled = true;
    inspectButton.textContent = 'Inspecting headers…';
    result.hidden = true;
    try {
      const scan = await inspectIsoBmffTopLevelBoxes(file);
      const names = scan.boxes.map((box) => box.type);
      const uniqueNames = [...new Set(names)];
      const facts = [
        `File size: ${formatBytes(file.size)}.`,
        `Top-level boxes found: ${scan.boxes.length}${scan.limitReached ? ` (scan stopped at the safety limit of ${MAX_BOXES})` : ''}.`,
        `Box types: ${uniqueNames.length ? uniqueNames.join(', ') : 'none recognised'}.`,
      ];
      if (scan.malformed) {
        showResult('warning', 'The container structure could not be read completely', facts.concat(scan.malformedReason));
      } else if (!names.includes('ftyp')) {
        showResult('warning', 'No top-level ftyp box was found', facts.concat('The file may not be a conventional MP4/MOV container, may use a different layout, or may be damaged. This check cannot determine which explanation applies.'));
      } else if (names.includes('moof')) {
        showResult('warning', 'Fragmented MP4 structure detected', facts.concat('A moof box was found. Fragmented MP4 is outside the currently documented browser recovery test scope.'));
      } else if (!names.includes('moov') && names.includes('mdat')) {
        showResult('caution', 'No top-level moov box was found; mdat is present', facts.concat('This can be consistent with a missing movie index while media data remains in the file. It does not prove that the media samples are intact or recoverable. See the Moov atom guide.'));
      } else if (names.includes('moov') && names.includes('mdat')) {
        showResult('success', 'Key top-level boxes were found', facts.concat('The file contains ftyp, moov and mdat at the top level. This pre-check does not inspect track tables, decode frames, check audio/video sync or establish that the recording is playable.'));
      } else {
        showResult('warning', 'The expected box combination was not found', facts.concat('The file may use a different container layout or have structural damage. This pre-check cannot diagnose every MP4/MOV failure.'));
      }
      if (scan.limitReached) {
        const p = document.createElement('p');
        p.textContent = `The scan stopped after ${MAX_BOXES} boxes to keep inspection bounded.`;
        result.appendChild(p);
      }
    } catch (error) {
      showResult('warning', 'The file could not be inspected', [error instanceof Error ? error.message : 'An unexpected read error occurred.', 'The check reads small file-header ranges only and does not modify the selected file.']);
    } finally {
      isInspecting = false;
      input.disabled = false;
      if (resetButton) resetButton.disabled = false;
      inspectButton.disabled = !selectedFile;
      inspectButton.textContent = 'Inspect container structure';
    }
  });

  async function inspectIsoBmffTopLevelBoxes(file) {
    if (!Number.isFinite(file.size) || file.size < 8) {
      return { boxes: [], malformed: true, malformedReason: 'The file is too small to contain a standard top-level MP4/MOV box header.' };
    }
    const boxes = [];
    let offset = 0;
    let malformedReason = '';
    let limitReached = false;
    while (offset + 8 <= file.size && boxes.length < MAX_BOXES) {
      const headerBuffer = await file.slice(offset, Math.min(file.size, offset + 16)).arrayBuffer();
      if (headerBuffer.byteLength < 8) {
        malformedReason = 'A box header ended before its size and type fields could be read.';
        break;
      }
      const view = new DataView(headerBuffer);
      const size32 = view.getUint32(0, false);
      const bytes = new Uint8Array(headerBuffer, 4, 4);
      const type = String.fromCharCode(bytes[0], bytes[1], bytes[2], bytes[3]);
      let boxSize = size32;
      let headerSize = 8;
      if (size32 === 1) {
        if (headerBuffer.byteLength < 16 || typeof view.getBigUint64 !== 'function') {
          malformedReason = `The extended size for box ${type} could not be read in this browser.`;
          break;
        }
        const extended = view.getBigUint64(8, false);
        if (extended > BigInt(Number.MAX_SAFE_INTEGER)) {
          malformedReason = `Box ${type} declares a size too large for safe inspection.`;
          break;
        }
        boxSize = Number(extended);
        headerSize = 16;
      } else if (size32 === 0) {
        boxSize = file.size - offset;
      }
      if (!type || boxSize < headerSize) {
        malformedReason = `Box ${type || '(unknown)'} has an invalid size.`;
        break;
      }
      const remaining = file.size - offset;
      boxes.push({ type, offset, size: boxSize });
      if (boxSize > remaining) {
        malformedReason = `Box ${type} extends ${formatBytes(boxSize - remaining)} beyond the end of the file.`;
        break;
      }
      offset += boxSize;
      if (size32 === 0) break;
    }
    if (!malformedReason && offset < file.size && boxes.length >= MAX_BOXES) limitReached = true;
    if (!malformedReason && offset !== file.size) {
      malformedReason = `The box scan stopped at byte ${offset.toLocaleString()} of ${file.size.toLocaleString()}.`;
    }
    return { boxes, malformed: Boolean(malformedReason), malformedReason, limitReached };
  }
})();
