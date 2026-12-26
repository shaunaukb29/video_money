import type { RandomAccessFile } from "../storage/types";
import { demuxOpfsMoov } from "./mp4_demux";
import type { StreamMetadata, VerificationReport, VerificationStatus } from "./types";
import { decodeAudioSamples, decodeVideoSamples } from "./webcodecs";

export interface RawDiagnosisInput {
  ok: boolean;
  status: string;
  format: string;
  detected_problem: string;
  diagnosis?: {
    file_size?: number;
    container?: string;
    video?: {
      codec?: string;
      width?: number;
      height?: number;
      fps?: number;
    } | null;
    audio?: string | { codec?: string; sample_rate?: number; channels?: number } | null;
    mp4?: {
      moov?: string;
      tracks?: Array<{
        handler?: string;
        codec?: string;
        seconds?: number;
      }>;
    } | null;
  } | null;
}

export async function verifyOpfsFile(
  file: RandomAccessFile,
  filename: string,
  rawDiag: RawDiagnosisInput,
  recoveryPartial: boolean
): Promise<VerificationReport> {
  const t0 = performance.now();
  const outputSizeBytes = file.size();
  const warnings: string[] = [];
  const unsupportedFeatures: string[] = [];
  const decoderErrors: string[] = [];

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
      explanation: "The output file is empty and cannot be played.",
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
      explanation: "The output container is structurally invalid or unrecognized.",
    };
  }

  const d = rawDiag.diagnosis;
  const tracks = d.mp4?.tracks ?? [];
  const vTrackMeta = tracks.find((t) => t.handler === "vide");
  const aTrackMeta = tracks.find((t) => t.handler === "soun");

  const videoStream: StreamMetadata | null = d.video
    ? {
        codec: d.video.codec ?? vTrackMeta?.codec ?? null,
        width: d.video.width ?? null,
        height: d.video.height ?? null,
        fps: d.video.fps ?? null,
        durationSeconds: vTrackMeta?.seconds ?? null,
      }
    : null;

  let audioCodec: string | null = null;
  let audioRate: number | null = null;
  let audioChannels: number | null = null;
  if (typeof d.audio === "string") {
    audioCodec = d.audio;
  } else if (d.audio && typeof d.audio === "object") {
    audioCodec = d.audio.codec ?? null;
    audioRate = d.audio.sample_rate ?? null;
    audioChannels = d.audio.channels ?? null;
  } else if (aTrackMeta?.codec) {
    audioCodec = aTrackMeta.codec;
  }

  const audioStream: StreamMetadata | null = audioCodec
    ? {
        codec: audioCodec,
        sampleRate: audioRate,
        channels: audioChannels,
        durationSeconds: aTrackMeta?.seconds ?? null,
      }
    : null;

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
      explanation: "No video track was found in the output file.",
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
      explanation: rawDiag.detected_problem || "The output container has structural errors.",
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
      explanation: "The container is structurally valid, but samples could not be extracted for decoding.",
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

  let status: VerificationStatus;
  let explanation: string;
  let coverage: "sampled" | "metadata_only" = "metadata_only";

  if (!vRes.supported) {
    unsupportedFeatures.push(
      `Video codec '${videoStream.codec ?? demuxed.video.codecTag}' is unsupported by WebCodecs.`
    );
    status = "inconclusive";
    explanation =
      "The video container is structurally valid, but the codec is unsupported by this browser's WebCodecs decoder.";
  } else if (vRes.decodedCount === 0) {
    status = "invalid_output";
    explanation =
      vRes.errors[0] || "WebCodecs could not decode any video frames from the output.";
  } else {
    coverage = "sampled";
    status = "partially_validated";
    if (recoveryPartial || vRes.errors.length > 0) {
      explanation =
        `Sampled ${vRes.decodedCount} video frame(s) decoded successfully, but the full stream was not decoded or partial damage remains.`;
    } else {
      explanation =
        `The video container is valid and ${vRes.decodedCount} sampled video frame(s) (beginning, middle, end) decoded successfully.`;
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
    explanation,
  };
}
