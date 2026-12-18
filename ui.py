"""Free Online Video Repair & Recovery — Streamlit UI."""

from __future__ import annotations

import hashlib
import threading
from pathlib import Path

import streamlit as st

from src.cleanup import cleanup_expired_jobs, cleanup_job
from src.config import AppConfig, load_config
from src.diagnostics import DiagnosisSummary, RecoveryState, run_diagnosis
from src.engine_bootstrap import resolve_or_fetch_footagefix
from src.repair.base import RepairRequest
from src.repair.footagefix import FootageFixEngine
from src.reporting import FinalRecoveryReport, build_final_report, validate_recovered_output
from src.storage import JobWorkspace, build_repaired_filename, sanitize_filename
from src.upstash_storage import UploadRegistry, UpstashBlobService, UpstashStorageError

_JOB_SEMAPHORE_LOCK = threading.Lock()
_JOB_SEMAPHORE: threading.Semaphore | None = None


def _get_job_semaphore(max_concurrent: int) -> threading.Semaphore:
    global _JOB_SEMAPHORE
    with _JOB_SEMAPHORE_LOCK:
        if _JOB_SEMAPHORE is None:
            _JOB_SEMAPHORE = threading.Semaphore(max(1, max_concurrent))
        return _JOB_SEMAPHORE


@st.cache_resource
def _startup_engine_binary(
    footagefix_bin_str: str | None,
    release_url: str | None,
    expected_sha256: str | None,
) -> Path | None:
    cfg = load_config()
    return resolve_or_fetch_footagefix(cfg)


@st.cache_resource
def _get_upstash_service() -> UpstashBlobService | None:
    cfg = load_config()
    if not cfg.upstash.is_configured:
        return None
    registry = UploadRegistry(state_file=cfg.temp_root / ".upstash_uploads.json")
    return UpstashBlobService(cfg.upstash, registry=registry)


def _format_bytes(size: int | None) -> str:
    if size is None:
        return "Unknown"
    if size < 1024:
        return f"{size} B"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} KB"
    if size < 1024 * 1024 * 1024:
        return f"{size / (1024 * 1024):.2f} MB"
    return f"{size / (1024 * 1024 * 1024):.2f} GB"


def _format_duration(seconds: float | None) -> str:
    if seconds is None:
        return "Unknown"
    if seconds < 60:
        return f"{seconds:.2f} s"
    mins = int(seconds // 60)
    rem = seconds % 60
    return f"{mins}m {rem:.1f}s"


def _file_signature(uploaded_file) -> str | None:
    if uploaded_file is None:
        return None
    raw_id = f"{uploaded_file.name}:{uploaded_file.size}"
    return hashlib.sha256(raw_id.encode("utf-8")).hexdigest()[:16]


def _reset_session(workspace_root: Path | None, upstash_svc: UpstashBlobService | None) -> None:
    if upstash_svc is not None:
        for state_key in ("upstash_main", "upstash_ref"):
            meta = st.session_state.get(state_key)
            if isinstance(meta, dict) and meta.get("object_key"):
                try:
                    upstash_svc.delete_object(meta["object_key"])
                except UpstashStorageError:
                    pass
    if workspace_root is not None:
        cleanup_job(workspace_root)
    for key in (
        "job_id",
        "workspace_root",
        "input_path",
        "input_name",
        "input_sig",
        "ref_path",
        "ref_name",
        "ref_sig",
        "upstash_main",
        "upstash_ref",
        "diagnosis",
        "final_report",
        "output_path",
    ):
        st.session_state.pop(key, None)


def _ensure_workspace(cfg: AppConfig) -> JobWorkspace:
    job_id = st.session_state.get("job_id")
    ws = JobWorkspace.create(cfg.temp_root, job_id=job_id)
    st.session_state["job_id"] = ws.job_id
    st.session_state["workspace_root"] = str(ws.root)
    return ws


def _stage_local_uploads(
    cfg: AppConfig,
    ws: JobWorkspace,
    broken_file,
    ref_file,
) -> tuple[Path, Path | None]:
    broken_sig = _file_signature(broken_file)
    if st.session_state.get("input_sig") != broken_sig or not st.session_state.get("input_path"):
        for old_file in ws.input_dir.iterdir():
            old_file.unlink(missing_ok=True)
        for old_out in ws.output_dir.iterdir():
            old_out.unlink(missing_ok=True)
        st.session_state.pop("diagnosis", None)
        st.session_state.pop("final_report", None)
        st.session_state.pop("output_path", None)

        input_path = ws.save_stream(
            broken_file,
            broken_file.name,
            role="input",
            max_bytes=cfg.max_upload_bytes,
        )
        st.session_state["input_path"] = str(input_path)
        st.session_state["input_name"] = broken_file.name
        st.session_state["input_sig"] = broken_sig
    else:
        input_path = Path(st.session_state["input_path"])

    ref_path: Path | None = None
    if ref_file is not None:
        ref_sig = _file_signature(ref_file)
        if st.session_state.get("ref_sig") != ref_sig or not st.session_state.get("ref_path"):
            for old_ref in ws.reference_dir.iterdir():
                old_ref.unlink(missing_ok=True)
            ref_path = ws.save_stream(
                ref_file,
                ref_file.name,
                role="reference",
                max_bytes=cfg.max_upload_bytes,
            )
            st.session_state["ref_path"] = str(ref_path)
            st.session_state["ref_name"] = ref_file.name
            st.session_state["ref_sig"] = ref_sig
        else:
            ref_path = Path(st.session_state["ref_path"])
    else:
        for old_ref in ws.reference_dir.iterdir():
            old_ref.unlink(missing_ok=True)
        st.session_state.pop("ref_path", None)
        st.session_state.pop("ref_name", None)
        st.session_state.pop("ref_sig", None)

    return input_path, ref_path


def _retrieve_upstash_to_workspace(
    cfg: AppConfig,
    ws: JobWorkspace,
    upstash_svc: UpstashBlobService,
    main_meta: dict,
    ref_meta: dict | None,
) -> tuple[Path, Path | None]:
    obj_key = str(main_meta["object_key"])
    orig_name = str(main_meta.get("original_filename") or "video.mp4")
    expected_size = int(main_meta.get("size") or 0)

    if expected_size > cfg.max_processing_bytes:
        raise ValueError(
            f"Uploaded file ({_format_bytes(expected_size)}) exceeds the current server "
            f"processing limit ({cfg.max_processing_mb} MB)."
        )

    main_sig = f"upstash:{obj_key}:{expected_size}"
    if st.session_state.get("input_sig") != main_sig or not st.session_state.get("input_path"):
        for old_file in ws.input_dir.iterdir():
            old_file.unlink(missing_ok=True)
        for old_out in ws.output_dir.iterdir():
            old_out.unlink(missing_ok=True)
        dest = (ws.input_dir / sanitize_filename(orig_name)).resolve()
        upstash_svc.stream_to_path(obj_key, dest, expected_size=expected_size or None)
        upstash_svc.delete_object(obj_key)
        st.session_state["input_path"] = str(dest)
        st.session_state["input_name"] = orig_name
        st.session_state["input_sig"] = main_sig
    else:
        dest = Path(st.session_state["input_path"])

    ref_dest: Path | None = None
    if ref_meta and ref_meta.get("object_key"):
        ref_key = str(ref_meta["object_key"])
        ref_name = str(ref_meta.get("original_filename") or "reference.mp4")
        ref_size = int(ref_meta.get("size") or 0)
        ref_sig = f"upstash:{ref_key}:{ref_size}"
        if st.session_state.get("ref_sig") != ref_sig or not st.session_state.get("ref_path"):
            for old_ref in ws.reference_dir.iterdir():
                old_ref.unlink(missing_ok=True)
            ref_dest = (ws.reference_dir / sanitize_filename(ref_name)).resolve()
            upstash_svc.stream_to_path(ref_key, ref_dest, expected_size=ref_size or None)
            upstash_svc.delete_object(ref_key)
            st.session_state["ref_path"] = str(ref_dest)
            st.session_state["ref_name"] = ref_name
            st.session_state["ref_sig"] = ref_sig
        else:
            ref_dest = Path(st.session_state["ref_path"])

    return dest, ref_dest


def _render_diagnosis(diag: DiagnosisSummary) -> None:
    st.subheader("Diagnosis")
    if diag.state == RecoveryState.HEALTHY:
        st.success(f"**{diag.state_label}**")
    elif diag.state == RecoveryState.REPAIRABLE:
        st.info(f"**{diag.state_label}**")
    elif diag.state == RecoveryState.REFERENCE_REQUIRED:
        st.warning(f"**{diag.state_label}**")
    else:
        st.error(f"**{diag.state_label}**")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Format", diag.detected_format)
    col2.metric("File Size", _format_bytes(diag.file_size_bytes))
    col3.metric("Duration", _format_duration(diag.duration_seconds))
    col4.metric("Method", diag.suggested_method or "None")

    st.markdown(f"**Detected issue:** {diag.detected_damage}")
    st.markdown(f"**Video stream:** {diag.video_stream_desc or 'Not detected'}")
    st.markdown(f"**Audio stream:** {diag.audio_stream_desc or 'Not detected'}")

    if diag.reference_required:
        st.info(
            "Please upload a **healthy reference video** from the same camera with the same "
            "resolution, frame rate, and codec settings above, then click **Analyze Video** again."
        )


def _render_report(report: FinalRecoveryReport, output_path: Path | None) -> None:
    st.subheader("Recovery Result")
    val = report.validation
    if val.state == RecoveryState.RECOVERED:
        st.success(f"**{val.state_label}** — {val.verdict_text}")
    elif val.state == RecoveryState.PARTIALLY_RECOVERED:
        st.warning(f"**{val.state_label}** — {val.verdict_text}")
    else:
        st.error(f"**{val.state_label}** — {val.verdict_text}")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Original File**")
        st.write(f"- Name: `{report.original_filename}`")
        st.write(f"- Size: {_format_bytes(report.original_size_bytes)}")
        st.write(f"- Duration: {_format_duration(report.original_duration_seconds)}")
    with c2:
        st.markdown("**Recovered File**")
        st.write(f"- Name: `{report.repaired_filename}`")
        st.write(f"- Size: {_format_bytes(report.recovered_size_bytes)}")
        st.write(f"- Duration: {_format_duration(report.recovered_duration_seconds)}")
        st.write(
            f"- Streams: {report.recovered_video_streams} video, "
            f"{report.recovered_audio_streams} audio"
        )

    if report.strategy_used:
        st.write(f"**Strategy used:** `{report.strategy_used}`")

    if report.summary_lines:
        with st.expander("Recovery details", expanded=True):
            for line in report.summary_lines:
                st.write(f"- {line}")

    if val.known_issues:
        with st.expander("Known lost sections or validation warnings", expanded=True):
            for issue in val.known_issues:
                st.write(f"- {issue}")

    if (
        val.output_exists
        and output_path is not None
        and output_path.is_file()
        and report.recovered_video_streams > 0
    ):
        with output_path.open("rb") as fh:
            st.download_button(
                label="Download Repaired Video",
                data=fh,
                file_name=report.repaired_filename,
                mime="video/mp4",
                type="primary",
                use_container_width=True,
            )


def main() -> None:
    st.set_page_config(
        page_title="Free Online Video Repair",
        page_icon="🎬",
        layout="centered",
    )

    cfg = load_config()
    cleanup_expired_jobs(
        cfg.temp_root,
        cfg.job_ttl_minutes,
        exclude_job_id=st.session_state.get("job_id"),
    )

    st.title("Free Online Video Repair")
    st.write(
        "Upload a corrupted or damaged video, diagnose the problem and attempt to recover it. "
        "Download your repaired video without registration or payment."
    )

    verified_bin = _startup_engine_binary(
        str(cfg.footagefix_bin) if cfg.footagefix_bin else None,
        cfg.footagefix_release_url,
        cfg.footagefix_sha256,
    )
    engine = FootageFixEngine(
        binary_path=verified_bin,
        ffmpeg_path=cfg.ffmpeg_bin,
        expected_sha256=cfg.footagefix_sha256,
    )

    if not engine.is_available() or cfg.ffprobe_bin is None or cfg.ffmpeg_bin is None:
        st.error(
            "Internal service error: the video repair engine or FFmpeg tools are not available "
            "on this server. Repair cannot be performed right now."
        )
        return

    upstash_svc = _get_upstash_service()
    use_upstash = upstash_svc is not None

    with st.expander("Supported formats & current limits", expanded=False):
        upload_cap_label = (
            f"{cfg.upstash.max_upload_mb} MB (direct browser upload), "
            f"{cfg.max_processing_mb} MB server processing cap"
            if use_upstash
            else f"{cfg.max_upload_mb} MB per file"
        )
        st.markdown(
            f"- **Supported containers:** MP4, MOV\n"
            f"- **Not currently supported:** AVCHD (`.MTS`/`.M2TS`), MXF, Blackmagic BRAW, ProRes RAW, VP9\n"
            f"- **Current limits:** {upload_cap_label}\n"
            f"- **Privacy:** Uploaded recordings are transferred to our server for processing, "
            f"kept in an isolated temporary folder for recovery and download, and automatically "
            f"deleted after {cfg.job_ttl_minutes} minutes or when you clear your session. "
            f"Recordings are never used to train models or published."
        )

    broken_file = None
    ref_file = None
    ws = _ensure_workspace(cfg)

    if use_upstash:
        from src.components.upstash_uploader import upstash_video_uploader

        main_ev = upstash_video_uploader(
            key="upstash_main_uploader",
            label="Upload corrupted or damaged video (MP4 / MOV)",
            route_url=f"{cfg.upstash.upload_endpoint}?route=main",
            job_id=ws.job_id,
            category="main",
            max_bytes=cfg.upstash.max_upload_bytes,
        )
        if isinstance(main_ev, dict) and main_ev.get("event") == "done":
            obj_key = str(main_ev.get("object_key") or "")
            verified = upstash_svc.registry.get(obj_key)
            if verified is not None:
                st.session_state["upstash_main"] = vars(verified)
            elif obj_key.startswith("incoming/"):
                st.session_state["upstash_main"] = main_ev

        ref_ev = upstash_video_uploader(
            key="upstash_ref_uploader",
            label="Healthy reference video (optional)",
            route_url=f"{cfg.upstash.upload_endpoint}?route=reference",
            job_id=ws.job_id,
            category="reference",
            max_bytes=cfg.upstash.max_reference_upload_bytes,
        )
        if isinstance(ref_ev, dict) and ref_ev.get("event") == "done":
            ref_key = str(ref_ev.get("object_key") or "")
            verified_ref = upstash_svc.registry.get(ref_key)
            if verified_ref is not None:
                st.session_state["upstash_ref"] = vars(verified_ref)
            elif ref_key.startswith("reference/"):
                st.session_state["upstash_ref"] = ref_ev

        has_primary = bool(st.session_state.get("upstash_main") or st.session_state.get("input_path"))
    else:
        broken_file = st.file_uploader(
            "Upload corrupted or damaged video",
            type=["mp4", "mov"],
            help="Supported formats: MP4 and MOV.",
        )
        ref_file = st.file_uploader(
            "Healthy reference video (optional)",
            type=["mp4", "mov"],
            help=(
                "Some damaged recordings need a healthy recording from the same camera. "
                "Ideally, it should have the same resolution, frame rate, video codec and audio settings."
            ),
        )
        has_primary = broken_file is not None

    col_analyze, col_clear = st.columns([3, 1])
    analyze_clicked = col_analyze.button(
        "Analyze Video",
        type="primary",
        disabled=(not has_primary),
        use_container_width=True,
    )
    clear_clicked = col_clear.button(
        "Clear Session",
        use_container_width=True,
    )

    if clear_clicked:
        ws_root = st.session_state.get("workspace_root")
        _reset_session(Path(ws_root) if ws_root else None, upstash_svc)
        st.rerun()

    if analyze_clicked and has_primary:
        try:
            if use_upstash:
                main_meta = st.session_state.get("upstash_main")
                if main_meta:
                    input_path, ref_path = _retrieve_upstash_to_workspace(
                        cfg, ws, upstash_svc, main_meta, st.session_state.get("upstash_ref")
                    )
                else:
                    input_path = Path(st.session_state["input_path"])
                    ref_p_str = st.session_state.get("ref_path")
                    ref_path = Path(ref_p_str) if ref_p_str else None
            else:
                input_path, ref_path = _stage_local_uploads(cfg, ws, broken_file, ref_file)
        except (ValueError, UpstashStorageError) as exc:
            st.error(str(exc))
            return

        with st.status("Inspecting video file...", expanded=True) as status:
            st.write("Running FFprobe media inspection and FootageFix diagnostics...")
            diag = run_diagnosis(
                input_path=input_path,
                engine=engine,
                ffprobe_bin=cfg.ffprobe_bin,
                max_upload_bytes=cfg.max_processing_bytes,
                has_reference=(ref_path is not None),
                log_path=ws.logs_dir / "diagnose.log",
                timeout_seconds=cfg.diagnose_timeout_seconds,
            )
            st.session_state["diagnosis"] = diag
            st.session_state.pop("final_report", None)
            st.session_state.pop("output_path", None)
            status.update(label="Diagnosis complete", state="complete", expanded=False)

    diag: DiagnosisSummary | None = st.session_state.get("diagnosis")
    if diag is not None:
        _render_diagnosis(diag)

        if diag.state == RecoveryState.REPAIRABLE:
            if st.button("Attempt Video Recovery", type="primary", use_container_width=True):
                ws_root_str = st.session_state.get("workspace_root")
                input_path_str = st.session_state.get("input_path")
                input_name = st.session_state.get("input_name", "video.mp4")
                ref_path_str = st.session_state.get("ref_path")

                if not ws_root_str or not input_path_str or not Path(input_path_str).is_file():
                    st.error("Your uploaded file is no longer available in this session. Please upload it again.")
                    return

                ws = JobWorkspace.create(cfg.temp_root, job_id=st.session_state.get("job_id"))
                input_path = Path(input_path_str)
                ref_path = Path(ref_path_str) if ref_path_str and Path(ref_path_str).is_file() else None
                repaired_name = build_repaired_filename(input_name, out_ext=".mp4")
                out_path = (ws.output_dir / repaired_name).resolve()

                sem = _get_job_semaphore(cfg.max_concurrent_jobs)
                acquired = sem.acquire(blocking=False)
                if not acquired:
                    st.warning("The server is currently busy with another repair job. Please try again in a moment.")
                    return

                try:
                    ws.acquire_lock()
                    with st.status("Recovering video...", expanded=True) as status:
                        st.write("Stage 1/2: Running FootageFix repair engine...")
                        repair_res = engine.repair(
                            RepairRequest(
                                input_path=input_path,
                                output_path=out_path,
                                reference_path=ref_path,
                                full_decode=True,
                            ),
                            log_path=ws.logs_dir / "repair.log",
                            timeout_seconds=cfg.repair_timeout_seconds,
                        )
                        st.write("Stage 2/2: Validating recovered output with FFprobe and FFmpeg decode check...")
                        validation = validate_recovered_output(
                            workspace=ws,
                            output_path=repair_res.output_path,
                            repair_result=repair_res,
                            original_media=diag.media_info,
                            ffprobe_bin=cfg.ffprobe_bin,
                            ffmpeg_bin=cfg.ffmpeg_bin,
                            decode_timeout_seconds=cfg.decode_timeout_seconds,
                        )
                        report = build_final_report(
                            original_filename=input_name,
                            repaired_filename=repaired_name,
                            original_size_bytes=diag.file_size_bytes,
                            original_media=diag.media_info,
                            repair_result=repair_res,
                            validation=validation,
                        )
                        st.session_state["final_report"] = report
                        st.session_state["output_path"] = str(out_path) if validation.output_exists else None
                        status.update(label="Recovery finished", state="complete", expanded=False)
                finally:
                    ws.release_lock()
                    sem.release()

    final_report: FinalRecoveryReport | None = st.session_state.get("final_report")
    if final_report is not None:
        out_p_str = st.session_state.get("output_path")
        _render_report(final_report, Path(out_p_str) if out_p_str else None)


if __name__ == "__main__":
    main()
