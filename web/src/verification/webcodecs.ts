import type { RandomAccessFile } from "../storage/types";
import type { DemuxedTrack } from "./mp4_demux";

export interface SampleDecodeResult {
  supported: boolean;
  decodedCount: number;
  attemptedCount: number;
  timestampsUs: number[];
  timestampsNonDecreasing: boolean;
  errors: string[];
}

function selectSampleIndices(track: DemuxedTrack, maxPerSegment = 5): number[] {
  const total = track.sampleSizes.length;
  if (total === 0) return [];
  const syncs = Array.from(track.syncSamples).sort((a, b) => a - b);
  const anchors: number[] = [];

  if (syncs.length > 0) {
    anchors.push(syncs[0]);
    if (syncs.length >= 2) anchors.push(syncs[Math.floor(syncs.length / 2)]);
    if (syncs.length >= 3) anchors.push(syncs[syncs.length - 1]);
  } else {
    anchors.push(0);
    if (total > 10) anchors.push(Math.floor(total / 2));
    if (total > 20) anchors.push(Math.max(0, total - maxPerSegment));
  }

  const chosen = new Set<number>();
  for (const anchor of anchors) {
    for (let i = anchor; i < Math.min(total, anchor + maxPerSegment); i++) {
      chosen.add(i);
    }
  }
  return Array.from(chosen).sort((a, b) => a - b);
}

export async function decodeVideoSamples(
  file: RandomAccessFile,
  track: DemuxedTrack
): Promise<SampleDecodeResult> {
  if (typeof VideoDecoder === "undefined" || !track.codecString) {
    return {
      supported: false,
      decodedCount: 0,
      attemptedCount: 0,
      timestampsUs: [],
      timestampsNonDecreasing: true,
      errors: [],
    };
  }

  const config: VideoDecoderConfig = {
    codec: track.codecString,
    codedWidth: track.width > 0 ? track.width : undefined,
    codedHeight: track.height > 0 ? track.height : undefined,
    description: track.description ?? undefined,
  };

  let sup: VideoDecoderSupport;
  try {
    sup = await VideoDecoder.isConfigSupported(config);
  } catch {
    return {
      supported: false,
      decodedCount: 0,
      attemptedCount: 0,
      timestampsUs: [],
      timestampsNonDecreasing: true,
      errors: [],
    };
  }
  if (!sup.supported) {
    return {
      supported: false,
      decodedCount: 0,
      attemptedCount: 0,
      timestampsUs: [],
      timestampsNonDecreasing: true,
      errors: [],
    };
  }

  const indices = selectSampleIndices(track, 4);
  const errors: string[] = [];
  const timestampsUs: number[] = [];
  let decodedCount = 0;

  const decoder = new VideoDecoder({
    output: (frame) => {
      decodedCount++;
      timestampsUs.push(frame.timestamp);
      frame.close();
    },
    error: (err) => {
      errors.push(err.message || String(err));
    },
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
          data,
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
      // ignore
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
    errors,
  };
}

export async function decodeAudioSamples(
  file: RandomAccessFile,
  track: DemuxedTrack
): Promise<SampleDecodeResult> {
  if (typeof AudioDecoder === "undefined" || !track.codecString) {
    return {
      supported: false,
      decodedCount: 0,
      attemptedCount: 0,
      timestampsUs: [],
      timestampsNonDecreasing: true,
      errors: [],
    };
  }

  const config: AudioDecoderConfig = {
    codec: track.codecString,
    sampleRate: track.sampleRate > 0 ? track.sampleRate : 48000,
    numberOfChannels: track.channels > 0 ? track.channels : 2,
    description: track.description ?? undefined,
  };

  let sup: AudioDecoderSupport;
  try {
    sup = await AudioDecoder.isConfigSupported(config);
  } catch {
    return {
      supported: false,
      decodedCount: 0,
      attemptedCount: 0,
      timestampsUs: [],
      timestampsNonDecreasing: true,
      errors: [],
    };
  }
  if (!sup.supported) {
    return {
      supported: false,
      decodedCount: 0,
      attemptedCount: 0,
      timestampsUs: [],
      timestampsNonDecreasing: true,
      errors: [],
    };
  }

  const total = track.sampleSizes.length;
  const indices: number[] = [];
  for (let i = 0; i < Math.min(5, total); i++) indices.push(i);
  if (total > 10) {
    const mid = Math.floor(total / 2);
    for (let i = mid; i < Math.min(total, mid + 3); i++) indices.push(i);
  }

  const errors: string[] = [];
  const timestampsUs: number[] = [];
  let decodedCount = 0;

  const decoder = new AudioDecoder({
    output: (audioData) => {
      decodedCount++;
      timestampsUs.push(audioData.timestamp);
      audioData.close();
    },
    error: (err) => {
      errors.push(err.message || String(err));
    },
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
          data,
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
      // ignore
    }
  }

  return {
    supported: true,
    decodedCount,
    attemptedCount: indices.length,
    timestampsUs,
    timestampsNonDecreasing: true,
    errors,
  };
}
