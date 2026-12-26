// web/src/storage/opfs.ts
var DEFAULT_CHUNK_BYTES = 4 * 1024 * 1024;
async function resolveFileHandle(relativePath, create = false) {
  const parts = relativePath.split("/").filter(Boolean);
  if (parts.length === 0) {
    throw new Error("Invalid OPFS path.");
  }
  let dir = await navigator.storage.getDirectory();
  for (let i = 0; i < parts.length - 1; i++) {
    dir = await dir.getDirectoryHandle(parts[i], { create });
  }
  return dir.getFileHandle(parts[parts.length - 1], { create });
}

// web/src/verification/mp4_demux.ts
function readU32BE(buf, off) {
  return (buf[off] << 24 | buf[off + 1] << 16 | buf[off + 2] << 8 | buf[off + 3]) >>> 0;
}
function readU16BE(buf, off) {
  return buf[off] << 8 | buf[off + 1];
}
function readU64BE(buf, off) {
  const hi = readU32BE(buf, off);
  const lo = readU32BE(buf, off + 4);
  return hi * 4294967296 + lo;
}
function fourcc(buf, off) {
  return String.fromCharCode(buf[off], buf[off + 1], buf[off + 2], buf[off + 3]);
}
function findChildBoxes(buf, start, end) {
  const out = [];
  let pos = start;
  while (pos + 8 <= end) {
    let size = readU32BE(buf, pos);
    const kind = fourcc(buf, pos + 4);
    let hdr = 8;
    if (size === 1) {
      if (pos + 16 > end) break;
      size = readU64BE(buf, pos + 8);
      hdr = 16;
    } else if (size === 0) {
      size = end - pos;
    }
    if (size < hdr || pos + size > end) break;
    out.push({ kind, start: pos, end: pos + size, dataStart: pos + hdr });
    pos += size;
  }
  return out;
}
function parseEsdsAudioConfig(esds, start, end) {
  for (let i = start + 4; i + 2 < end; i++) {
    if (esds[i] === 5) {
      let len = esds[i + 1];
      let off = i + 2;
      if (len & 128) {
        let val = 0;
        let j = i + 1;
        while (j < end && esds[j] & 128) {
          val = val << 7 | esds[j] & 127;
          j++;
        }
        if (j < end) {
          val = val << 7 | esds[j] & 127;
          len = val;
          off = j + 1;
        }
      }
      if (len > 0 && off + len <= end) {
        return esds.slice(off, off + len);
      }
    }
  }
  return null;
}
function parseTrack(moov, trakStart, trakEnd) {
  const trakChildren = findChildBoxes(moov, trakStart, trakEnd);
  const tkhd = trakChildren.find((b) => b.kind === "tkhd");
  let trackId;
  if (tkhd && tkhd.end - tkhd.dataStart >= 16) {
    const tkhdVer = moov[tkhd.dataStart];
    trackId = readU32BE(moov, tkhd.dataStart + (tkhdVer === 1 ? 20 : 12));
  }
  const mdia = trakChildren.find((b) => b.kind === "mdia");
  if (!mdia) return null;
  const mdiaChildren = findChildBoxes(moov, mdia.dataStart, mdia.end);
  const mdhd = mdiaChildren.find((b) => b.kind === "mdhd");
  const hdlr = mdiaChildren.find((b) => b.kind === "hdlr");
  const minf = mdiaChildren.find((b) => b.kind === "minf");
  if (!mdhd || !hdlr || !minf) return null;
  const handler = fourcc(moov, hdlr.dataStart + 8);
  if (handler !== "vide" && handler !== "soun") return null;
  const mdhdVer = moov[mdhd.dataStart];
  const timescale = mdhdVer === 1 ? readU32BE(moov, mdhd.dataStart + 20) : readU32BE(moov, mdhd.dataStart + 12);
  if (!timescale) return null;
  const minfChildren = findChildBoxes(moov, minf.dataStart, minf.end);
  const stbl = minfChildren.find((b) => b.kind === "stbl");
  if (!stbl) return null;
  const stblChildren = findChildBoxes(moov, stbl.dataStart, stbl.end);
  const stsd = stblChildren.find((b) => b.kind === "stsd");
  const stts = stblChildren.find((b) => b.kind === "stts");
  const stsc = stblChildren.find((b) => b.kind === "stsc");
  const stsz = stblChildren.find((b) => b.kind === "stsz");
  const stco = stblChildren.find((b) => b.kind === "stco");
  const co64 = stblChildren.find((b) => b.kind === "co64");
  const stss = stblChildren.find((b) => b.kind === "stss");
  if (!stsd || !stts || !stsc || !stsz || !stco && !co64) return null;
  const entryStart = stsd.dataStart + 8;
  if (entryStart + 8 > stsd.end) return null;
  const entrySize = readU32BE(moov, entryStart);
  const codecTag = fourcc(moov, entryStart + 4);
  const entryEnd = Math.min(stsd.end, entryStart + entrySize);
  let width = 0;
  let height = 0;
  let sampleRate = 48e3;
  let channels = 2;
  let description = null;
  let codecString = null;
  if (handler === "vide" && entryStart + 86 <= entryEnd) {
    width = readU16BE(moov, entryStart + 32);
    height = readU16BE(moov, entryStart + 34);
    const subBoxes = findChildBoxes(moov, entryStart + 86, entryEnd);
    const avcC = subBoxes.find((b) => b.kind === "avcC");
    const hvcC = subBoxes.find((b) => b.kind === "hvcC");
    if (avcC && avcC.end - avcC.dataStart >= 4) {
      description = moov.slice(avcC.dataStart, avcC.end);
      const prof = description[1].toString(16).padStart(2, "0");
      const compat = description[2].toString(16).padStart(2, "0");
      const level = description[3].toString(16).padStart(2, "0");
      codecString = `avc1.${prof}${compat}${level}`;
    } else if (hvcC && hvcC.end - hvcC.dataStart >= 13) {
      description = moov.slice(hvcC.dataStart, hvcC.end);
      codecString = "hvc1.1.6.L93.B0";
    }
  } else if (handler === "soun" && entryStart + 36 <= entryEnd) {
    channels = readU16BE(moov, entryStart + 24) || 2;
    sampleRate = readU32BE(moov, entryStart + 32) >>> 16 || 48e3;
    const subBoxes = findChildBoxes(moov, entryStart + 36, entryEnd);
    const esds = subBoxes.find((b) => b.kind === "esds");
    if (esds) {
      description = parseEsdsAudioConfig(moov, esds.dataStart, esds.end);
      codecString = "mp4a.40.2";
    }
  }
  const sampleSizeUniform = readU32BE(moov, stsz.dataStart + 4);
  const sampleCount = readU32BE(moov, stsz.dataStart + 8);
  const sampleSizes = new Array(sampleCount);
  if (sampleSizeUniform > 0) {
    sampleSizes.fill(sampleSizeUniform);
  } else {
    for (let i = 0; i < sampleCount; i++) {
      sampleSizes[i] = readU32BE(moov, stsz.dataStart + 12 + i * 4);
    }
  }
  const chunkOffsets = [];
  if (stco) {
    const cnt = readU32BE(moov, stco.dataStart + 4);
    for (let i = 0; i < cnt; i++) {
      chunkOffsets.push(readU32BE(moov, stco.dataStart + 8 + i * 4));
    }
  } else if (co64) {
    const cnt = readU32BE(moov, co64.dataStart + 4);
    for (let i = 0; i < cnt; i++) {
      chunkOffsets.push(readU64BE(moov, co64.dataStart + 8 + i * 8));
    }
  }
  const stscCount = readU32BE(moov, stsc.dataStart + 4);
  const stscEntries = [];
  for (let i = 0; i < stscCount; i++) {
    const base = stsc.dataStart + 8 + i * 12;
    stscEntries.push({
      firstChunk: readU32BE(moov, base),
      samplesPerChunk: readU32BE(moov, base + 4)
    });
  }
  const sampleOffsets = new Array(sampleCount);
  let sIdx = 0;
  for (let cIdx = 0; cIdx < chunkOffsets.length && sIdx < sampleCount; cIdx++) {
    const chunkNum = cIdx + 1;
    let spc = stscEntries[0]?.samplesPerChunk ?? 1;
    for (let e = stscEntries.length - 1; e >= 0; e--) {
      if (chunkNum >= stscEntries[e].firstChunk) {
        spc = stscEntries[e].samplesPerChunk;
        break;
      }
    }
    let off = chunkOffsets[cIdx];
    for (let k = 0; k < spc && sIdx < sampleCount; k++) {
      sampleOffsets[sIdx] = off;
      off += sampleSizes[sIdx];
      sIdx++;
    }
  }
  const sttsCount = readU32BE(moov, stts.dataStart + 4);
  const sampleTimestampsUs = new Array(sampleCount);
  let tIdx = 0;
  let ticks = 0;
  for (let i = 0; i < sttsCount && tIdx < sampleCount; i++) {
    const base = stts.dataStart + 8 + i * 8;
    const cnt = readU32BE(moov, base);
    const delta = readU32BE(moov, base + 4);
    for (let j = 0; j < cnt && tIdx < sampleCount; j++) {
      sampleTimestampsUs[tIdx] = Math.round(ticks * 1e6 / timescale);
      ticks += delta;
      tIdx++;
    }
  }
  const syncSamples = /* @__PURE__ */ new Set();
  if (stss) {
    const cnt = readU32BE(moov, stss.dataStart + 4);
    for (let i = 0; i < cnt; i++) {
      syncSamples.add(readU32BE(moov, stss.dataStart + 8 + i * 4) - 1);
    }
  } else if (handler === "vide") {
    syncSamples.add(0);
  }
  return {
    trackId,
    handler,
    codecTag,
    codecString,
    description,
    timescale,
    width,
    height,
    sampleRate,
    channels,
    sampleOffsets,
    sampleSizes,
    sampleTimestampsUs,
    syncSamples
  };
}
function demuxOpfsMoov(file) {
  const total = file.size();
  let pos = 0;
  let moovOffset = -1;
  let moovSize = 0;
  while (pos + 8 <= total) {
    const hdr = file.readAt(pos, 16);
    if (hdr.length < 8) break;
    let size = readU32BE(hdr, 0);
    const kind = fourcc(hdr, 4);
    if (size === 1) {
      if (hdr.length < 16) break;
      size = readU64BE(hdr, 8);
    } else if (size === 0) {
      size = total - pos;
    }
    if (size < 8 || pos + size > total) break;
    if (kind === "moov") {
      moovOffset = pos;
      moovSize = size;
      break;
    }
    pos += size;
  }
  if (moovOffset < 0 || moovSize < 8 || moovSize > 64 * 1024 * 1024) {
    return null;
  }
  const moov = file.readAt(moovOffset, moovSize);
  if (moov.length < moovSize) return null;
  const children = findChildBoxes(moov, 8, moov.length);
  let video = null;
  let audio = null;
  for (const child of children) {
    if (child.kind !== "trak") continue;
    const t = parseTrack(moov, child.dataStart, child.end);
    if (!t) continue;
    if (t.handler === "vide" && !video) video = t;
    if (t.handler === "soun" && !audio) audio = t;
  }
  const mvex = children.find((c) => c.kind === "mvex");
  let fragmentLimitReached = false;
  let fragmentLimitReason;
  if (mvex && (video && video.sampleSizes.length === 0 || audio && audio.sampleSizes.length === 0)) {
    const res = parseFragmentedSamples(file, moov, mvex, video, audio);
    fragmentLimitReached = res.limitReached;
    fragmentLimitReason = res.limitReason;
  }
  return { video, audio, fragmentLimitReached, fragmentLimitReason };
}
var MAX_MOOF_BOXES = 512;
var MAX_MOOF_BYTES = 4 * 1024 * 1024;
function parseFragmentedSamples(file, moov, mvex, video, audio) {
  const defaults = /* @__PURE__ */ new Map();
  for (const b of findChildBoxes(moov, mvex.dataStart, mvex.end)) {
    if (b.kind !== "trex" || b.end - b.dataStart < 24) continue;
    const trackId = readU32BE(moov, b.dataStart + 4);
    const flags = readU32BE(moov, b.dataStart + 20);
    defaults.set(trackId, {
      duration: readU32BE(moov, b.dataStart + 12),
      size: readU32BE(moov, b.dataStart + 16),
      flags,
      hasExplicitFlags: flags !== 0
    });
  }
  const tracksById = /* @__PURE__ */ new Map();
  if (video?.trackId !== void 0 && video.sampleSizes.length === 0) {
    video.syncSamples.clear();
    tracksById.set(video.trackId, video);
  }
  if (audio?.trackId !== void 0 && audio.sampleSizes.length === 0) {
    tracksById.set(audio.trackId, audio);
  }
  if (tracksById.size === 0) return { limitReached: false };
  const trackCursorTicks = /* @__PURE__ */ new Map();
  const total = file.size();
  let pos = 0;
  let moofCount = 0;
  let limitReached = false;
  let limitReason;
  while (pos + 8 <= total) {
    const hdr = file.readAt(pos, 16);
    if (hdr.length < 8) break;
    let size = readU32BE(hdr, 0);
    const kind = fourcc(hdr, 4);
    let boxHdr = 8;
    if (size === 1) {
      if (hdr.length < 16) break;
      size = readU64BE(hdr, 8);
      boxHdr = 16;
    } else if (size === 0) {
      size = total - pos;
    }
    if (size < boxHdr || pos + size > total) break;
    if (kind === "moof") {
      if (moofCount >= MAX_MOOF_BOXES) {
        limitReached = true;
        limitReason = `Fragment parser limit reached (${MAX_MOOF_BOXES} moof boxes); remaining fragments were not verified.`;
        break;
      }
      if (size > MAX_MOOF_BYTES) {
        limitReached = true;
        limitReason = `Fragment box exceeds parser limit (${size} > ${MAX_MOOF_BYTES} bytes); remaining fragments were not verified.`;
        break;
      }
      moofCount++;
      const moof = file.readAt(pos, size);
      if (moof.length < size) break;
      let implicitBaseDataOffset = pos;
      for (const traf of findChildBoxes(moof, boxHdr, moof.length)) {
        if (traf.kind !== "traf") continue;
        const trafChildren = findChildBoxes(moof, traf.dataStart, traf.end);
        const tfhd = trafChildren.find((b) => b.kind === "tfhd");
        if (!tfhd || tfhd.end - tfhd.dataStart < 8) continue;
        const tfhdFlags = readU32BE(moof, tfhd.dataStart) & 16777215;
        const trackId = readU32BE(moof, tfhd.dataStart + 4);
        const track = tracksById.get(trackId);
        if (!track) continue;
        const trex = defaults.get(trackId) ?? {
          duration: 0,
          size: 0,
          flags: 0,
          hasExplicitFlags: false
        };
        let p = tfhd.dataStart + 8;
        let baseDataOffset = implicitBaseDataOffset;
        if (tfhdFlags & 1) {
          if (p + 8 > tfhd.end) continue;
          baseDataOffset = readU64BE(moof, p);
          p += 8;
        } else if (tfhdFlags & 131072) {
          baseDataOffset = pos;
        }
        if (tfhdFlags & 2) p += 4;
        let defDur = trex.duration;
        if (tfhdFlags & 8) {
          if (p + 4 > tfhd.end) continue;
          defDur = readU32BE(moof, p);
          p += 4;
        }
        let defSize = trex.size;
        if (tfhdFlags & 16) {
          if (p + 4 > tfhd.end) continue;
          defSize = readU32BE(moof, p);
          p += 4;
        }
        let defFlags = trex.flags;
        let hasDefFlags = trex.hasExplicitFlags;
        if (tfhdFlags & 32) {
          if (p + 4 > tfhd.end) continue;
          defFlags = readU32BE(moof, p);
          hasDefFlags = true;
          p += 4;
        }
        const tfdt = trafChildren.find((b) => b.kind === "tfdt");
        let curTicks = trackCursorTicks.get(trackId) ?? 0;
        if (tfdt && tfdt.end - tfdt.dataStart >= 8) {
          const tfdtVer = moof[tfdt.dataStart];
          if (tfdtVer === 1 && tfdt.end - tfdt.dataStart >= 12) {
            curTicks = readU64BE(moof, tfdt.dataStart + 4);
          } else {
            curTicks = readU32BE(moof, tfdt.dataStart + 4);
          }
        }
        let nextOff = baseDataOffset;
        for (const trun of trafChildren) {
          if (trun.kind !== "trun" || trun.end - trun.dataStart < 8) continue;
          const trunVer = moof[trun.dataStart];
          const trunFlags = readU32BE(moof, trun.dataStart) & 16777215;
          const count = readU32BE(moof, trun.dataStart + 4);
          if (count > 1e6) break;
          let tp = trun.dataStart + 8;
          let dataOff = nextOff;
          if (trunFlags & 1) {
            if (tp + 4 > trun.end) break;
            const signedOff = readU32BE(moof, tp) | 0;
            dataOff = baseDataOffset + signedOff;
            if (dataOff < 0 || dataOff > total) break;
            tp += 4;
          }
          let firstFlags = null;
          if (trunFlags & 4) {
            if (tp + 4 > trun.end) break;
            firstFlags = readU32BE(moof, tp);
            tp += 4;
          }
          let off = dataOff;
          for (let i = 0; i < count; i++) {
            let sDur = defDur;
            if (trunFlags & 256) {
              if (tp + 4 > trun.end) break;
              sDur = readU32BE(moof, tp);
              tp += 4;
            }
            let sSize = defSize;
            if (trunFlags & 512) {
              if (tp + 4 > trun.end) break;
              sSize = readU32BE(moof, tp);
              tp += 4;
            }
            let sFlags = i === 0 && firstFlags !== null ? firstFlags : defFlags;
            let hasExplicitSampleFlags = i === 0 && firstFlags !== null || hasDefFlags;
            if (trunFlags & 1024) {
              if (tp + 4 > trun.end) break;
              sFlags = readU32BE(moof, tp);
              hasExplicitSampleFlags = true;
              tp += 4;
            }
            let cto = 0;
            if (trunFlags & 2048) {
              if (tp + 4 > trun.end) break;
              const rawCto = readU32BE(moof, tp);
              cto = trunVer === 1 ? rawCto | 0 : rawCto;
              tp += 4;
            }
            if (sSize === 0 || off < 0 || off + sSize > total) break;
            const sampleIdx = track.sampleSizes.length;
            const ptsTicks = curTicks + cto;
            track.sampleOffsets.push(off);
            track.sampleSizes.push(sSize);
            track.sampleTimestampsUs.push(Math.round(ptsTicks * 1e6 / track.timescale));
            if (track.handler === "vide" && hasExplicitSampleFlags && (sFlags & 65536) === 0) {
              track.syncSamples.add(sampleIdx);
            }
            off += sSize;
            curTicks += sDur;
          }
          nextOff = off;
        }
        implicitBaseDataOffset = nextOff;
        trackCursorTicks.set(trackId, curTicks);
      }
    }
    pos += size;
  }
  return { limitReached, limitReason };
}

// web/src/verification/webcodecs.ts
function selectSampleIndices(track, maxPerSegment = 5) {
  const total = track.sampleSizes.length;
  if (total === 0) return [];
  const syncs = Array.from(track.syncSamples).sort((a, b) => a - b);
  const anchors = [];
  if (syncs.length > 0) {
    anchors.push(syncs[0]);
    if (syncs.length >= 2) anchors.push(syncs[Math.floor(syncs.length / 2)]);
    if (syncs.length >= 3) anchors.push(syncs[syncs.length - 1]);
  } else {
    anchors.push(0);
    if (total > 10) anchors.push(Math.floor(total / 2));
    if (total > 20) anchors.push(Math.max(0, total - maxPerSegment));
  }
  const chosen = /* @__PURE__ */ new Set();
  for (const anchor of anchors) {
    for (let i = anchor; i < Math.min(total, anchor + maxPerSegment); i++) {
      chosen.add(i);
    }
  }
  return Array.from(chosen).sort((a, b) => a - b);
}
async function decodeVideoSamples(file, track) {
  if (typeof VideoDecoder === "undefined" || !track.codecString) {
    return {
      supported: false,
      decodedCount: 0,
      attemptedCount: 0,
      timestampsUs: [],
      timestampsNonDecreasing: true,
      errors: []
    };
  }
  const config = {
    codec: track.codecString,
    codedWidth: track.width > 0 ? track.width : void 0,
    codedHeight: track.height > 0 ? track.height : void 0,
    description: track.description ?? void 0
  };
  let sup;
  try {
    sup = await VideoDecoder.isConfigSupported(config);
  } catch {
    return {
      supported: false,
      decodedCount: 0,
      attemptedCount: 0,
      timestampsUs: [],
      timestampsNonDecreasing: true,
      errors: []
    };
  }
  if (!sup.supported) {
    return {
      supported: false,
      decodedCount: 0,
      attemptedCount: 0,
      timestampsUs: [],
      timestampsNonDecreasing: true,
      errors: []
    };
  }
  const indices = selectSampleIndices(track, 4);
  const errors = [];
  const timestampsUs = [];
  let decodedCount = 0;
  const decoder = new VideoDecoder({
    output: (frame) => {
      decodedCount++;
      timestampsUs.push(frame.timestamp);
      frame.close();
    },
    error: (err) => {
      errors.push(err.message || String(err));
    }
  });
  try {
    decoder.configure(config);
    for (const idx of indices) {
      const off = track.sampleOffsets[idx];
      const sz = track.sampleSizes[idx];
      if (!sz || off < 0) continue;
      const data = file.readAt(off, sz);
      if (data.length < sz) {
        errors.push(`Truncated video sample ${idx} at offset ${off}`);
        break;
      }
      const isKey = track.syncSamples.has(idx);
      decoder.decode(
        new EncodedVideoChunk({
          type: isKey ? "key" : "delta",
          timestamp: track.sampleTimestampsUs[idx] ?? idx * 33333,
          data
        })
      );
    }
    await decoder.flush();
  } catch (err) {
    errors.push(err instanceof Error ? err.message : String(err));
  } finally {
    try {
      if (decoder.state !== "closed") decoder.close();
    } catch {
    }
  }
  let nonDecreasing = true;
  for (let i = 1; i < timestampsUs.length; i++) {
    if (timestampsUs[i] < timestampsUs[i - 1]) {
      nonDecreasing = false;
      break;
    }
  }
  return {
    supported: true,
    decodedCount,
    attemptedCount: indices.length,
    timestampsUs,
    timestampsNonDecreasing: nonDecreasing,
    errors
  };
}
async function decodeAudioSamples(file, track) {
  if (typeof AudioDecoder === "undefined" || !track.codecString) {
    return {
      supported: false,
      decodedCount: 0,
      attemptedCount: 0,
      timestampsUs: [],
      timestampsNonDecreasing: true,
      errors: []
    };
  }
  const config = {
    codec: track.codecString,
    sampleRate: track.sampleRate > 0 ? track.sampleRate : 48e3,
    numberOfChannels: track.channels > 0 ? track.channels : 2,
    description: track.description ?? void 0
  };
  let sup;
  try {
    sup = await AudioDecoder.isConfigSupported(config);
  } catch {
    return {
      supported: false,
      decodedCount: 0,
      attemptedCount: 0,
      timestampsUs: [],
      timestampsNonDecreasing: true,
      errors: []
    };
  }
  if (!sup.supported) {
    return {
      supported: false,
      decodedCount: 0,
      attemptedCount: 0,
      timestampsUs: [],
      timestampsNonDecreasing: true,
      errors: []
    };
  }
  const total = track.sampleSizes.length;
  const indices = [];
  for (let i = 0; i < Math.min(5, total); i++) indices.push(i);
  if (total > 10) {
    const mid = Math.floor(total / 2);
    for (let i = mid; i < Math.min(total, mid + 3); i++) indices.push(i);
  }
  const errors = [];
  const timestampsUs = [];
  let decodedCount = 0;
  const decoder = new AudioDecoder({
    output: (audioData) => {
      decodedCount++;
      timestampsUs.push(audioData.timestamp);
      audioData.close();
    },
    error: (err) => {
      errors.push(err.message || String(err));
    }
  });
  try {
    decoder.configure(config);
    for (const idx of indices) {
      const off = track.sampleOffsets[idx];
      const sz = track.sampleSizes[idx];
      if (!sz || off < 0) continue;
      const data = file.readAt(off, sz);
      if (data.length < sz) break;
      decoder.decode(
        new EncodedAudioChunk({
          type: "key",
          timestamp: track.sampleTimestampsUs[idx] ?? idx * 21333,
          data
        })
      );
    }
    await decoder.flush();
  } catch (err) {
    errors.push(err instanceof Error ? err.message : String(err));
  } finally {
    try {
      if (decoder.state !== "closed") decoder.close();
    } catch {
    }
  }
  return {
    supported: true,
    decodedCount,
    attemptedCount: indices.length,
    timestampsUs,
    timestampsNonDecreasing: true,
    errors
  };
}

// web/src/verification/verify.ts
async function verifyOpfsFile(file, filename, rawDiag, recoveryPartial) {
  const t0 = performance.now();
  const outputSizeBytes = file.size();
  const warnings = [];
  const unsupportedFeatures = [];
  const decoderErrors = [];
  if (outputSizeBytes <= 0) {
    return {
      status: "invalid_output",
      filename,
      outputSizeBytes: 0,
      containerFormat: null,
      videoStream: null,
      audioStream: null,
      decodedVideoFrames: 0,
      decodedAudioChunks: 0,
      sampledTimestamps: [],
      coverage: "none",
      decoderErrors: ["Output file is empty (0 bytes)."],
      unsupportedFeatures: [],
      warnings: [],
      method: "opfs_mp4_demux+webcodecs_decode",
      durationMs: Math.round(performance.now() - t0),
      explanation: "The output file is empty and cannot be played."
    };
  }
  if (!rawDiag.ok || !rawDiag.diagnosis || rawDiag.status === "unsupported") {
    return {
      status: "invalid_output",
      filename,
      outputSizeBytes,
      containerFormat: rawDiag.format !== "unknown" ? rawDiag.format : null,
      videoStream: null,
      audioStream: null,
      decodedVideoFrames: 0,
      decodedAudioChunks: 0,
      sampledTimestamps: [],
      coverage: "metadata_only",
      decoderErrors: [rawDiag.detected_problem || "Container could not be parsed."],
      unsupportedFeatures: [],
      warnings: [],
      method: "opfs_mp4_demux+webcodecs_decode",
      durationMs: Math.round(performance.now() - t0),
      explanation: "The output container is structurally invalid or unrecognized."
    };
  }
  const d = rawDiag.diagnosis;
  const tracks = d.mp4?.tracks ?? [];
  const vTrackMeta = tracks.find((t) => t.handler === "vide");
  const aTrackMeta = tracks.find((t) => t.handler === "soun");
  const videoStream = d.video ? {
    codec: d.video.codec ?? vTrackMeta?.codec ?? null,
    width: d.video.width ?? null,
    height: d.video.height ?? null,
    fps: d.video.fps ?? null,
    durationSeconds: vTrackMeta?.seconds ?? null
  } : null;
  let audioCodec = null;
  let audioRate = null;
  let audioChannels = null;
  if (typeof d.audio === "string") {
    audioCodec = d.audio;
  } else if (d.audio && typeof d.audio === "object") {
    audioCodec = d.audio.codec ?? null;
    audioRate = d.audio.sample_rate ?? null;
    audioChannels = d.audio.channels ?? null;
  } else if (aTrackMeta?.codec) {
    audioCodec = aTrackMeta.codec;
  }
  const audioStream = audioCodec ? {
    codec: audioCodec,
    sampleRate: audioRate,
    channels: audioChannels,
    durationSeconds: aTrackMeta?.seconds ?? null
  } : null;
  if (!videoStream) {
    return {
      status: "invalid_output",
      filename,
      outputSizeBytes,
      containerFormat: d.container ?? rawDiag.format,
      videoStream: null,
      audioStream,
      decodedVideoFrames: 0,
      decodedAudioChunks: 0,
      sampledTimestamps: [],
      coverage: "metadata_only",
      decoderErrors: ["No video stream found in output container."],
      unsupportedFeatures: [],
      warnings: [],
      method: "opfs_mp4_demux+webcodecs_decode",
      durationMs: Math.round(performance.now() - t0),
      explanation: "No video track was found in the output file."
    };
  }
  const moovOk = d.mp4?.moov === "present";
  if (!moovOk || rawDiag.status !== "healthy") {
    return {
      status: "invalid_output",
      filename,
      outputSizeBytes,
      containerFormat: d.container ?? rawDiag.format,
      videoStream,
      audioStream,
      decodedVideoFrames: 0,
      decodedAudioChunks: 0,
      sampledTimestamps: [],
      coverage: "metadata_only",
      decoderErrors: [rawDiag.detected_problem || "Container index is missing or incomplete."],
      unsupportedFeatures: [],
      warnings: [],
      method: "opfs_mp4_demux+webcodecs_decode",
      durationMs: Math.round(performance.now() - t0),
      explanation: rawDiag.detected_problem || "The output container has structural errors."
    };
  }
  const demuxed = demuxOpfsMoov(file);
  if (demuxed?.fragmentLimitReached) {
    const reason = demuxed.fragmentLimitReason || "Fragment parser limit reached; incomplete coverage.";
    warnings.push(reason);
    unsupportedFeatures.push(reason);
  }
  if (!demuxed || !demuxed.video) {
    return {
      status: "inconclusive",
      filename,
      outputSizeBytes,
      containerFormat: d.container ?? rawDiag.format,
      videoStream,
      audioStream,
      decodedVideoFrames: 0,
      decodedAudioChunks: 0,
      sampledTimestamps: [],
      coverage: "metadata_only",
      decoderErrors: [],
      unsupportedFeatures: ["Container sample tables could not be demuxed for WebCodecs."],
      warnings: [],
      method: "opfs_mp4_demux+webcodecs_decode",
      durationMs: Math.round(performance.now() - t0),
      explanation: "The container is structurally valid, but samples could not be extracted for decoding."
    };
  }
  const vRes = await decodeVideoSamples(file, demuxed.video);
  let decodedAudioChunks = 0;
  if (demuxed.audio) {
    const aRes = await decodeAudioSamples(file, demuxed.audio);
    if (!aRes.supported) {
      warnings.push(`Audio codec '${audioStream?.codec ?? demuxed.audio.codecTag}' is unsupported by WebCodecs.`);
    } else if (aRes.errors.length > 0 && aRes.decodedCount === 0) {
      warnings.push(`Audio decode failed: ${aRes.errors[0]}`);
    } else {
      decodedAudioChunks = aRes.decodedCount;
    }
  }
  decoderErrors.push(...vRes.errors);
  if (!vRes.timestampsNonDecreasing) {
    warnings.push("Decoded video frame timestamps were not strictly non-decreasing.");
  }
  let status;
  let explanation;
  let coverage = "metadata_only";
  if (!vRes.supported) {
    unsupportedFeatures.push(
      `Video codec '${videoStream.codec ?? demuxed.video.codecTag}' is unsupported by WebCodecs.`
    );
    status = "inconclusive";
    explanation = "The video container is structurally valid, but the codec is unsupported by this browser's WebCodecs decoder.";
  } else if (vRes.decodedCount === 0) {
    status = "invalid_output";
    explanation = vRes.errors[0] || "WebCodecs could not decode any video frames from the output.";
  } else {
    coverage = "sampled";
    status = "partially_validated";
    if (recoveryPartial || vRes.errors.length > 0) {
      explanation = `Sampled ${vRes.decodedCount} video frame(s) decoded successfully, but the full stream was not decoded or partial damage remains.`;
    } else {
      explanation = `The video container is valid and ${vRes.decodedCount} sampled video frame(s) (beginning, middle, end) decoded successfully.`;
    }
  }
  return {
    status,
    filename,
    outputSizeBytes,
    containerFormat: d.container ?? rawDiag.format,
    videoStream,
    audioStream,
    decodedVideoFrames: vRes.decodedCount,
    decodedAudioChunks,
    sampledTimestamps: vRes.timestampsUs,
    coverage,
    decoderErrors,
    unsupportedFeatures,
    warnings,
    method: "opfs_mp4_demux+webcodecs_decode",
    durationMs: Math.round(performance.now() - t0),
    explanation
  };
}

// web/src/workers/recovery.worker.ts
var handles = /* @__PURE__ */ new Map();
var nextHandleId = 1;
var wasmMod = null;
var cancelView = null;
var lastProgress = {
  stage: "idle",
  done: 0,
  total: 0
};
globalThis.__opfs_cancelled = () => {
  if (!cancelView) return false;
  return Atomics.load(cancelView, 0) !== 0;
};
globalThis.__opfs_size = (id) => {
  const h = handles.get(id);
  return h ? h.getSize() : 0;
};
globalThis.__opfs_read_at = (id, offset, buf) => {
  const h = handles.get(id);
  if (!h) return -1;
  try {
    return h.read(buf, { at: offset });
  } catch {
    return -1;
  }
};
globalThis.__opfs_write_at = (id, offset, buf) => {
  const h = handles.get(id);
  if (!h) return -1;
  try {
    return h.write(buf, { at: offset });
  } catch {
    return -1;
  }
};
globalThis.__opfs_flush = (id) => {
  const h = handles.get(id);
  if (!h) return -1;
  try {
    h.flush();
    return 0;
  } catch {
    return -1;
  }
};
globalThis.__opfs_progress = (stage, done, total) => {
  lastProgress = { stage, done, total };
  self.postMessage({ type: "PROGRESS", progress: lastProgress });
};
async function ensureWasm() {
  if (!wasmMod) {
    const mod = await import("./wasm/footagefix_wasm.js");
    await mod.default();
    mod.initialize();
    wasmMod = mod;
  }
  return wasmMod;
}
async function openSync(path, create) {
  const fh = await resolveFileHandle(path, create);
  const sync = await fh.createSyncAccessHandle();
  const id = nextHandleId++;
  handles.set(id, sync);
  return id;
}
function closeSync(id, shouldFlush = true) {
  const h = handles.get(id);
  if (!h) return null;
  let errMsg = null;
  try {
    if (shouldFlush) h.flush();
  } catch (e) {
    errMsg = `flush error: ${e instanceof Error ? e.message : String(e)}`;
  }
  try {
    h.close();
  } catch (e) {
    const cErr = `close error: ${e instanceof Error ? e.message : String(e)}`;
    errMsg = errMsg ? `${errMsg}; ${cErr}` : cErr;
  }
  handles.delete(id);
  return errMsg;
}
async function removeOutputEntry(path) {
  try {
    const parts = path.split("/").filter(Boolean);
    const name = parts.pop();
    if (!name) return { removed: false, existsAfter: false, error: "Invalid output path" };
    let dir = await navigator.storage.getDirectory();
    for (const part of parts) {
      dir = await dir.getDirectoryHandle(part, { create: false });
    }
    await dir.removeEntry(name);
    let existsAfter = false;
    try {
      await dir.getFileHandle(name, { create: false });
      existsAfter = true;
    } catch {
      existsAfter = false;
    }
    return { removed: !existsAfter, existsAfter, error: existsAfter ? "Entry still exists after removeEntry" : null };
  } catch (e) {
    return { removed: false, existsAfter: true, error: e instanceof Error ? e.message : String(e) };
  }
}
self.onmessage = async (ev) => {
  const { id, type, payload } = ev.data || {};
  try {
    if (type === "INITIALIZE") {
      const mod = await ensureWasm();
      const info = JSON.parse(mod.get_engine_info());
      self.postMessage({ id, ok: true, result: { initialized: true, info } });
    } else if (type === "CHECK_REFERENCE") {
      const mod = await ensureWasm();
      const inId = await openSync(payload.inputPath, false);
      const refId = await openSync(payload.referencePath, false);
      try {
        const resStr = mod.check_reference_opfs(inId, refId, payload.filename || "input.mp4");
        self.postMessage({ id, ok: true, result: JSON.parse(resStr) });
      } finally {
        closeSync(inId, false);
        closeSync(refId, false);
      }
    } else if (type === "DIAGNOSE") {
      const mod = await ensureWasm();
      const inId = await openSync(payload.inputPath, false);
      try {
        const resStr = mod.diagnose_opfs_file(inId, payload.filename || "input.mp4");
        self.postMessage({ id, ok: true, result: JSON.parse(resStr) });
      } finally {
        closeSync(inId);
      }
    } else if (type === "REPAIR") {
      const mod = await ensureWasm();
      cancelView = payload.cancelSab ? new Int32Array(payload.cancelSab) : null;
      const inId = await openSync(payload.inputPath, false);
      const outId = await openSync(payload.outputPath, true);
      const outHandle = handles.get(outId);
      outHandle.truncate(0);
      let refId = -1;
      if (payload.referencePath) {
        refId = await openSync(payload.referencePath, false);
      }
      let parsed = null;
      let elapsedMs = 0;
      const closeErrors = [];
      try {
        const t0 = performance.now();
        const resStr = mod.repair_opfs_file(
          inId,
          outId,
          refId,
          payload.filename || "input.mp4"
        );
        elapsedMs = Math.round(performance.now() - t0);
        parsed = JSON.parse(resStr);
      } finally {
        const shouldFlushOut = Boolean(parsed?.ok);
        const e1 = closeSync(inId, false);
        const e2 = closeSync(outId, shouldFlushOut);
        const e3 = refId >= 0 ? closeSync(refId, false) : null;
        if (e1) closeErrors.push(e1);
        if (e2) closeErrors.push(e2);
        if (e3) closeErrors.push(e3);
        handles.clear();
        cancelView = null;
      }
      let cleanup = {
        attempted: false,
        removed: false,
        existsAfter: false,
        closeErrors,
        error: null
      };
      if (!parsed?.ok && payload.outputPath) {
        const rm = await removeOutputEntry(payload.outputPath);
        cleanup = { attempted: true, removed: rm.removed, existsAfter: rm.existsAfter, closeErrors, error: rm.error };
      }
      self.postMessage({ id, ok: true, result: { ...parsed, elapsedMs, cleanup } });
    } else if (type === "VERIFY") {
      const mod = await ensureWasm();
      const targetId = await openSync(payload.outputPath, false);
      try {
        const h = handles.get(targetId);
        const diagStr = mod.diagnose_opfs_file(targetId, payload.filename || "recovered.mp4");
        const rawDiag = JSON.parse(diagStr);
        const opfsFile = {
          readAt: (offset, length) => {
            const total = h.getSize();
            if (offset < 0 || offset >= total || length <= 0) return new Uint8Array(0);
            const toRead = Math.min(length, total - offset);
            const buf = new Uint8Array(toRead);
            const n = h.read(buf, { at: offset });
            return n === toRead ? buf : buf.subarray(0, n);
          },
          writeAt: () => 0,
          size: () => h.getSize(),
          truncate: () => {
          },
          flush: () => {
          },
          close: () => {
          }
        };
        const report = await verifyOpfsFile(
          opfsFile,
          payload.filename || "recovered.mp4",
          rawDiag,
          Boolean(payload.recoveryPartial)
        );
        self.postMessage({ id, ok: true, result: report });
      } finally {
        closeSync(targetId);
      }
    } else if (type === "CANCEL") {
      if (wasmMod) wasmMod.cancel_repair();
      self.postMessage({ id, ok: true, result: { canceled: true } });
    } else if (type === "GET_PROGRESS") {
      self.postMessage({ id, ok: true, result: lastProgress });
    } else {
      throw new Error(`Unknown recovery worker message: ${type}`);
    }
  } catch (err) {
    self.postMessage({
      id,
      ok: false,
      error: err instanceof Error ? err.message : String(err)
    });
  }
};
