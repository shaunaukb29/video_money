/** Reusable random-access file interface for OPFS (Dedicated Worker) and future WASM ReadAt/WriteAt adapters. */
export interface RandomAccessFile {
  readAt(offset: number, length: number): Uint8Array;
  writeAt(offset: number, data: Uint8Array): number;
  size(): number;
  truncate(newSize: number): void;
  flush(): void;
  close(): void;
}

export interface StorageQuotaInfo {
  supported: boolean;
  usageBytes: number;
  quotaBytes: number;
  availableBytes: number;
  persisted: boolean;
}

export interface OpfsJobPaths {
  jobId: string;
  inputPath: string;
  referencePath: string;
  scratchPath: string;
  outputPath: string;
}

export interface ImportProgress {
  writtenBytes: number;
  totalBytes: number;
  percent: number;
}
