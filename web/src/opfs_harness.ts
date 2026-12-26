import {
  checkStorageQuota,
  cleanupAllJobs,
  cleanupJob,
  createJobWorkspace,
  getFileSize,
  importFileChunked,
  isOpfsSupported,
} from "./storage/opfs";

function callWorker(worker: Worker, type: string, payload: Record<string, unknown>): Promise<any> {
  return new Promise((resolve, reject) => {
    const id = Math.random().toString(36).slice(2);
    const handler = (ev: MessageEvent) => {
      if (ev.data && ev.data.id === id) {
        worker.removeEventListener("message", handler);
        if (ev.data.ok) resolve(ev.data.result);
        else reject(new Error(ev.data.error || "Worker error"));
      }
    };
    worker.addEventListener("message", handler);
    worker.postMessage({ id, type, payload });
  });
}

(window as any).__opfsTest = {
  isOpfsSupported,
  checkStorageQuota,
  createJobWorkspace,
  importFileChunked,
  getFileSize,
  cleanupJob,
  cleanupAllJobs,
  createWorker: () => new Worker("./opfs.worker.js", { type: "module" }),
  callWorker,
};
