export type CleanupStatus = "cleanup_pending" | "cleanup_failed";

export interface PendingCleanupRecord {
  id: string;
  jobId: string;
  attemptId: string;
  outputPath: string;
  status: CleanupStatus;
  lastError: string | null;
  createdAt: number;
  lastAttemptAt: number | null;
  retryCount: number;
}

const DB_NAME = "footagefix_cleanup_v1";
const STORE_NAME = "pending_cleanups";
const DB_VERSION = 1;

function openCleanupDb(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    if (typeof indexedDB === "undefined") {
      reject(new Error("IndexedDB unavailable"));
      return;
    }
    const req = indexedDB.open(DB_NAME, DB_VERSION);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME, { keyPath: "id" });
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error || new Error("Failed to open cleanup DB"));
  });
}

export async function recordPendingCleanup(
  rec: Omit<PendingCleanupRecord, "status" | "createdAt" | "lastAttemptAt" | "retryCount">
): Promise<PendingCleanupRecord> {
  const full: PendingCleanupRecord = {
    ...rec,
    status: "cleanup_pending",
    createdAt: Date.now(),
    lastAttemptAt: null,
    retryCount: 0,
  };
  const db = await openCleanupDb();
  await new Promise<void>((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, "readwrite");
    tx.objectStore(STORE_NAME).put(full);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error || new Error("Failed to persist cleanup record"));
  });
  db.close();
  return full;
}

export async function listPendingCleanups(): Promise<PendingCleanupRecord[]> {
  const db = await openCleanupDb();
  const rows = await new Promise<PendingCleanupRecord[]>((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, "readonly");
    const req = tx.objectStore(STORE_NAME).getAll();
    req.onsuccess = () => resolve((req.result as PendingCleanupRecord[]) || []);
    req.onerror = () => reject(req.error || new Error("Failed to read cleanup records"));
  });
  db.close();
  return rows;
}

export async function updateCleanupRecord(rec: PendingCleanupRecord): Promise<void> {
  const db = await openCleanupDb();
  await new Promise<void>((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, "readwrite");
    tx.objectStore(STORE_NAME).put(rec);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error || new Error("Failed to update cleanup record"));
  });
  db.close();
}

export async function removeCleanupRecord(id: string): Promise<void> {
  const db = await openCleanupDb();
  await new Promise<void>((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, "readwrite");
    tx.objectStore(STORE_NAME).delete(id);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error || new Error("Failed to delete cleanup record"));
  });
  db.close();
}

export interface ReconcileResult {
  checked: number;
  removed: number;
  failed: number;
  pending: number;
}

export async function reconcilePendingCleanups(
  deleteFn: (outputPath: string) => Promise<{ removed: boolean; error: string | null }>,
  activePaths: Set<string> = new Set(),
  maxRetries = 5
): Promise<ReconcileResult> {
  const out: ReconcileResult = { checked: 0, removed: 0, failed: 0, pending: 0 };
  let records: PendingCleanupRecord[];
  try {
    records = await listPendingCleanups();
  } catch {
    return out;
  }

  for (const rec of records) {
    // Safety: never touch an active tab/job output or non-output path
    if (activePaths.has(rec.outputPath) || !rec.outputPath.includes("/output/")) {
      continue;
    }
    out.checked += 1;
    const rm = await deleteFn(rec.outputPath);
    if (rm.removed) {
      await removeCleanupRecord(rec.id).catch(() => {});
      out.removed += 1;
    } else {
      const nextRetries = rec.retryCount + 1;
      const nextStatus: CleanupStatus = nextRetries >= maxRetries ? "cleanup_failed" : "cleanup_pending";
      await updateCleanupRecord({
        ...rec,
        status: nextStatus,
        lastAttemptAt: Date.now(),
        retryCount: nextRetries,
        lastError: rm.error || "Unknown deletion failure",
      }).catch(() => {});
      if (nextStatus === "cleanup_failed") out.failed += 1;
      else out.pending += 1;
    }
  }
  return out;
}
