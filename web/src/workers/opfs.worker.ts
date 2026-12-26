import { resolveFileHandle } from "../storage/opfs";
import type { RandomAccessFile } from "../storage/types";

class OpfsSyncFile implements RandomAccessFile {
  private handle: FileSystemSyncAccessHandle;
  private closed = false;

  constructor(handle: FileSystemSyncAccessHandle) {
    this.handle = handle;
  }

  private ensureOpen(): void {
    if (this.closed) {
      throw new Error("OPFS SyncAccessHandle is closed.");
    }
  }

  readAt(offset: number, length: number): Uint8Array {
    this.ensureOpen();
    if (offset < 0 || length <= 0) return new Uint8Array(0);
    const total = this.handle.getSize();
    if (offset >= total) return new Uint8Array(0);
    const toRead = Math.min(length, total - offset);
    const buf = new Uint8Array(toRead);
    const bytesRead = this.handle.read(buf, { at: offset });
    return bytesRead === toRead ? buf : buf.subarray(0, bytesRead);
  }

  writeAt(offset: number, data: Uint8Array): number {
    this.ensureOpen();
    if (offset < 0) throw new Error("Negative write offset.");
    return this.handle.write(data, { at: offset });
  }

  size(): number {
    this.ensureOpen();
    return this.handle.getSize();
  }

  truncate(newSize: number): void {
    this.ensureOpen();
    this.handle.truncate(newSize);
  }

  flush(): void {
    this.ensureOpen();
    this.handle.flush();
  }

  close(): void {
    if (!this.closed) {
      this.handle.flush();
      this.handle.close();
      this.closed = true;
    }
  }
}

const openHandles = new Map<string, OpfsSyncFile>();

async function openSyncFile(path: string, create = true): Promise<OpfsSyncFile> {
  const fh = await resolveFileHandle(path, create);
  const syncHandle = await fh.createSyncAccessHandle();
  const wrapped = new OpfsSyncFile(syncHandle);
  openHandles.set(path, wrapped);
  return wrapped;
}

function sha256Hex(buf: ArrayBuffer): Promise<string> {
  return crypto.subtle.digest("SHA-256", buf).then((digest) =>
    Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, "0")).join("")
  );
}

async function runReliabilityTests(basePath: string): Promise<Record<string, unknown>> {
  const results: Record<string, unknown> = {};

  // 1. Empty file
  const emptyPath = `${basePath}/empty.bin`;
  const fEmpty = await openSyncFile(emptyPath, true);
  fEmpty.truncate(0);
  const emptySize = fEmpty.size();
  const emptyRead = fEmpty.readAt(0, 64);
  fEmpty.close();
  openHandles.delete(emptyPath);
  results.empty_file = { size: emptySize, readLen: emptyRead.length, ok: emptySize === 0 && emptyRead.length === 0 };

  // 2. Small file: write, read beginning/middle/end, beyond EOF, truncate, extend, reopen
  const smallPath = `${basePath}/small.bin`;
  const fSmall = await openSyncFile(smallPath, true);
  const payload = new Uint8Array(1024);
  for (let i = 0; i < payload.length; i++) payload[i] = i & 0xff;
  fSmall.writeAt(0, payload);
  fSmall.flush();
  const head = fSmall.readAt(0, 16);
  const mid = fSmall.readAt(512, 16);
  const tail = fSmall.readAt(1008, 16);
  const beyondEof = fSmall.readAt(2048, 64);
  const partialEof = fSmall.readAt(1016, 64);
  fSmall.truncate(512);
  const afterTrunc = fSmall.size();
  fSmall.truncate(2048);
  const afterExtend = fSmall.size();
  fSmall.close();
  openHandles.delete(smallPath);

  // Reopen after close
  const fReopened = await openSyncFile(smallPath, false);
  const reopenedSize = fReopened.size();
  const reopenedMid = fReopened.readAt(0, 16);
  fReopened.close();
  openHandles.delete(smallPath);

  results.small_and_eof = {
    headOk: head[0] === 0 && head[15] === 15,
    midOk: mid[0] === 0 && mid[15] === 15,
    tailOk: tail[0] === (1008 & 0xff),
    beyondEofLen: beyondEof.length,
    partialEofLen: partialEof.length,
    afterTrunc,
    afterExtend,
    reopenedSize,
    reopenedOk: reopenedSize === 2048 && reopenedMid[5] === 5,
  };

  // 3. Missing file error handling
  let missingThrew = false;
  try {
    await openSyncFile(`${basePath}/does_not_exist.bin`, false);
  } catch {
    missingThrew = true;
  }
  results.missing_file_threw = missingThrew;

  // 4. Random-offset overwrite + SHA-256 verification
  const hashPath = `${basePath}/checksum.bin`;
  const fHash = await openSyncFile(hashPath, true);
  const orig = new Uint8Array(64 * 1024);
  crypto.getRandomValues(orig);
  fHash.writeAt(0, orig);
  const patch = new Uint8Array([0xaa, 0xbb, 0xcc, 0xdd]);
  fHash.writeAt(1234, patch);
  orig.set(patch, 1234);
  const readBack = fHash.readAt(0, orig.length);
  fHash.close();
  openHandles.delete(hashPath);

  const expectedHash = await sha256Hex(orig.buffer);
  const actualHash = await sha256Hex(readBack.buffer.slice(readBack.byteOffset, readBack.byteOffset + readBack.byteLength));
  results.checksum_match = expectedHash === actualHash;

  return results;
}

async function runBenchmark(path: string, sizeMb: number): Promise<Record<string, unknown>> {
  const totalBytes = sizeMb * 1024 * 1024;
  const chunkBytes = 4 * 1024 * 1024; // 4 MiB bounded buffer
  const chunk = new Uint8Array(chunkBytes);
  for (let i = 0; i < chunk.length; i += 4096) chunk[i] = (i >> 12) & 0xff;

  const f = await openSyncFile(path, true);
  f.truncate(0);

  // 1. Sequential write (bounded 4 MiB buffer)
  const tW0 = performance.now();
  let off = 0;
  while (off < totalBytes) {
    const len = Math.min(chunkBytes, totalBytes - off);
    f.writeAt(off, len === chunkBytes ? chunk : chunk.subarray(0, len));
    off += len;
  }
  f.flush();
  const seqWriteMs = performance.now() - tW0;

  // 2. Sequential read (bounded 4 MiB buffer)
  const tR0 = performance.now();
  off = 0;
  while (off < totalBytes) {
    const len = Math.min(chunkBytes, totalBytes - off);
    const got = f.readAt(off, len);
    if (got.length !== len) throw new Error(`Short read at ${off}: ${got.length} != ${len}`);
    off += len;
  }
  const seqReadMs = performance.now() - tR0;

  // 3. Random-access reads (200 scattered 64 KiB reads across file)
  const randCount = 200;
  const randBlock = 64 * 1024;
  const tRR0 = performance.now();
  for (let i = 0; i < randCount; i++) {
    const randOff = Math.floor(((i * 7919) % 997) / 997 * (totalBytes - randBlock));
    f.readAt(randOff, randBlock);
  }
  const randReadMs = performance.now() - tRR0;

  // 4. Random-access writes (100 scattered 64 KiB writes)
  const smallWrite = chunk.subarray(0, randBlock);
  const tRW0 = performance.now();
  for (let i = 0; i < 100; i++) {
    const randOff = Math.floor(((i * 6271) % 991) / 991 * (totalBytes - randBlock));
    f.writeAt(randOff, smallWrite);
  }
  f.flush();
  const randWriteMs = performance.now() - tRW0;

  f.close();
  openHandles.delete(path);

  const perfMem = (performance as unknown as { memory?: { usedJSHeapSize: number } }).memory;
  return {
    sizeMb,
    seqWriteMs: Math.round(seqWriteMs),
    seqWriteMBps: Number((sizeMb / (seqWriteMs / 1000)).toFixed(1)),
    seqReadMs: Math.round(seqReadMs),
    seqReadMBps: Number((sizeMb / (seqReadMs / 1000)).toFixed(1)),
    randReadMs: Math.round(randReadMs),
    randWriteMs: Math.round(randWriteMs),
    jsHeapUsedMB: perfMem ? Number((perfMem.usedJSHeapSize / (1024 * 1024)).toFixed(1)) : null,
  };
}

self.onmessage = async (ev: MessageEvent) => {
  const { id, type, payload } = ev.data || {};
  try {
    let result: unknown = null;
    if (type === "OPEN") {
      await openSyncFile(payload.path, payload.create ?? true);
      result = { opened: payload.path };
    } else if (type === "READ_AT") {
      const f = openHandles.get(payload.path);
      if (!f) throw new Error("File not open");
      const data = f.readAt(payload.offset, payload.length);
      result = data;
    } else if (type === "WRITE_AT") {
      const f = openHandles.get(payload.path);
      if (!f) throw new Error("File not open");
      result = { written: f.writeAt(payload.offset, payload.data) };
    } else if (type === "SIZE") {
      const f = openHandles.get(payload.path);
      if (!f) throw new Error("File not open");
      result = { size: f.size() };
    } else if (type === "TRUNCATE") {
      const f = openHandles.get(payload.path);
      if (!f) throw new Error("File not open");
      f.truncate(payload.size);
      result = { size: f.size() };
    } else if (type === "CLOSE") {
      const f = openHandles.get(payload.path);
      if (f) {
        f.close();
        openHandles.delete(payload.path);
      }
      result = { closed: true };
    } else if (type === "CLOSE_ALL") {
      for (const f of openHandles.values()) f.close();
      openHandles.clear();
      result = { closedAll: true };
    } else if (type === "RUN_RELIABILITY") {
      result = await runReliabilityTests(payload.basePath);
    } else if (type === "RUN_BENCHMARK") {
      result = await runBenchmark(payload.path, payload.sizeMb);
    } else {
      throw new Error(`Unknown worker message type: ${type}`);
    }
    self.postMessage({ id, ok: true, result });
  } catch (err) {
    self.postMessage({
      id,
      ok: false,
      error: err instanceof Error ? err.message : String(err),
    });
  }
};
