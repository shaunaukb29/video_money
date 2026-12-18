import { upload, formatBytes } from "@upstash/blob/browser";

function initUploader(component) {
  const { parentElement, data, setTriggerValue } = component;
  if (!parentElement) return;

  const cfg = data || {};
  const routeUrl = cfg.routeUrl || "/api/upload?route=main";
  const jobId = cfg.jobId || "";
  const category = cfg.category || "main";
  const maxBytes = Number(cfg.maxBytes || 1073741824);
  const label = cfg.label || "Select MP4 or MOV video";

  const root = parentElement.querySelector(".uv-root");
  if (!root) return;

  const dropZone = root.querySelector(".uv-drop");
  const fileInput = root.querySelector(".uv-file");
  const titleEl = root.querySelector(".uv-title");
  const metaEl = root.querySelector(".uv-meta");
  const barEl = root.querySelector(".uv-bar-fill");
  const statusEl = root.querySelector(".uv-status");
  const pauseBtn = root.querySelector(".uv-pause");
  const resumeBtn = root.querySelector(".uv-resume");
  const cancelBtn = root.querySelector(".uv-cancel");
  const retryBtn = root.querySelector(".uv-retry");
  const actionsEl = root.querySelector(".uv-actions");

  if (titleEl) titleEl.textContent = label;

  let currentTask = null;
  let unsub = null;
  let startTime = 0;
  let lastLoaded = 0;
  let lastTime = 0;
  let speedBps = 0;

  function setButtons({ pause = false, resume = false, cancel = false, retry = false }) {
    pauseBtn.style.display = pause ? "inline-block" : "none";
    resumeBtn.style.display = resume ? "inline-block" : "none";
    cancelBtn.style.display = cancel ? "inline-block" : "none";
    retryBtn.style.display = retry ? "inline-block" : "none";
    actionsEl.style.display = (pause || resume || cancel || retry) ? "flex" : "none";
  }

  function renderSnapshot(snap, file) {
    const now = performance.now();
    const dt = (now - lastTime) / 1000;
    if (dt >= 0.4 && snap.loaded >= lastLoaded) {
      speedBps = (snap.loaded - lastLoaded) / dt;
      lastLoaded = snap.loaded;
      lastTime = now;
    }

    const pct = Math.max(0, Math.min(100, Math.round(snap.percent || 0)));
    barEl.style.width = pct + "%";

    const speedText = speedBps > 0 ? `${formatBytes(speedBps)}/s` : "calculating...";
    const remainingBytes = Math.max(0, snap.total - snap.loaded);
    const etaSec = speedBps > 0 ? Math.ceil(remainingBytes / speedBps) : null;
    const etaText = etaSec !== null ? `${etaSec}s left` : "";

    metaEl.textContent = `${file.name} (${formatBytes(snap.loaded)} / ${formatBytes(snap.total)}) • ${pct}%` +
      (snap.status === "uploading" ? ` • ${speedText} ${etaText}` : "");

    if (snap.status === "queued" || snap.status === "uploading") {
      statusEl.textContent = snap.stalled ? "Network stalled — retrying part..." : "Uploading directly to Upstash Blob...";
      statusEl.className = "uv-status uv-info";
      setButtons({ pause: snap.canPause, resume: false, cancel: true, retry: false });
    } else if (snap.status === "paused") {
      statusEl.textContent = "Upload paused.";
      statusEl.className = "uv-status uv-warn";
      setButtons({ pause: false, resume: true, cancel: true, retry: false });
    } else if (snap.status === "finishing") {
      statusEl.textContent = "Finalizing multipart upload...";
      statusEl.className = "uv-status uv-info";
      setButtons({ pause: false, resume: false, cancel: false, retry: false });
    } else if (snap.status === "done") {
      statusEl.textContent = "Upload complete and verified.";
      statusEl.className = "uv-status uv-ok";
      setButtons({});
    } else if (snap.status === "canceled") {
      statusEl.textContent = "Upload canceled.";
      statusEl.className = "uv-status uv-warn";
      setButtons({});
    } else if (snap.status === "error") {
      const msg = (snap.error && snap.error.message) ? snap.error.message : "Upload failed.";
      statusEl.textContent = `Error: ${msg}`;
      statusEl.className = "uv-status uv-err";
      setButtons({ pause: false, resume: false, cancel: true, retry: true });
    }
  }

  function startUpload(file) {
    if (!file) return;
    const lower = file.name.toLowerCase();
    if (!lower.endsWith(".mp4") && !lower.endsWith(".mov")) {
      statusEl.textContent = "Only MP4 and MOV files are supported.";
      statusEl.className = "uv-status uv-err";
      return;
    }
    if (file.size <= 0) {
      statusEl.textContent = "Selected file is empty (0 bytes).";
      statusEl.className = "uv-status uv-err";
      return;
    }
    if (file.size > maxBytes) {
      statusEl.textContent = `File exceeds limit of ${formatBytes(maxBytes)}.`;
      statusEl.className = "uv-status uv-err";
      return;
    }

    if (currentTask) {
      try { currentTask.cancel(); } catch (_) {}
    }
    if (unsub) {
      try { unsub(); } catch (_) {}
    }

    startTime = performance.now();
    lastTime = startTime;
    lastLoaded = 0;
    speedBps = 0;

    const task = upload(file, {
      route: routeUrl,
      input: { job_id: jobId, category },
    });
    currentTask = task;

    unsub = task.subscribe(() => {
      renderSnapshot(task.snapshot(), file);
    });
    renderSnapshot(task.snapshot(), file);

    task.done.then((blob) => {
      const payload = (blob && blob.data && typeof blob.data === "object") ? blob.data : {};
      setTriggerValue("upload_event", {
        event: "done",
        category,
        job_id: payload.job_id || jobId,
        object_key: payload.object_key || blob.path,
        original_filename: payload.original_filename || file.name,
        size: payload.size || blob.size || file.size,
        etag: payload.etag || blob.etag || "",
      });
    }).catch((err) => {
      const snap = task.snapshot();
      if (snap.status === "canceled") {
        setTriggerValue("upload_event", { event: "canceled", category, job_id: jobId });
      } else {
        setTriggerValue("upload_event", {
          event: "error",
          category,
          job_id: jobId,
          message: (err && err.message) ? err.message : "Upload failed",
        });
      }
    });
  }

  dropZone.addEventListener("click", () => fileInput.click());
  dropZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropZone.classList.add("uv-dragover");
  });
  dropZone.addEventListener("dragleave", () => dropZone.classList.remove("uv-dragover"));
  dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZone.classList.remove("uv-dragover");
    if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0]) {
      startUpload(e.dataTransfer.files[0]);
    }
  });
  fileInput.addEventListener("change", () => {
    if (fileInput.files && fileInput.files[0]) {
      startUpload(fileInput.files[0]);
    }
  });

  pauseBtn.addEventListener("click", () => { if (currentTask) currentTask.pause(); });
  resumeBtn.addEventListener("click", () => { if (currentTask) currentTask.resume(); });
  cancelBtn.addEventListener("click", () => { if (currentTask) currentTask.cancel(); });
  retryBtn.addEventListener("click", () => { if (currentTask) currentTask.retry(); });
}

export default initUploader;
