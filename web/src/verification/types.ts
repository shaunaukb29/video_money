export type VerificationStatus =
  | "fully_validated"
  | "partially_validated"
  | "inconclusive"
  | "invalid_output"
  | "verification_failed";

export type VerificationCoverage = "full" | "sampled" | "metadata_only" | "none";

export interface StreamMetadata {
  codec: string | null;
  width?: number | null;
  height?: number | null;
  fps?: number | null;
  sampleRate?: number | null;
  channels?: number | null;
  durationSeconds?: number | null;
}

export interface VerificationReport {
  status: VerificationStatus;
  filename: string;
  outputSizeBytes: number;
  containerFormat: string | null;
  videoStream: StreamMetadata | null;
  audioStream: StreamMetadata | null;
  decodedVideoFrames: number;
  decodedAudioChunks: number;
  sampledTimestamps: number[];
  coverage: VerificationCoverage;
  decoderErrors: string[];
  unsupportedFeatures: string[];
  warnings: string[];
  method: string;
  durationMs: number;
  explanation: string;
}
