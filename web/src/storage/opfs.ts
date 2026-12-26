import type { ImportProgress, OpfsJobPaths, StorageQuotaInfo } from "./types";

const ROOT_DIR = "video-repair";
const JOBS_DIR = "jobs";
const DEFAULT_CHUNK_BYTES = 4 * 1024 * 1024; // 4 MiB bounded buffer

export function isOpfsSupported(): boolean {
  return (
    typeof navigator !== "undefined" &&
    "storage" in navigator &&
    typeof navigator.storage.getDirectory === "function"
  );
}

export async function checkStorageQuota(requiredBytes = 0): Promise<StorageQuotaInfo & { sufficient: boolean }> {
  if (!isOpfsSupported() || typeof navigator.storage.estimate !== "function") {
    return {
      supported: false,
      usageBytes: 0,
      quotaBytes: 0,
      availableBytes: 0,
      persisted: false,
      sufficient: false,
    };
  }

  const est = await navigator.storage.estimate();
  const usageBytes = est.usage ?? 0;
  const quotaBytes = est.quota ?? 0;
  const availableBytes = Math.max(0, quotaBytes - usageBytes);

  let persisted = false;
  if (typeof navigator.storage.persisted === "function") {
    try {
      persisted = await navigator.storage.persisted();
    } catch {
      persisted = false;
    }
  }

  return {
    supported: true,
    usageBytes,
    quotaBytes,
    availableBytes,
    persisted,
    sufficient: availableBytes >= requiredBytes,
  };
}

export async function requestPersistentStorage(): Promise<boolean> {
  if (typeof navigator !== "undefined" && navigator.storage && typeof navigator.storage.persist === "function") {
    try {
      return await navigator.storage.persist();
    } catch {
      return false;
    }
  }
  return false;
}

export function generateJobId(): string {
  const bytes = new Uint8Array(12);
  crypto.getRandomValues(bytes);
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}

export async function getJobsRoot(): Promise<FileSystemDirectoryHandle> {
  const root = await navigator.storage.getDirectory();
  const appDir = await root.getDirectoryHandle(ROOT_DIR, { create: true });
  return appDir.getDirectoryHandle(JOBS_DIR, { create: true });
}

export async function createJobWorkspace(jobId = generateJobId()): Promise<OpfsJobPaths> {
  const jobsRoot = await getJobsRoot();
  const jobDir = await jobsRoot.getDirectoryHandle(jobId, { create: true });
  await jobDir.getDirectoryHandle("input", { create: true });
  await jobDir.getDirectoryHandle("working", { create: true });
  await jobDir.getDirectoryHandle("output", { create: true });

  return {
    jobId,
    inputPath: `${ROOT_DIR}/${JOBS_DIR}/${jobId}/input/original.mp4`,
    referencePath: `${ROOT_DIR}/${JOBS_DIR}/${jobId}/input/reference.mp4`,
    scratchPath: `${ROOT_DIR}/${JOBS_DIR}/${jobId}/working/scratch.bin`,
    outputPath: `${ROOT_DIR}/${JOBS_DIR}/${jobId}/output/recovered.mp4`,
  };
}

export async function resolveFileHandle(
  relativePath: string,
  create = false
): Promise<FileSystemFileHandle> {
  const parts = relativePath.split("/").filter(Boolean);
  if (parts.length === 0) {
    throw new Error("Invalid OPFS path.");
  }
  let dir: FileSystemDirectoryHandle = await navigator.storage.getDirectory();
  for (let i = 0; i < parts.length - 1; i++) {
    dir = await dir.getDirectoryHandle(parts[i], { create });
  }
  return dir.getFileHandle(parts[parts.length - 1], { create });
}

/**
 * Import a browser File into OPFS using bounded File.slice() chunks.
 * Never loads the entire file into an ArrayBuffer.
 */
export async function importFileChunked(
  file: File,
  destPath: string,
  options: {
    chunkBytes?: number;
    signal?: AbortSignal;
    onProgress?: (p: ImportProgress) => void;
  } = {}
): Promise<{ writtenBytes: number }> {
  const chunkBytes = options.chunkBytes ?? DEFAULT_CHUNK_BYTES;
  const handle = await resolveFileHandle(destPath, true);
  const writable = await handle.createWritable({ keepExistingData: false });

  let offset = 0;
  try {
    while (offset < file.size) {
      if (options.signal?.aborted) {
        await writable.abort();
        throw new DOMException("Import canceled", "AbortError");
      }
      const end = Math.min(offset + chunkBytes, file.size);
      const slice = file.slice(offset, end);
      const buf = await slice.arrayBuffer();
      await writable.write({ type: "write", position: offset, data: buf });
      offset = end;
      options.onProgress?.({
        writtenBytes: offset,
        totalBytes: file.size,
        percent: file.size > 0 ? Math.round((offset / file.size) * 100) : 100,
      });
    }
    await writable.close();
    return { writtenBytes: offset };
  } catch (err) {
    try {
      await writable.abort();
    } catch {
      // ignore abort error
    }
    throw err;
  }
}

export async function getFileSize(relativePath: string): Promise<number> {
  const handle = await resolveFileHandle(relativePath, false);
  const file = await handle.getFile();
  return file.size;
}

export async function deleteFile(relativePath: string): Promise<void> {
  const parts = relativePath.split("/").filter(Boolean);
  if (parts.length === 0) return;
  let dir: FileSystemDirectoryHandle = await navigator.storage.getDirectory();
  for (let i = 0; i < parts.length - 1; i++) {
    dir = await dir.getDirectoryHandle(parts[i], { create: false });
  }
  await dir.removeEntry(parts[parts.length - 1]);
}

export async function cleanupJob(jobId: string): Promise<void> {
  const jobsRoot = await getJobsRoot();
  await jobsRoot.removeEntry(jobId, { recursive: true });
}

export async function cleanupAllJobs(): Promise<number> {
  const jobsRoot = await getJobsRoot();
  let count = 0;
  const names: string[] = [];
  for await (const [name] of (jobsRoot as unknown as AsyncIterable<[string, FileSystemHandle]>)) {
    names.push(name);
  }
  for (const name of names) {
    await jobsRoot.removeEntry(name, { recursive: true });
    count++;
  }
  return count;
}
