import {
  reconcilePendingCleanups,
  recordPendingCleanup,
} from "./storage/cleanup_store";
import {
  checkStorageQuota,
  cleanupJob,
  createJobWorkspace,
  importFileChunked,
  isOpfsSupported,
  requestPersistentStorage,
  resolveFileHandle,
} from "./storage/opfs";
import type { OpfsJobPaths } from "./storage/types";

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`;
}

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function sanitizeEngineMessage(msg: string): string {
  const cleaned = msg
    .replace(/\s*\(`footagefix\s+[^`]*`\)/gi, "")
    .replace(/\s*with\s+`footagefix\s+[^`]*`/gi, "")
    .replace(/`footagefix\s+[^`]*`/gi, "")
    .replace(/(^|[.!?]\s+)FootageFix\b/g, "$1This tool")
    .replace(/\bFootageFix\b/g, "this tool")
    .replace(/\s{2,}/g, " ")
    .replace(/\s+\./g, ".")
    .trim();
  return escapeHtml(cleaned);
}

const compatBanner = document.getElementById("compat-banner") as HTMLDivElement;
const dropZone = document.getElementById("drop-zone") as HTMLDivElement;
const fileInput = document.getElementById("file-input") as HTMLInputElement;
const quotaInfo = document.getElementById("quota-info") as HTMLDivElement;
const fileMeta = document.getElementById("file-meta") as HTMLDivElement;
const metaName = document.getElementById("meta-name") as HTMLDivElement;
const metaSize = document.getElementById("meta-size") as HTMLDivElement;
const metaFormat = document.getElementById("meta-format") as HTMLDivElement;
const metaStrategy = document.getElementById("meta-strategy") as HTMLDivElement;
const progressWrap = document.getElementById("progress-wrap") as HTMLDivElement;
const progressFill = document.getElementById("progress-fill") as HTMLDivElement;
const stageText = document.getElementById("stage-text") as HTMLDivElement;
const btnRepair = document.getElementById("btn-repair") as HTMLButtonElement;
const btnCancel = document.getElementById("btn-cancel") as HTMLButtonElement;
const btnExport = document.getElementById("btn-export") as HTMLButtonElement;
const btnClear = document.getElementById("btn-clear") as HTMLButtonElement;
const diagBanner = document.getElementById("diag-banner") as HTMLDivElement;
const refWrap = document.getElementById("ref-wrap") as HTMLDivElement;
const refInput = document.getElementById("ref-input") as HTMLInputElement;
const refStatus = document.getElementById("ref-status") as HTMLDivElement;
const refCandidatesEl = document.getElementById("ref-candidates") as HTMLDivElement;
const recoveryBanner = document.getElementById("recovery-banner") as HTMLDivElement;

interface RefCandidate {
  id: string;
  name: string;
  size: number;
  opfsPath: string;
  status: string;
  coveragePct: number;
  reason: string;
  codec?: string | null;
  resolution?: string | null;
  fps?: number | null;
}
let refCandidates: RefCandidate[] = [];
let selectedRefPath: string | null = null;
const verifyBanner = document.getElementById("verify-banner") as HTMLDivElement;
const exportBanner = document.getElementById("export-banner") as HTMLDivElement;

type JobState =
  | "idle"
  | "importing"
  | "diagnosing"
  | "ready"
  | "repairing"
  | "verifying"
  | "completed"
  | "cancelling"
  | "cancelled"
  | "cleanup_pending"
  | "failed";

let currentJob: OpfsJobPaths | null = null;
let currentOutputPath = "";
let attemptCounter = 0;
let currentFilename = "";
let hasReferenceInOpfs = false;
let hasValidOutput = false;
let importAbort: AbortController | null = null;
let worker: Worker | null = null;
let workerGeneration = 0;
let cancelSab: SharedArrayBuffer | null = null;
let cancelView: Int32Array | null = null;
let cancelFallbackTimer: ReturnType<typeof setTimeout> | null = null;
const pendingCleanupPaths: string[] = [];
let jobState: JobState = "idle";
const pendingRequests = new Map<
  string,
  { generation: number; reject: (err: Error) => void }
>();

function setJobState(next: JobState): void {
  jobState = next;
  document.body.dataset.jobState = next;
}
setJobState("idle");

function setBanner(el: HTMLDivElement, kind: "ok" | "warn" | "err" | "info", html: string): void {
  el.className = `banner banner-${kind}`;
  el.innerHTML = html;
  el.style.display = "block";
}

function hideBanners(): void {
  diagBanner.style.display = "none";
  refWrap.style.display = "none";
  refStatus.textContent = "";
  refCandidates = [];
  selectedRefPath = null;
  if (refCandidatesEl) refCandidatesEl.innerHTML = "";
  hasReferenceInOpfs = false;
  hasValidOutput = false;
  recoveryBanner.style.display = "none";
  verifyBanner.style.display = "none";
  exportBanner.style.display = "none";
}

function terminateRecoveryWorker(reason = "Worker terminated by cancellation"): void {
  const oldGeneration = workerGeneration;
  workerGeneration += 1;
  if (worker) {
    try {
      worker.terminate();
    } catch {
      // ignore
    }
    worker = null;
  }
  for (const [reqId, entry] of pendingRequests.entries()) {
    if (entry.generation <= oldGeneration) {
      pendingRequests.delete(reqId);
      entry.reject(new Error(reason));
    }
  }
}

function ensureWorker(): { instance: Worker; generation: number } {
  if (!worker) {
    const gen = workerGeneration;
    const w = new Worker("./recovery.worker.js", { type: "module" });
    w.addEventListener("message", (ev: MessageEvent) => {
      if (gen !== workerGeneration || w !== worker) return;
      if (ev.data?.type === "PROGRESS" && ev.data.progress) {
        const p = ev.data.progress;
        stageText.textContent = p.stage || "Processing...";
        if (p.total > 0) {
          progressFill.style.width = `${Math.min(100, Math.round((p.done / p.total) * 100))}%`;
        }
      }
    });
    worker = w;
  }
  return { instance: worker, generation: workerGeneration };
}

function callWorker(type: string, payload: Record<string, unknown> = {}): Promise<any> {
  const { instance: activeWorker, generation: gen } = ensureWorker();
  return new Promise((resolve, reject) => {
    const id = Math.random().toString(36).slice(2);
    pendingRequests.set(id, { generation: gen, reject });
    const handler = (ev: MessageEvent) => {
      if (gen !== workerGeneration || activeWorker !== worker) {
        activeWorker.removeEventListener("message", handler);
        return;
      }
      if (ev.data && ev.data.id === id) {
        activeWorker.removeEventListener("message", handler);
        pendingRequests.delete(id);
        if (ev.data.ok) resolve(ev.data.result);
        else reject(new Error(ev.data.error || "Worker error"));
      }
    };
    activeWorker.addEventListener("message", handler);
    activeWorker.postMessage({ id, type, payload });
  });
}

async function deleteIncompleteOutput(outputPath: string): Promise<{ removed: boolean; error: string | null }> {
  try {
    const parts = outputPath.split("/").filter(Boolean);
    const name = parts.pop();
    if (!name) return { removed: false, error: "Invalid output path" };
    let dir = await navigator.storage.getDirectory();
    for (const part of parts) {
      dir = await dir.getDirectoryHandle(part, { create: false });
    }
    await dir.removeEntry(name);
    return { removed: true, error: null };
  } catch (e) {
    const msg = e instanceof Error ? e.message : String(e);
    if (msg.includes("not be found") || (e as Error)?.name === "NotFoundError") {
      return { removed: true, error: null };
    }
    return { removed: false, error: msg };
  }
}

async function retryPendingCleanups(): Promise<void> {
  const active = new Set<string>();
  if (currentOutputPath && (jobState === "repairing" || jobState === "verifying")) {
    active.add(currentOutputPath);
  }
  for (let i = pendingCleanupPaths.length - 1; i >= 0; i--) {
    const p = pendingCleanupPaths[i];
    if (active.has(p)) continue;
    const r = await deleteIncompleteOutput(p);
    if (r.removed) pendingCleanupPaths.splice(i, 1);
  }
  await reconcilePendingCleanups(deleteIncompleteOutput, active);
}

async function cancelActiveOperation(): Promise<void> {
  if (jobState === "cancelling" || jobState === "idle") return;
  const wasRepairing = jobState === "repairing" || jobState === "verifying";
  setJobState("cancelling");
  btnCancel.disabled = true;
  btnExport.style.display = "none";
  hasValidOutput = false;
  stageText.textContent = "Cancelling operation and closing local handles...";

  if (importAbort) {
    importAbort.abort();
    importAbort = null;
  }

  if (wasRepairing && currentJob && jobState === "cancelling" && cancelView) {
    // Cooperative cancellation via SharedArrayBuffer + Atomics
    Atomics.store(cancelView, 0, 1);
    const targetPath = currentOutputPath || currentJob.outputPath;
    if (cancelFallbackTimer) clearTimeout(cancelFallbackTimer);
    cancelFallbackTimer = setTimeout(async () => {
      cancelFallbackTimer = null;
      if (jobState !== "cancelling") return;
      // Persist cleanup record BEFORE emergency worker termination
      const attemptId = `attempt_${attemptCounter}`;
      try {
        await recordPendingCleanup({
          id: `${currentJob?.jobId || "unknown"}:${attemptId}`,
          jobId: currentJob?.jobId || "unknown",
          attemptId,
          outputPath: targetPath,
          lastError: "Worker unresponsive to cooperative cancel",
        });
      } catch {
        // Proceed with termination even if IndexedDB persistence fails
      }
      // Emergency termination fallback
      terminateRecoveryWorker("Cancellation timeout — terminated worker");
      const rm = await deleteIncompleteOutput(targetPath);
      progressWrap.style.display = "none";
      btnCancel.style.display = "none";
      btnCancel.disabled = false;
      btnRepair.disabled = false;
      if (rm.removed) {
        await reconcilePendingCleanups(deleteIncompleteOutput);
        setJobState("cancelled");
        setBanner(
          recoveryBanner,
          "warn",
          "<strong>Recovery cancelled.</strong> Worker was force-stopped and incomplete output was removed. Original input and reference remain intact."
        );
      } else {
        pendingCleanupPaths.push(targetPath);
        setJobState("cleanup_pending");
        setBanner(
          recoveryBanner,
          "warn",
          `<strong>Recovery cancelled (cleanup pending).</strong> Worker was force-stopped, but browser storage kept the incomplete file temporarily locked (${rm.error}). It cannot be downloaded and will be retried on next reload.`
        );
      }
      await refreshQuota();
    }, 3000);
    return;
  }

  terminateRecoveryWorker("Cancelled by user");

  if (wasRepairing && currentJob) {
    const targetPath = currentOutputPath || currentJob.outputPath;
    const rm = await deleteIncompleteOutput(targetPath);
    progressWrap.style.display = "none";
    btnCancel.style.display = "none";
    btnCancel.disabled = false;
    btnRepair.disabled = false;
    if (rm.removed) {
      setJobState("cancelled");
      setBanner(
        recoveryBanner,
        "warn",
        "<strong>Recovery cancelled.</strong> Incomplete output was removed. Your original input and reference remain intact in local browser storage."
      );
    } else {
      pendingCleanupPaths.push(targetPath);
      setJobState("cleanup_pending");
      setBanner(
        recoveryBanner,
        "warn",
        `<strong>Recovery cancelled (cleanup pending).</strong> Incomplete output could not be deleted yet (${rm.error}). Original files remain intact.`
      );
    }
    await refreshQuota();
    return;
  }

  await clearCurrentJob("cancelled");
}

async function refreshQuota(): Promise<void> {
  if (!isOpfsSupported() || typeof Worker === "undefined" || typeof WebAssembly === "undefined") {
    compatBanner.textContent =
      "Your browser does not support OPFS, Web Workers, or WebAssembly required for local video repair. Please use a modern desktop Chromium, Firefox, or Safari browser.";
    compatBanner.style.display = "block";
    quotaInfo.textContent = "Browser local storage unavailable.";
    return;
  }
  const q = await checkStorageQuota(0);
  quotaInfo.textContent = `Available browser storage (OPFS): ${formatBytes(q.availableBytes)} of ${formatBytes(q.quotaBytes)}`;
}

async function clearCurrentJob(finalState: JobState = "idle"): Promise<void> {
  if (importAbort) {
    importAbort.abort();
    importAbort = null;
  }
  terminateRecoveryWorker("Job cleared");
  if (currentJob) {
    try {
      await cleanupJob(currentJob.jobId);
    } catch {
      // ignore
    }
    currentJob = null;
  }
  fileMeta.style.display = "none";
  progressWrap.style.display = "none";
  fileInput.value = "";
  refInput.value = "";
  btnRepair.disabled = true;
  btnCancel.style.display = "none";
  btnCancel.disabled = false;
  btnExport.style.display = "none";
  btnClear.style.display = "none";
  hideBanners();
  setJobState(finalState);
  await refreshQuota();
}

async function handleFileSelected(file: File): Promise<void> {
  await clearCurrentJob();
  const lower = file.name.toLowerCase();
  if (!lower.endsWith(".mp4") && !lower.endsWith(".mov")) {
    setBanner(diagBanner, "err", "Unsupported file type. Please select an <strong>MP4</strong> or <strong>MOV</strong> file.");
    return;
  }
  if (file.size <= 0) {
    setBanner(diagBanner, "err", "The selected file is empty (0 bytes).");
    return;
  }

  const requiredBytes = Math.ceil(file.size * 2.2);
  const q = await checkStorageQuota(requiredBytes);
  if (!q.sufficient) {
    setBanner(
      diagBanner,
      "err",
      `Insufficient browser storage. Estimated ${formatBytes(requiredBytes)} required, but only ${formatBytes(q.availableBytes)} available.`
    );
    return;
  }
  await requestPersistentStorage();

  currentFilename = file.name;
  metaName.textContent = file.name;
  metaSize.textContent = formatBytes(file.size);
  metaFormat.textContent = "Inspecting...";
  metaStrategy.textContent = "—";
  fileMeta.style.display = "grid";
  progressWrap.style.display = "block";
  progressFill.style.width = "0%";
  stageText.textContent = "Preparing local OPFS workspace...";
  btnCancel.style.display = "inline-block";
  btnClear.style.display = "inline-block";

  try {
    setJobState("importing");
    currentJob = await createJobWorkspace();
    importAbort = new AbortController();
    const myGen = workerGeneration;
    await importFileChunked(file, currentJob.inputPath, {
      signal: importAbort.signal,
      onProgress: (p) => {
        progressFill.style.width = `${p.percent}%`;
        stageText.textContent = `Copying to local browser storage: ${formatBytes(p.writtenBytes)} / ${formatBytes(p.totalBytes)}`;
      },
    });
    importAbort = null;
    if (myGen !== workerGeneration) return;

    setJobState("diagnosing");
    stageText.textContent = "Loading WebAssembly repair engine...";
    await callWorker("INITIALIZE");
    if (myGen !== workerGeneration) return;
    stageText.textContent = "Analysing recording...";
    const diag = await callWorker("DIAGNOSE", {
      inputPath: currentJob.inputPath,
      filename: currentFilename,
    });
    if (myGen !== workerGeneration) return;

    btnCancel.style.display = "none";
    progressWrap.style.display = "none";
    metaFormat.textContent = (diag.format || "unknown").toUpperCase();
    metaStrategy.textContent = diag.recommended_strategy || "None";

    const safeProblem = sanitizeEngineMessage(diag.detected_problem || "");
    if (diag.status === "healthy") {
      setBanner(diagBanner, "ok", `<strong>Healthy:</strong> ${safeProblem}`);
      btnRepair.disabled = true;
      setJobState("ready");
    } else if (diag.status === "repairable") {
      setBanner(
        diagBanner,
        "info",
        `<strong>What we detected:</strong> ${safeProblem}` +
          `<br><strong>Confidence:</strong> Confirmed structural issue` +
          `<br><strong>Recommended method:</strong> ${escapeHtml(String(diag.recommended_strategy || ""))} (no reference required)` +
          `<br><strong>What may be lost:</strong> Frames past the end of a truncated file cannot be recovered.`
      );
      btnRepair.disabled = false;
      setJobState("ready");
    } else if (diag.status === "reference_required") {
      setBanner(
        diagBanner,
        "warn",
        `<strong>What we detected:</strong> ${safeProblem}` +
          `<br><strong>Confidence:</strong> Confirmed structural issue` +
          `<br><strong>Recommended method:</strong> generic_scan (tries built-in camera profiles first, or uses your selected healthy reference)` +
          `<br><strong>Reference:</strong> Optional if a built-in camera profile matches; otherwise required.` +
          `<br><strong>What may be lost:</strong> Variable frame timing or minor metadata boxes.`
      );
      refWrap.style.display = "block";
      btnRepair.disabled = false;
      setJobState("ready");
    } else {
      setBanner(diagBanner, "err", `<strong>Unsupported:</strong> ${safeProblem}`);
      btnRepair.disabled = true;
      setJobState("failed");
    }
  } catch (err) {
    if (jobState === "cancelling" || jobState === "cancelled") return;
    btnCancel.style.display = "none";
    progressWrap.style.display = "none";
    setJobState("failed");
    const msg = err instanceof Error ? err.message : String(err);
    setBanner(diagBanner, "err", `Import or diagnosis failed: ${msg}`);
  }
}

async function runRecovery(): Promise<void> {
  if (!currentJob) return;
  await retryPendingCleanups();
  attemptCounter += 1;
  currentOutputPath = currentJob.outputPath.replace(
    /recovered\.mp4$/,
    `recovered_attempt_${attemptCounter}.mp4`
  );
  if (typeof SharedArrayBuffer !== "undefined" && self.crossOriginIsolated) {
    cancelSab = new SharedArrayBuffer(4);
    cancelView = new Int32Array(cancelSab);
    Atomics.store(cancelView, 0, 0);
  } else {
    cancelSab = null;
    cancelView = null;
  }
  const myGen = workerGeneration;
  hasValidOutput = false;
  btnRepair.disabled = true;
  btnExport.style.display = "none";
  btnCancel.style.display = "inline-block";
  btnCancel.disabled = false;
  progressWrap.style.display = "block";
  progressFill.style.width = "0%";
  stageText.textContent = "Recovering video...";
  recoveryBanner.style.display = "none";
  verifyBanner.style.display = "none";
  exportBanner.style.display = "none";
  setJobState("repairing");

  try {
    const rep = await callWorker("REPAIR", {
      inputPath: currentJob.inputPath,
      outputPath: currentOutputPath,
      referencePath: selectedRefPath || (hasReferenceInOpfs ? currentJob.referencePath : undefined),
      filename: currentFilename,
      cancelSab,
    });
    if (cancelFallbackTimer) {
      clearTimeout(cancelFallbackTimer);
      cancelFallbackTimer = null;
    }
    if (myGen !== workerGeneration) return;
    btnCancel.style.display = "none";
    btnCancel.disabled = false;

    if (rep.status === "canceled") {
      progressWrap.style.display = "none";
      btnRepair.disabled = false;
      const cleanOk = Boolean(rep.cleanup?.removed || !rep.cleanup?.existsAfter);
      if (cleanOk) {
        setJobState("cancelled");
        setBanner(
          recoveryBanner,
          "warn",
          "<strong>Recovery cancelled.</strong> All handles were closed and incomplete output was removed. Original input and reference remain intact."
        );
      } else {
        pendingCleanupPaths.push(currentOutputPath);
        setJobState("cleanup_pending");
        setBanner(
          recoveryBanner,
          "warn",
          `<strong>Recovery cancelled (cleanup pending).</strong> Incomplete output could not be removed yet (${rep.cleanup?.error || "locked"}).`
        );
      }
      return;
    }

    if (!rep.ok) {
      progressWrap.style.display = "none";
      if (rep.cleanup?.existsAfter) {
        pendingCleanupPaths.push(currentOutputPath);
      }
      setJobState("failed");
      btnRepair.disabled = false;
      setBanner(recoveryBanner, "err", `<strong>Recovery failed:</strong> ${sanitizeEngineMessage(rep.error || "Unknown error")}`);
      return;
    }

    const recLabel = rep.partial ? "Partially recovered" : "Recovered";
    const safeWarnings = Array.isArray(rep.warnings)
      ? rep.warnings.map((w: string) => sanitizeEngineMessage(w)).join(" ")
      : "";
    setBanner(
      recoveryBanner,
      rep.partial ? "warn" : "ok",
      `<strong>Recovery: ${recLabel}</strong> (${escapeHtml(String(rep.strategy_used || ""))}, ${formatBytes(rep.output_bytes)})` +
        (safeWarnings ? `<br>${safeWarnings}` : "")
    );

    setJobState("verifying");
    stageText.textContent = "Verifying output with WebCodecs...";
    const ver = await callWorker("VERIFY", {
      outputPath: currentOutputPath,
      filename: currentFilename,
      recoveryPartial: Boolean(rep.partial),
    });
    if (myGen !== workerGeneration) return;
    progressWrap.style.display = "none";

    const vKind =
      ver.status === "fully_validated"
        ? "ok"
        : ver.status === "partially_validated"
        ? "warn"
        : ver.status === "inconclusive"
        ? "info"
        : "err";
    const refFpsNote =
      rep.strategy_used === "generic_scan" && (selectedRefPath || hasReferenceInOpfs)
        ? `<br><strong>Check playback speed:</strong> Frame rate cannot be verified from a missing-index bitstream alone. Confirm the exported duration and speed match your original recording.`
        : "";
    setBanner(
      verifyBanner,
      vKind,
      `<strong>Verification: ${escapeHtml(String(ver.status).replace("_", " "))}</strong> (coverage: ${escapeHtml(String(ver.coverage))}, decoded frames: ${ver.decodedVideoFrames})<br>${escapeHtml(String(ver.explanation))}${refFpsNote}`
    );

    if (ver.status !== "invalid_output" && rep.output_bytes > 0) {
      hasValidOutput = true;
      btnExport.style.display = "inline-block";
      setJobState("completed");
    } else {
      hasValidOutput = false;
      setJobState("failed");
    }
  } catch (err) {
    if (cancelFallbackTimer) {
      clearTimeout(cancelFallbackTimer);
      cancelFallbackTimer = null;
    }
    if (myGen !== workerGeneration || jobState === "cancelling" || jobState === "cancelled" || jobState === "cleanup_pending") {
      return;
    }
    btnCancel.style.display = "none";
    btnCancel.disabled = false;
    progressWrap.style.display = "none";
    if (currentOutputPath) {
      const rm = await deleteIncompleteOutput(currentOutputPath);
      if (!rm.removed) pendingCleanupPaths.push(currentOutputPath);
    }
    setJobState("failed");
    btnRepair.disabled = false;
    setBanner(recoveryBanner, "err", `Recovery error: ${err instanceof Error ? err.message : String(err)}`);
  }
}

async function exportRecoveredFile(): Promise<void> {
  if (!currentJob || !hasValidOutput || !currentOutputPath) return;
  exportBanner.style.display = "none";
  const fh = await resolveFileHandle(currentOutputPath, false);
  const file = await fh.getFile();
  const ext = currentFilename.toLowerCase().endsWith(".mov") ? ".mov" : ".mp4";
  const stem = currentFilename.replace(/\.(mp4|mov)$/i, "") || "video";
  const suggestedName = `${stem}_repaired${ext}`;

  if (typeof (window as any).showSaveFilePicker === "function") {
    try {
      const saveHandle = await (window as any).showSaveFilePicker({ suggestedName });
      const writable = await saveHandle.createWritable();
      await file.stream().pipeTo(writable);
      setBanner(exportBanner, "ok", `<strong>Export complete:</strong> ${suggestedName}`);
      return;
    } catch (err) {
      if ((err as Error)?.name === "AbortError") {
        setBanner(exportBanner, "info", "<strong>Export cancelled.</strong> Your recovered file is still ready to save.");
        return;
      }
      setBanner(exportBanner, "err", `<strong>Export failed:</strong> ${err instanceof Error ? err.message : String(err)}`);
      return;
    }
  }

  // Fallback for browsers without File System Access API
  const url = URL.createObjectURL(file);
  const a = document.createElement("a");
  a.href = url;
  a.download = suggestedName;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setBanner(exportBanner, "info", `<strong>Download started:</strong> ${suggestedName}`);
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}

dropZone.addEventListener("click", () => fileInput.click());
dropZone.addEventListener("keydown", (e) => {
  if (e.key === "Enter" || e.key === " ") {
    e.preventDefault();
    fileInput.click();
  }
});
dropZone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropZone.classList.add("dragover");
});
dropZone.addEventListener("dragleave", () => dropZone.classList.remove("dragover"));
dropZone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropZone.classList.remove("dragover");
  if (e.dataTransfer?.files?.[0]) void handleFileSelected(e.dataTransfer.files[0]);
});
fileInput.addEventListener("change", () => {
  if (fileInput.files?.[0]) void handleFileSelected(fileInput.files[0]);
});
function renderRefCandidates(): void {
  if (!refCandidatesEl) return;
  refCandidatesEl.innerHTML = "";
  for (const c of refCandidates) {
    const row = document.createElement("div");
    row.style.cssText = "padding:0.45rem 0.6rem;border:1px solid #cbd5e1;border-radius:6px;background:#fff;font-size:0.85rem;display:flex;justify-content:space-between;align-items:center;gap:0.5rem";
    const info = document.createElement("div");
    const badge = c.status === "compatible" ? "Compatible" : c.status === "potentially_compatible" ? "Potentially compatible" : c.status === "incompatible" ? "Incompatible" : "Unable to determine";
    const metaParts: string[] = [];
    if (c.codec) metaParts.push(c.codec);
    if (c.resolution) metaParts.push(c.resolution);
    if (typeof c.fps === "number" && c.fps > 0) metaParts.push(`${c.fps} fps`);
    const metaLabel = metaParts.length ? ` · ${escapeHtml(metaParts.join(" · "))}` : "";
    const fpsCaveat =
      c.status === "compatible" || c.status === "potentially_compatible"
        ? `<br><span style="color:#b45309">Note: Probe checks bitstream data only — confirm the reference frame rate matches your original recording (mismatched fps can play at the wrong speed).</span>`
        : "";
    info.innerHTML = `<strong>${escapeHtml(c.name)}</strong> (${formatBytes(c.size)})${metaLabel} — <em>${badge}</em><br><span style="color:#475569">${escapeHtml(c.reason)}</span>${fpsCaveat}`;
    const actions = document.createElement("div");
    actions.style.cssText = "display:flex;gap:0.35rem;flex-shrink:0";
    const useBtn = document.createElement("button");
    useBtn.type = "button";
    useBtn.className = "btn";
    useBtn.textContent = selectedRefPath === c.opfsPath ? "Selected" : "Use";
    useBtn.disabled = selectedRefPath === c.opfsPath;
    useBtn.addEventListener("click", () => {
      selectedRefPath = c.opfsPath;
      hasReferenceInOpfs = true;
      renderRefCandidates();
    });
    const rmBtn = document.createElement("button");
    rmBtn.type = "button";
    rmBtn.className = "btn";
    rmBtn.textContent = "Remove";
    rmBtn.addEventListener("click", () => {
      refCandidates = refCandidates.filter((x) => x.id !== c.id);
      if (selectedRefPath === c.opfsPath) {
        selectedRefPath = refCandidates[0]?.opfsPath || null;
        hasReferenceInOpfs = Boolean(selectedRefPath);
      }
      renderRefCandidates();
    });
    actions.appendChild(useBtn);
    actions.appendChild(rmBtn);
    row.appendChild(info);
    row.appendChild(actions);
    refCandidatesEl.appendChild(row);
  }
}

refInput.addEventListener("change", async () => {
  const files = Array.from(refInput.files || []).slice(0, 3 - refCandidates.length);
  if (!files.length || !currentJob) return;
  for (const refFile of files) {
    const cid = Math.random().toString(36).slice(2, 8);
    const destPath = currentJob.referencePath.replace(/reference\.mp4$/, `ref_${cid}.mp4`);
    refStatus.textContent = `Checking reference candidate: ${refFile.name}...`;
    await importFileChunked(refFile, destPath);
    let check: any = { status: "unable_to_determine", coverage_pct: 0, reason: "Check unavailable." };
    try {
      check = await callWorker("CHECK_REFERENCE", {
        inputPath: currentJob.inputPath,
        referencePath: destPath,
        filename: currentFilename,
      });
    } catch {
      // keep unable_to_determine
    }
    const cand: RefCandidate = {
      id: cid,
      name: refFile.name,
      size: refFile.size,
      opfsPath: destPath,
      status: check.status || "unable_to_determine",
      coveragePct: check.coverage_pct || 0,
      reason: check.reason || "",
      codec: check.codec ?? null,
      resolution: check.resolution ?? null,
      fps: typeof check.fps === "number" ? check.fps : null,
    };
    refCandidates.push(cand);
    if (!selectedRefPath && (cand.status === "compatible" || cand.status === "potentially_compatible")) {
      selectedRefPath = cand.opfsPath;
      hasReferenceInOpfs = true;
    }
    renderRefCandidates();
  }
  refStatus.textContent = `${refCandidates.length}/3 reference candidate(s) loaded locally.`;
  btnRepair.disabled = false;
  refInput.value = "";
});
btnRepair.addEventListener("click", () => void runRecovery());
btnCancel.addEventListener("click", () => void cancelActiveOperation());
btnClear.addEventListener("click", () => void clearCurrentJob("idle"));
btnExport.addEventListener("click", () => void exportRecoveredFile());

void (async () => {
  await refreshQuota();
  await reconcilePendingCleanups(deleteIncompleteOutput);
})();
