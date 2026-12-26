import { resolveFileHandle } from "../storage/opfs";
import type { RandomAccessFile } from "../storage/types";
import { verifyOpfsFile } from "../verification/verify";

const handles = new Map<number, FileSystemSyncAccessHandle>();
let nextHandleId = 1;
let wasmMod: any = null;
let cancelView: Int32Array | null = null;
let lastProgress: { stage: string; done: number; total: number } = {
  stage: "idle",
  done: 0,
  total: 0,
};

(globalThis as any).__opfs_cancelled = (): boolean => {
  if (!cancelView) return false;
  return Atomics.load(cancelView, 0) !== 0;
};

// Synchronous OPFS host bindings called directly by Rust WASM
(globalThis as any).__opfs_size = (id: number): number => {
  const h = handles.get(id);
  return h ? h.getSize() : 0;
};

(globalThis as any).__opfs_read_at = (id: number, offset: number, buf: Uint8Array): number => {
  const h = handles.get(id);
  if (!h) return -1;
  try {
    return h.read(buf, { at: offset });
  } catch {
    return -1;
  }
};

(globalThis as any).__opfs_write_at = (id: number, offset: number, buf: Uint8Array): number => {
  const h = handles.get(id);
  if (!h) return -1;
  try {
    return h.write(buf, { at: offset });
  } catch {
    return -1;
  }
};

(globalThis as any).__opfs_flush = (id: number): number => {
  const h = handles.get(id);
  if (!h) return -1;
  try {
    h.flush();
    return 0;
  } catch {
    return -1;
  }
};

(globalThis as any).__opfs_progress = (stage: string, done: number, total: number): void => {
  lastProgress = { stage, done, total };
  self.postMessage({ type: "PROGRESS", progress: lastProgress });
};

async function ensureWasm(): Promise<any> {
  if (!wasmMod) {
    const mod = await import("./wasm/footagefix_wasm.js");
    await mod.default();
    mod.initialize();
    wasmMod = mod;
  }
  return wasmMod;
}

async function openSync(path: string, create: boolean): Promise<number> {
  const fh = await resolveFileHandle(path, create);
  const sync = await fh.createSyncAccessHandle();
  const id = nextHandleId++;
  handles.set(id, sync);
  return id;
}

function closeSync(id: number, shouldFlush = true): string | null {
  const h = handles.get(id);
  if (!h) return null;
  let errMsg: string | null = null;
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

async function removeOutputEntry(path: string): Promise<{ removed: boolean; existsAfter: boolean; error: string | null }> {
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

self.onmessage = async (ev: MessageEvent) => {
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
      const outHandle = handles.get(outId)!;
      outHandle.truncate(0);
      let refId = -1;
      if (payload.referencePath) {
        refId = await openSync(payload.referencePath, false);
      }
      let parsed: any = null;
      let elapsedMs = 0;
      const closeErrors: string[] = [];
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

      let cleanup: { attempted: boolean; removed: boolean; existsAfter: boolean; closeErrors: string[]; error: string | null } = {
        attempted: false,
        removed: false,
        existsAfter: false,
        closeErrors,
        error: null,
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
        const h = handles.get(targetId)!;
        const diagStr = mod.diagnose_opfs_file(targetId, payload.filename || "recovered.mp4");
        const rawDiag = JSON.parse(diagStr);
        const opfsFile: RandomAccessFile = {
          readAt: (offset: number, length: number) => {
            const total = h.getSize();
            if (offset < 0 || offset >= total || length <= 0) return new Uint8Array(0);
            const toRead = Math.min(length, total - offset);
            const buf = new Uint8Array(toRead);
            const n = h.read(buf, { at: offset });
            return n === toRead ? buf : buf.subarray(0, n);
          },
          writeAt: () => 0,
          size: () => h.getSize(),
          truncate: () => {},
          flush: () => {},
          close: () => {},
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
      error: err instanceof Error ? err.message : String(err),
    });
  }
};
