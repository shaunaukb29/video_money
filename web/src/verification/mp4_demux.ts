import type { RandomAccessFile } from "../storage/types";

export interface DemuxedTrack {
  trackId?: number;
  handler: "vide" | "soun";
  codecTag: string;
  codecString: string | null;
  description: Uint8Array | null;
  timescale: number;
  width: number;
  height: number;
  sampleRate: number;
  channels: number;
  sampleOffsets: number[];
  sampleSizes: number[];
  sampleTimestampsUs: number[];
  syncSamples: Set<number>;
}

export interface DemuxedContainer {
  video: DemuxedTrack | null;
  audio: DemuxedTrack | null;
  fragmentLimitReached?: boolean;
  fragmentLimitReason?: string;
}

function readU32BE(buf: Uint8Array, off: number): number {
  return ((buf[off] << 24) | (buf[off + 1] << 16) | (buf[off + 2] << 8) | buf[off + 3]) >>> 0;
}

function readU16BE(buf: Uint8Array, off: number): number {
  return (buf[off] << 8) | buf[off + 1];
}

function readU64BE(buf: Uint8Array, off: number): number {
  const hi = readU32BE(buf, off);
  const lo = readU32BE(buf, off + 4);
  return hi * 0x100000000 + lo;
}

function fourcc(buf: Uint8Array, off: number): string {
  return String.fromCharCode(buf[off], buf[off + 1], buf[off + 2], buf[off + 3]);
}

function findChildBoxes(buf: Uint8Array, start: number, end: number): Array<{ kind: string; start: number; end: number; dataStart: number }> {
  const out: Array<{ kind: string; start: number; end: number; dataStart: number }> = [];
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

function parseEsdsAudioConfig(esds: Uint8Array, start: number, end: number): Uint8Array | null {
  // Scan for DecoderSpecificInfo tag (0x05) inside esds
  for (let i = start + 4; i + 2 < end; i++) {
    if (esds[i] === 0x05) {
      let len = esds[i + 1];
      let off = i + 2;
      if (len & 0x80) {
        // Extended descriptor length
        let val = 0;
        let j = i + 1;
        while (j < end && (esds[j] & 0x80)) {
          val = (val << 7) | (esds[j] & 0x7f);
          j++;
        }
        if (j < end) {
          val = (val << 7) | (esds[j] & 0x7f);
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

function parseTrack(moov: Uint8Array, trakStart: number, trakEnd: number): DemuxedTrack | null {
  const trakChildren = findChildBoxes(moov, trakStart, trakEnd);
  const tkhd = trakChildren.find((b) => b.kind === "tkhd");
  let trackId: number | undefined;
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
  const timescale = mdhdVer === 1
    ? readU32BE(moov, mdhd.dataStart + 20)
    : readU32BE(moov, mdhd.dataStart + 12);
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
  if (!stsd || !stts || !stsc || !stsz || (!stco && !co64)) return null;

  // Parse stsd first entry
  const entryStart = stsd.dataStart + 8;
  if (entryStart + 8 > stsd.end) return null;
  const entrySize = readU32BE(moov, entryStart);
  const codecTag = fourcc(moov, entryStart + 4);
  const entryEnd = Math.min(stsd.end, entryStart + entrySize);

  let width = 0;
  let height = 0;
  let sampleRate = 48000;
  let channels = 2;
  let description: Uint8Array | null = null;
  let codecString: string | null = null;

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
    sampleRate = (readU32BE(moov, entryStart + 32) >>> 16) || 48000;
    const subBoxes = findChildBoxes(moov, entryStart + 36, entryEnd);
    const esds = subBoxes.find((b) => b.kind === "esds");
    if (esds) {
      description = parseEsdsAudioConfig(moov, esds.dataStart, esds.end);
      codecString = "mp4a.40.2";
    }
  }

  // Parse stsz
  const sampleSizeUniform = readU32BE(moov, stsz.dataStart + 4);
  const sampleCount = readU32BE(moov, stsz.dataStart + 8);
  const sampleSizes: number[] = new Array(sampleCount);
  if (sampleSizeUniform > 0) {
    sampleSizes.fill(sampleSizeUniform);
  } else {
    for (let i = 0; i < sampleCount; i++) {
      sampleSizes[i] = readU32BE(moov, stsz.dataStart + 12 + i * 4);
    }
  }

  // Parse stco / co64
  const chunkOffsets: number[] = [];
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

  // Parse stsc -> compute sampleOffsets
  const stscCount = readU32BE(moov, stsc.dataStart + 4);
  const stscEntries: Array<{ firstChunk: number; samplesPerChunk: number }> = [];
  for (let i = 0; i < stscCount; i++) {
    const base = stsc.dataStart + 8 + i * 12;
    stscEntries.push({
      firstChunk: readU32BE(moov, base),
      samplesPerChunk: readU32BE(moov, base + 4),
    });
  }

  const sampleOffsets: number[] = new Array(sampleCount);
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

  // Parse stts -> timestamps in microseconds
  const sttsCount = readU32BE(moov, stts.dataStart + 4);
  const sampleTimestampsUs: number[] = new Array(sampleCount);
  let tIdx = 0;
  let ticks = 0;
  for (let i = 0; i < sttsCount && tIdx < sampleCount; i++) {
    const base = stts.dataStart + 8 + i * 8;
    const cnt = readU32BE(moov, base);
    const delta = readU32BE(moov, base + 4);
    for (let j = 0; j < cnt && tIdx < sampleCount; j++) {
      sampleTimestampsUs[tIdx] = Math.round((ticks * 1_000_000) / timescale);
      ticks += delta;
      tIdx++;
    }
  }

  // Parse stss (sync samples, 1-based -> 0-based)
  const syncSamples = new Set<number>();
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
    syncSamples,
  };
}

/**
 * Read only top-level box headers and the `moov` box from OPFS `RandomAccessFile`.
 * Never loads `mdat` into memory.
 */
export function demuxOpfsMoov(file: RandomAccessFile): DemuxedContainer | null {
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
  let video: DemuxedTrack | null = null;
  let audio: DemuxedTrack | null = null;
  for (const child of children) {
    if (child.kind !== "trak") continue;
    const t = parseTrack(moov, child.dataStart, child.end);
    if (!t) continue;
    if (t.handler === "vide" && !video) video = t;
    if (t.handler === "soun" && !audio) audio = t;
  }

  const mvex = children.find((c) => c.kind === "mvex");
  let fragmentLimitReached = false;
  let fragmentLimitReason: string | undefined;
  if (mvex && ((video && video.sampleSizes.length === 0) || (audio && audio.sampleSizes.length === 0))) {
    const res = parseFragmentedSamples(file, moov, mvex, video, audio);
    fragmentLimitReached = res.limitReached;
    fragmentLimitReason = res.limitReason;
  }

  return { video, audio, fragmentLimitReached, fragmentLimitReason };
}

interface TrexDefaults {
  duration: number;
  size: number;
  flags: number;
  hasExplicitFlags: boolean;
}

const MAX_MOOF_BOXES = 512;
const MAX_MOOF_BYTES = 4 * 1024 * 1024;

function parseFragmentedSamples(
  file: RandomAccessFile,
  moov: Uint8Array,
  mvex: { dataStart: number; end: number },
  video: DemuxedTrack | null,
  audio: DemuxedTrack | null
): { limitReached: boolean; limitReason?: string } {
  const defaults = new Map<number, TrexDefaults>();
  for (const b of findChildBoxes(moov, mvex.dataStart, mvex.end)) {
    if (b.kind !== "trex" || b.end - b.dataStart < 24) continue;
    const trackId = readU32BE(moov, b.dataStart + 4);
    const flags = readU32BE(moov, b.dataStart + 20);
    defaults.set(trackId, {
      duration: readU32BE(moov, b.dataStart + 12),
      size: readU32BE(moov, b.dataStart + 16),
      flags,
      hasExplicitFlags: flags !== 0,
    });
  }

  const tracksById = new Map<number, DemuxedTrack>();
  if (video?.trackId !== undefined && video.sampleSizes.length === 0) {
    video.syncSamples.clear();
    tracksById.set(video.trackId, video);
  }
  if (audio?.trackId !== undefined && audio.sampleSizes.length === 0) {
    tracksById.set(audio.trackId, audio);
  }
  if (tracksById.size === 0) return { limitReached: false };

  const trackCursorTicks = new Map<number, number>();
  const total = file.size();
  let pos = 0;
  let moofCount = 0;
  let limitReached = false;
  let limitReason: string | undefined;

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

      // ISO/IEC 14496-12 §8.8.7.1: implicit base offset for a traf without
      // base-data-offset-present or default-base-is-moof is the end of the previous traf's data.
      let implicitBaseDataOffset = pos;

      for (const traf of findChildBoxes(moof, boxHdr, moof.length)) {
        if (traf.kind !== "traf") continue;
        const trafChildren = findChildBoxes(moof, traf.dataStart, traf.end);
        const tfhd = trafChildren.find((b) => b.kind === "tfhd");
        if (!tfhd || tfhd.end - tfhd.dataStart < 8) continue;

        const tfhdFlags = readU32BE(moof, tfhd.dataStart) & 0xffffff;
        const trackId = readU32BE(moof, tfhd.dataStart + 4);
        const track = tracksById.get(trackId);
        if (!track) continue;

        const trex = defaults.get(trackId) ?? {
          duration: 0,
          size: 0,
          flags: 0,
          hasExplicitFlags: false,
        };
        let p = tfhd.dataStart + 8;
        let baseDataOffset = implicitBaseDataOffset;
        if (tfhdFlags & 0x000001) {
          if (p + 8 > tfhd.end) continue;
          baseDataOffset = readU64BE(moof, p);
          p += 8;
        } else if (tfhdFlags & 0x020000) {
          baseDataOffset = pos;
        }
        if (tfhdFlags & 0x000002) p += 4; // sample_description_index
        let defDur = trex.duration;
        if (tfhdFlags & 0x000008) {
          if (p + 4 > tfhd.end) continue;
          defDur = readU32BE(moof, p);
          p += 4;
        }
        let defSize = trex.size;
        if (tfhdFlags & 0x000010) {
          if (p + 4 > tfhd.end) continue;
          defSize = readU32BE(moof, p);
          p += 4;
        }
        let defFlags = trex.flags;
        let hasDefFlags = trex.hasExplicitFlags;
        if (tfhdFlags & 0x000020) {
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
          const trunFlags = readU32BE(moof, trun.dataStart) & 0xffffff;
          const count = readU32BE(moof, trun.dataStart + 4);
          if (count > 1_000_000) break;
          let tp = trun.dataStart + 8;

          let dataOff = nextOff;
          if (trunFlags & 0x000001) {
            if (tp + 4 > trun.end) break;
            const signedOff = readU32BE(moof, tp) | 0;
            dataOff = baseDataOffset + signedOff;
            if (dataOff < 0 || dataOff > total) break;
            tp += 4;
          }
          let firstFlags: number | null = null;
          if (trunFlags & 0x000004) {
            if (tp + 4 > trun.end) break;
            firstFlags = readU32BE(moof, tp);
            tp += 4;
          }

          let off = dataOff;
          for (let i = 0; i < count; i++) {
            let sDur = defDur;
            if (trunFlags & 0x000100) {
              if (tp + 4 > trun.end) break;
              sDur = readU32BE(moof, tp);
              tp += 4;
            }
            let sSize = defSize;
            if (trunFlags & 0x000200) {
              if (tp + 4 > trun.end) break;
              sSize = readU32BE(moof, tp);
              tp += 4;
            }
            let sFlags = i === 0 && firstFlags !== null ? firstFlags : defFlags;
            let hasExplicitSampleFlags = (i === 0 && firstFlags !== null) || hasDefFlags;
            if (trunFlags & 0x000400) {
              if (tp + 4 > trun.end) break;
              sFlags = readU32BE(moof, tp);
              hasExplicitSampleFlags = true;
              tp += 4;
            }
            let cto = 0;
            if (trunFlags & 0x000800) {
              if (tp + 4 > trun.end) break;
              const rawCto = readU32BE(moof, tp);
              cto = trunVer === 1 ? (rawCto | 0) : rawCto;
              tp += 4;
            }

            if (sSize === 0 || off < 0 || off + sSize > total) break;
            const sampleIdx = track.sampleSizes.length;
            const ptsTicks = curTicks + cto;
            track.sampleOffsets.push(off);
            track.sampleSizes.push(sSize);
            track.sampleTimestampsUs.push(Math.round((ptsTicks * 1_000_000) / track.timescale));
            if (track.handler === "vide" && hasExplicitSampleFlags && (sFlags & 0x00010000) === 0) {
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
