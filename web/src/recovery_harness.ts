import {
  cleanupJob,
  createJobWorkspace,
  importFileChunked,
  resolveFileHandle,
} from "./storage/opfs";

function callRecoveryWorker(
  worker: Worker,
  type: string,
  payload: Record<string, unknown> = {}
): Promise<any> {
  return new Promise((resolve, reject) => {
    const id = Math.random().toString(36).slice(2);
    const handler = (ev: MessageEvent) => {
      if (ev.data && ev.data.id === id) {
        worker.removeEventListener("message", handler);
        if (ev.data.ok) resolve(ev.data.result);
        else reject(new Error(ev.data.error || "Recovery worker error"));
      }
    };
    worker.addEventListener("message", handler);
    worker.postMessage({ id, type, payload });
  });
}

async function readOpfsBytes(path: string): Promise<number[]> {
  const fh = await resolveFileHandle(path, false);
  const file = await fh.getFile();
  const buf = await file.arrayBuffer();
  return Array.from(new Uint8Array(buf));
}

(window as any).__recoveryTest = {
  createJobWorkspace,
  importFileChunked,
  cleanupJob,
  readOpfsBytes,
  createWorker: () => new Worker("./recovery.worker.js", { type: "module" }),
  callWorker: callRecoveryWorker,
};
