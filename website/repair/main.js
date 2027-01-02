// web/src/storage/cleanup_store.ts
var DB_NAME = "footagefix_cleanup_v1";
var STORE_NAME = "pending_cleanups";
var DB_VERSION = 1;
function openCleanupDb() {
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
async function recordPendingCleanup(rec) {
  const full = {
    ...rec,
    status: "cleanup_pending",
    createdAt: Date.now(),
    lastAttemptAt: null,
    retryCount: 0
  };
  const db = await openCleanupDb();
  await new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, "readwrite");
    tx.objectStore(STORE_NAME).put(full);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error || new Error("Failed to persist cleanup record"));
  });
  db.close();
  return full;
}
async function listPendingCleanups() {
  const db = await openCleanupDb();
  const rows = await new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, "readonly");
    const req = tx.objectStore(STORE_NAME).getAll();
    req.onsuccess = () => resolve(req.result || []);
    req.onerror = () => reject(req.error || new Error("Failed to read cleanup records"));
  });
  db.close();
  return rows;
}
async function updateCleanupRecord(rec) {
  const db = await openCleanupDb();
  await new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, "readwrite");
    tx.objectStore(STORE_NAME).put(rec);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error || new Error("Failed to update cleanup record"));
  });
  db.close();
}
async function removeCleanupRecord(id) {
  const db = await openCleanupDb();
  await new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, "readwrite");
    tx.objectStore(STORE_NAME).delete(id);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error || new Error("Failed to delete cleanup record"));
  });
  db.close();
}
async function reconcilePendingCleanups(deleteFn, activePaths = /* @__PURE__ */ new Set(), maxRetries = 5) {
  const out = { checked: 0, removed: 0, failed: 0, pending: 0 };
  let records;
  try {
    records = await listPendingCleanups();
  } catch {
    return out;
  }
  for (const rec of records) {
    if (activePaths.has(rec.outputPath) || !rec.outputPath.includes("/output/")) {
      continue;
    }
    out.checked += 1;
    const rm = await deleteFn(rec.outputPath);
    if (rm.removed) {
      await removeCleanupRecord(rec.id).catch(() => {
      });
      out.removed += 1;
    } else {
      const nextRetries = rec.retryCount + 1;
      const nextStatus = nextRetries >= maxRetries ? "cleanup_failed" : "cleanup_pending";
      await updateCleanupRecord({
        ...rec,
        status: nextStatus,
        lastAttemptAt: Date.now(),
        retryCount: nextRetries,
        lastError: rm.error || "Unknown deletion failure"
      }).catch(() => {
      });
      if (nextStatus === "cleanup_failed") out.failed += 1;
      else out.pending += 1;
    }
  }
  return out;
}

// web/src/storage/opfs.ts
var ROOT_DIR = "video-repair";
var JOBS_DIR = "jobs";
var DEFAULT_CHUNK_BYTES = 4 * 1024 * 1024;
function isOpfsSupported() {
  return typeof navigator !== "undefined" && "storage" in navigator && typeof navigator.storage.getDirectory === "function";
}
async function checkStorageQuota(requiredBytes = 0) {
  if (!isOpfsSupported() || typeof navigator.storage.estimate !== "function") {
    return {
      supported: false,
      usageBytes: 0,
      quotaBytes: 0,
      availableBytes: 0,
      persisted: false,
      sufficient: false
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
    sufficient: availableBytes >= requiredBytes
  };
}
async function requestPersistentStorage() {
  if (typeof navigator !== "undefined" && navigator.storage && typeof navigator.storage.persist === "function") {
    try {
      return await navigator.storage.persist();
    } catch {
      return false;
    }
  }
  return false;
}
function generateJobId() {
  const bytes = new Uint8Array(12);
  crypto.getRandomValues(bytes);
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}
async function getJobsRoot() {
  const root = await navigator.storage.getDirectory();
  const appDir = await root.getDirectoryHandle(ROOT_DIR, { create: true });
  return appDir.getDirectoryHandle(JOBS_DIR, { create: true });
}
async function createJobWorkspace(jobId = generateJobId()) {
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
    outputPath: `${ROOT_DIR}/${JOBS_DIR}/${jobId}/output/recovered.mp4`
  };
}
async function resolveFileHandle(relativePath, create = false) {
  const parts = relativePath.split("/").filter(Boolean);
  if (parts.length === 0) {
    throw new Error("Invalid OPFS path.");
  }
  let dir = await navigator.storage.getDirectory();
  for (let i = 0; i < parts.length - 1; i++) {
    dir = await dir.getDirectoryHandle(parts[i], { create });
  }
  return dir.getFileHandle(parts[parts.length - 1], { create });
}
async function importFileChunked(file, destPath, options = {}) {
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
        percent: file.size > 0 ? Math.round(offset / file.size * 100) : 100
      });
    }
    await writable.close();
    return { writtenBytes: offset };
  } catch (err) {
    try {
      await writable.abort();
    } catch {
    }
    throw err;
  }
}
async function cleanupJob(jobId) {
  const jobsRoot = await getJobsRoot();
  await jobsRoot.removeEntry(jobId, { recursive: true });
}

// web/src/main.ts
function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`;
}
function escapeHtml(text) {
  return text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}
function sanitizeEngineMessage(msg) {
  const cleaned = msg.replace(/\s*\(`footagefix\s+[^`]*`\)/gi, "").replace(/\s*with\s+`footagefix\s+[^`]*`/gi, "").replace(/`footagefix\s+[^`]*`/gi, "").replace(/(^|[.!?]\s+)FootageFix\b/g, "$1This tool").replace(/\bFootageFix\b/g, "this tool").replace(/\s{2,}/g, " ").replace(/\s+\./g, ".").trim();
  return escapeHtml(cleaned);
}
var compatBanner = document.getElementById("compat-banner");
var dropZone = document.getElementById("drop-zone");
var fileInput = document.getElementById("file-input");
var quotaInfo = document.getElementById("quota-info");
var fileMeta = document.getElementById("file-meta");
var metaName = document.getElementById("meta-name");
var metaSize = document.getElementById("meta-size");
var metaFormat = document.getElementById("meta-format");
var metaStrategy = document.getElementById("meta-strategy");
var progressWrap = document.getElementById("progress-wrap");
var progressFill = document.getElementById("progress-fill");
var stageText = document.getElementById("stage-text");
var btnRepair = document.getElementById("btn-repair");
var btnCancel = document.getElementById("btn-cancel");
var btnExport = document.getElementById("btn-export");
var btnClear = document.getElementById("btn-clear");
var diagBanner = document.getElementById("diag-banner");
var refWrap = document.getElementById("ref-wrap");
var refInput = document.getElementById("ref-input");
var refStatus = document.getElementById("ref-status");
var refCandidatesEl = document.getElementById("ref-candidates");
var recoveryBanner = document.getElementById("recovery-banner");
var refCandidates = [];
var selectedRefPath = null;
var verifyBanner = document.getElementById("verify-banner");
var exportBanner = document.getElementById("export-banner");
var currentJob = null;
var currentOutputPath = "";
var attemptCounter = 0;
var currentFilename = "";
var hasReferenceInOpfs = false;
var hasValidOutput = false;
var importAbort = null;
var worker = null;
var workerGeneration = 0;
var cancelSab = null;
var cancelView = null;
var cancelFallbackTimer = null;
var pendingCleanupPaths = [];
var jobState = "idle";
var pendingRequests = /* @__PURE__ */ new Map();
function setJobState(next) {
  jobState = next;
  document.body.dataset.jobState = next;
}
setJobState("idle");
function setBanner(el, kind, html) {
  el.className = `banner banner-${kind}`;
  el.innerHTML = html;
  el.style.display = "block";
}
function hideBanners() {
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
function terminateRecoveryWorker(reason = "Worker terminated by cancellation") {
  const oldGeneration = workerGeneration;
  workerGeneration += 1;
  if (worker) {
    try {
      worker.terminate();
    } catch {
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
function ensureWorker() {
  if (!worker) {
    const gen = workerGeneration;
    const w = new Worker("./recovery.worker.js", { type: "module" });
    w.addEventListener("message", (ev) => {
      if (gen !== workerGeneration || w !== worker) return;
      if (ev.data?.type === "PROGRESS" && ev.data.progress) {
        const p = ev.data.progress;
        stageText.textContent = p.stage || "Processing...";
        if (p.total > 0) {
          progressFill.style.width = `${Math.min(100, Math.round(p.done / p.total * 100))}%`;
        }
      }
    });
    worker = w;
  }
  return { instance: worker, generation: workerGeneration };
}
function callWorker(type, payload = {}) {
  const { instance: activeWorker, generation: gen } = ensureWorker();
  return new Promise((resolve, reject) => {
    const id = Math.random().toString(36).slice(2);
    pendingRequests.set(id, { generation: gen, reject });
    const handler = (ev) => {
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
async function deleteIncompleteOutput(outputPath) {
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
    if (msg.includes("not be found") || e?.name === "NotFoundError") {
      return { removed: true, error: null };
    }
    return { removed: false, error: msg };
  }
}
async function retryPendingCleanups() {
  const active = /* @__PURE__ */ new Set();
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
async function cancelActiveOperation() {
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
    Atomics.store(cancelView, 0, 1);
    const targetPath = currentOutputPath || currentJob.outputPath;
    if (cancelFallbackTimer) clearTimeout(cancelFallbackTimer);
    cancelFallbackTimer = setTimeout(async () => {
      cancelFallbackTimer = null;
      if (jobState !== "cancelling") return;
      const attemptId = `attempt_${attemptCounter}`;
      try {
        await recordPendingCleanup({
          id: `${currentJob?.jobId || "unknown"}:${attemptId}`,
          jobId: currentJob?.jobId || "unknown",
          attemptId,
          outputPath: targetPath,
          lastError: "Worker unresponsive to cooperative cancel"
        });
      } catch {
      }
      terminateRecoveryWorker("Cancellation timeout \u2014 terminated worker");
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
    }, 3e3);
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
async function refreshQuota() {
  if (!isOpfsSupported() || typeof Worker === "undefined" || typeof WebAssembly === "undefined") {
    compatBanner.textContent = "Your browser does not support OPFS, Web Workers, or WebAssembly required for local video repair. Please use a modern desktop Chromium, Firefox, or Safari browser.";
    compatBanner.style.display = "block";
    quotaInfo.textContent = "Browser local storage unavailable.";
    return;
  }
  const q = await checkStorageQuota(0);
  quotaInfo.textContent = `Available browser storage (OPFS): ${formatBytes(q.availableBytes)} of ${formatBytes(q.quotaBytes)}`;
}
async function clearCurrentJob(finalState = "idle") {
  if (importAbort) {
    importAbort.abort();
    importAbort = null;
  }
  terminateRecoveryWorker("Job cleared");
  if (currentJob) {
    try {
      await cleanupJob(currentJob.jobId);
    } catch {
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
async function handleFileSelected(file) {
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
  metaStrategy.textContent = "\u2014";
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
      }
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
      filename: currentFilename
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
        `<strong>What we detected:</strong> ${safeProblem}<br><strong>Confidence:</strong> Confirmed structural issue<br><strong>Recommended method:</strong> ${escapeHtml(String(diag.recommended_strategy || ""))} (no reference required)<br><strong>What may be lost:</strong> Frames past the end of a truncated file cannot be recovered.`
      );
      btnRepair.disabled = false;
      setJobState("ready");
    } else if (diag.status === "reference_required") {
      setBanner(
        diagBanner,
        "warn",
        `<strong>What we detected:</strong> ${safeProblem}<br><strong>Confidence:</strong> Confirmed structural issue<br><strong>Recommended method:</strong> generic_scan (tries built-in camera profiles first, or uses your selected healthy reference)<br><strong>Reference:</strong> Optional if a built-in camera profile matches; otherwise required.<br><strong>What may be lost:</strong> Variable frame timing or minor metadata boxes.`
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
async function runRecovery() {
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
      referencePath: selectedRefPath || (hasReferenceInOpfs ? currentJob.referencePath : void 0),
      filename: currentFilename,
      cancelSab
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
    const safeWarnings = Array.isArray(rep.warnings) ? rep.warnings.map((w) => sanitizeEngineMessage(w)).join(" ") : "";
    setBanner(
      recoveryBanner,
      rep.partial ? "warn" : "ok",
      `<strong>Recovery: ${recLabel}</strong> (${escapeHtml(String(rep.strategy_used || ""))}, ${formatBytes(rep.output_bytes)})` + (safeWarnings ? `<br>${safeWarnings}` : "")
    );
    setJobState("verifying");
    stageText.textContent = "Verifying output with WebCodecs...";
    const ver = await callWorker("VERIFY", {
      outputPath: currentOutputPath,
      filename: currentFilename,
      recoveryPartial: Boolean(rep.partial)
    });
    if (myGen !== workerGeneration) return;
    progressWrap.style.display = "none";
    const vKind = ver.status === "fully_validated" ? "ok" : ver.status === "partially_validated" ? "warn" : ver.status === "inconclusive" ? "info" : "err";
    const refFpsNote = rep.strategy_used === "generic_scan" && (selectedRefPath || hasReferenceInOpfs) ? `<br><strong>Check playback speed:</strong> Frame rate cannot be verified from a missing-index bitstream alone. Confirm the exported duration and speed match your original recording.` : "";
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
async function exportRecoveredFile() {
  if (!currentJob || !hasValidOutput || !currentOutputPath) return;
  exportBanner.style.display = "none";
  const fh = await resolveFileHandle(currentOutputPath, false);
  const file = await fh.getFile();
  const ext = currentFilename.toLowerCase().endsWith(".mov") ? ".mov" : ".mp4";
  const stem = currentFilename.replace(/\.(mp4|mov)$/i, "") || "video";
  const suggestedName = `${stem}_repaired${ext}`;
  if (typeof window.showSaveFilePicker === "function") {
    try {
      const saveHandle = await window.showSaveFilePicker({ suggestedName });
      const writable = await saveHandle.createWritable();
      await file.stream().pipeTo(writable);
      setBanner(exportBanner, "ok", `<strong>Export complete:</strong> ${suggestedName}`);
      return;
    } catch (err) {
      if (err?.name === "AbortError") {
        setBanner(exportBanner, "info", "<strong>Export cancelled.</strong> Your recovered file is still ready to save.");
        return;
      }
      setBanner(exportBanner, "err", `<strong>Export failed:</strong> ${err instanceof Error ? err.message : String(err)}`);
      return;
    }
  }
  const url = URL.createObjectURL(file);
  const a = document.createElement("a");
  a.href = url;
  a.download = suggestedName;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setBanner(exportBanner, "info", `<strong>Download started:</strong> ${suggestedName}`);
  setTimeout(() => URL.revokeObjectURL(url), 1e4);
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
function renderRefCandidates() {
  if (!refCandidatesEl) return;
  refCandidatesEl.innerHTML = "";
  for (const c of refCandidates) {
    const row = document.createElement("div");
    row.style.cssText = "padding:0.45rem 0.6rem;border:1px solid #cbd5e1;border-radius:6px;background:#fff;font-size:0.85rem;display:flex;justify-content:space-between;align-items:center;gap:0.5rem";
    const info = document.createElement("div");
    const badge = c.status === "compatible" ? "Compatible" : c.status === "potentially_compatible" ? "Potentially compatible" : c.status === "incompatible" ? "Incompatible" : "Unable to determine";
    const metaParts = [];
    if (c.codec) metaParts.push(c.codec);
    if (c.resolution) metaParts.push(c.resolution);
    if (typeof c.fps === "number" && c.fps > 0) metaParts.push(`${c.fps} fps`);
    const metaLabel = metaParts.length ? ` \xB7 ${escapeHtml(metaParts.join(" \xB7 "))}` : "";
    const fpsCaveat = c.status === "compatible" || c.status === "potentially_compatible" ? `<br><span style="color:#b45309">Note: Probe checks bitstream data only \u2014 confirm the reference frame rate matches your original recording (mismatched fps can play at the wrong speed).</span>` : "";
    info.innerHTML = `<strong>${escapeHtml(c.name)}</strong> (${formatBytes(c.size)})${metaLabel} \u2014 <em>${badge}</em><br><span style="color:#475569">${escapeHtml(c.reason)}</span>${fpsCaveat}`;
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
    let check = { status: "unable_to_determine", coverage_pct: 0, reason: "Check unavailable." };
    try {
      check = await callWorker("CHECK_REFERENCE", {
        inputPath: currentJob.inputPath,
        referencePath: destPath,
        filename: currentFilename
      });
    } catch {
    }
    const cand = {
      id: cid,
      name: refFile.name,
      size: refFile.size,
      opfsPath: destPath,
      status: check.status || "unable_to_determine",
      coveragePct: check.coverage_pct || 0,
      reason: check.reason || "",
      codec: check.codec ?? null,
      resolution: check.resolution ?? null,
      fps: typeof check.fps === "number" ? check.fps : null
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
