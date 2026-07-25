"""
Pipeline Orchestrator for AI Editor V2.
Orchestrates the multimodal video editing workflow:
Validation -> Video Analysis -> Audio Analysis -> Transcription -> Multimodal AI Reasoning -> Cut & Zoom Planning -> Rendering -> Shorts Intelligence -> Metadata Generation -> Packaging & Email.
Saves stage checkpoints to Drive & Firestore and ensures strict failure reporting.
"""

import os
import time
import logging
from typing import Dict, Any, Optional

from pipeline.drive import download_file, upload_file
from pipeline.firestore_client import update_project_status
from pipeline.email_sender import send_email
from pipeline.utils.checkpoint_manager import save_checkpoint, load_checkpoint, determine_resume_stage

# Pipeline Stages
from pipeline.stages.validation import run_validation
from pipeline.stages.video_analysis import run_video_analysis
from pipeline.stages.audio_analysis import run_audio_analysis
from pipeline.stages.transcription import run_transcription
from pipeline.stages.ai_reasoning import run_multimodal_ai_reasoning
from pipeline.stages.cut_planning import run_cut_planning
from pipeline.stages.zoom_planning import run_zoom_planning
from pipeline.stages.rendering import run_rendering
from pipeline.stages.shorts_detection import run_shorts_detection
from pipeline.stages.metadata_generation import run_metadata_generation
from pipeline.stages.packaging import run_packaging

logger = logging.getLogger(__name__)

STAGES_ORDER = [
    "validation",
    "video_analysis",
    "audio_analysis",
    "transcription",
    "ai_reasoning",
    "cut_planning",
    "zoom_planning",
    "rendering",
    "shorts_detection",
    "metadata_generation",
    "packaging",
]


def _load_or_rerun_stage(drive_service: Any, project_id: str, stage: str, config: Any, rerun_fn) -> Dict[str, Any]:
    """Loads checkpoint from Drive. If missing or returns None, re-runs the stage instead of crashing."""
    data = load_checkpoint(drive_service, project_id, stage, config)
    if data is None:
        logger.warning(f"Checkpoint for stage '{stage}' is missing or invalid — re-running stage.")
        data = rerun_fn()
    return data or {}


def _should_run_stage(stage_name: str, resume_stage: str) -> bool:
    """Returns True if the given stage should execute based on resume_stage ordering."""
    if resume_stage == stage_name:
        return True
    try:
        current_idx = STAGES_ORDER.index(stage_name)
        resume_idx = STAGES_ORDER.index(resume_stage)
        return current_idx >= resume_idx
    except ValueError:
        return True


def run_pipeline(project_id: str, config: Any, drive_service: Any, db: Any) -> bool:
    """Executes the full V2 Multimodal AI Editing Pipeline for a given project."""
    logger.info(f"=== Starting AI Editor V2 Pipeline for Project [{project_id}] ===")

    workspace_dir = f"/tmp/ai_editor_{project_id}"
    os.makedirs(workspace_dir, exist_ok=True)

    try:
        # Get project document from Firestore
        proj_ref = db.collection("projects").document(project_id)
        proj_doc = proj_ref.get()
        if not proj_doc.exists:
            raise ValueError(f"Project [{project_id}] does not exist in Firestore.")

        project_data = proj_doc.to_dict()
        update_project_status(db, project_id, "processing", progress=0.05, current_stage="validation")

        # Load style profile
        style_profile_ref = db.collection("style_profile").document("current").get()
        style_profile = style_profile_ref.to_dict() if style_profile_ref.exists else {}

        resume_stage = determine_resume_stage(db, project_id)
        logger.info(f"Resume stage determined: {resume_stage}")

        state: Dict[str, Any] = {}

        # ── Stage 1: Validation ──────────────────────────────────────────────
        if _should_run_stage("validation", resume_stage):
            update_project_status(db, project_id, "processing", progress=0.10, current_stage="validation")
            state["validation"] = run_validation(project_id, project_data, config, drive_service, db)
            save_checkpoint(db, drive_service, project_id, "validation", state["validation"], config)
        else:
            state["validation"] = _load_or_rerun_stage(
                drive_service, project_id, "validation", config,
                lambda: run_validation(project_id, project_data, config, drive_service, db)
            )

        video_path = (state["validation"] or {}).get("local_video_path")

        # ── Stage 2: Video Analysis ──────────────────────────────────────────
        if _should_run_stage("video_analysis", resume_stage):
            update_project_status(db, project_id, "processing", progress=0.20, current_stage="video_analysis")
            state["video_analysis"] = run_video_analysis(project_id, video_path, config, db)
            save_checkpoint(db, drive_service, project_id, "video_analysis", state["video_analysis"], config)
        else:
            state["video_analysis"] = _load_or_rerun_stage(
                drive_service, project_id, "video_analysis", config,
                lambda: run_video_analysis(project_id, video_path, config, db)
            )

        # ── Stage 3: Audio Analysis ──────────────────────────────────────────
        if _should_run_stage("audio_analysis", resume_stage):
            update_project_status(db, project_id, "processing", progress=0.30, current_stage="audio_analysis")
            state["audio_analysis"] = run_audio_analysis(project_id, video_path, config, db)
            save_checkpoint(db, drive_service, project_id, "audio_analysis", state["audio_analysis"], config)
        else:
            state["audio_analysis"] = _load_or_rerun_stage(
                drive_service, project_id, "audio_analysis", config,
                lambda: run_audio_analysis(project_id, video_path, config, db)
            )

        # ── Stage 4: Transcription ───────────────────────────────────────────
        if _should_run_stage("transcription", resume_stage):
            update_project_status(db, project_id, "processing", progress=0.40, current_stage="transcription")
            state["transcription"] = run_transcription(project_id, video_path, config, db)
            save_checkpoint(db, drive_service, project_id, "transcription", state["transcription"], config)
        else:
            state["transcription"] = _load_or_rerun_stage(
                drive_service, project_id, "transcription", config,
                lambda: run_transcription(project_id, video_path, config, db)
            )

        transcript_data = (state["transcription"] or {}).get("segments", [])

        # ── Stage 5: Multimodal AI Reasoning ────────────────────────────────
        if _should_run_stage("ai_reasoning", resume_stage):
            update_project_status(db, project_id, "processing", progress=0.50, current_stage="ai_reasoning")
            state["ai_reasoning"] = run_multimodal_ai_reasoning(
                project_id, transcript_data,
                state["video_analysis"], state["audio_analysis"],
                style_profile, db, config
            )
            save_checkpoint(db, drive_service, project_id, "ai_reasoning", state["ai_reasoning"], config)
        else:
            state["ai_reasoning"] = _load_or_rerun_stage(
                drive_service, project_id, "ai_reasoning", config,
                lambda: run_multimodal_ai_reasoning(
                    project_id, transcript_data,
                    state["video_analysis"], state["audio_analysis"],
                    style_profile, db, config
                )
            )

        edit_decisions = (state["ai_reasoning"] or {}).get("edit_decisions", [])

        # ── Stage 6: Cut Planning ────────────────────────────────────────────
        if _should_run_stage("cut_planning", resume_stage):
            update_project_status(db, project_id, "processing", progress=0.60, current_stage="cut_planning")
            state["cut_planning"] = run_cut_planning(project_id, edit_decisions, style_profile, config, db)
            save_checkpoint(db, drive_service, project_id, "cut_planning", state["cut_planning"], config)
        else:
            state["cut_planning"] = _load_or_rerun_stage(
                drive_service, project_id, "cut_planning", config,
                lambda: run_cut_planning(project_id, edit_decisions, style_profile, config, db)
            )

        # ── Stage 6b: Zoom Planning ──────────────────────────────────────────
        if _should_run_stage("zoom_planning", resume_stage):
            update_project_status(db, project_id, "processing", progress=0.65, current_stage="zoom_planning")
            state["zoom_planning"] = run_zoom_planning(
                project_id, state["cut_planning"], transcript_data, config, db
            )
            save_checkpoint(db, drive_service, project_id, "zoom_planning", state["zoom_planning"], config)
        else:
            state["zoom_planning"] = _load_or_rerun_stage(
                drive_service, project_id, "zoom_planning", config,
                lambda: run_zoom_planning(project_id, state["cut_planning"], transcript_data, config, db)
            )

        # ── Stage 7: Rendering ───────────────────────────────────────────────
        rendered_output_path = os.path.join(workspace_dir, f"edited_{project_id}.mp4")
        if _should_run_stage("rendering", resume_stage):
            update_project_status(db, project_id, "processing", progress=0.75, current_stage="rendering")
            state["rendering"] = run_rendering(
                project_id, video_path, state["zoom_planning"], rendered_output_path, config, db
            )
            save_checkpoint(db, drive_service, project_id, "rendering", state["rendering"], config)
        else:
            state["rendering"] = _load_or_rerun_stage(
                drive_service, project_id, "rendering", config,
                lambda: run_rendering(
                    project_id, video_path, state["zoom_planning"], rendered_output_path, config, db
                )
            )

        # ── Stage 8: Shorts Detection ────────────────────────────────────────
        shorts_dir = os.path.join(workspace_dir, "shorts")
        if _should_run_stage("shorts_detection", resume_stage):
            update_project_status(db, project_id, "processing", progress=0.85, current_stage="shorts_detection")
            state["shorts_detection"] = run_shorts_detection(
                project_id, video_path, transcript_data, shorts_dir, config, db
            )
            save_checkpoint(db, drive_service, project_id, "shorts_detection", state["shorts_detection"], config)
        else:
            state["shorts_detection"] = _load_or_rerun_stage(
                drive_service, project_id, "shorts_detection", config,
                lambda: run_shorts_detection(project_id, video_path, transcript_data, shorts_dir, config, db)
            )

        # ── Stage 9: Metadata Generation ────────────────────────────────────
        if _should_run_stage("metadata_generation", resume_stage):
            update_project_status(db, project_id, "processing", progress=0.90, current_stage="metadata_generation")
            state["metadata_generation"] = run_metadata_generation(project_id, transcript_data, config, db)
            save_checkpoint(db, drive_service, project_id, "metadata_generation", state["metadata_generation"], config)
        else:
            state["metadata_generation"] = _load_or_rerun_stage(
                drive_service, project_id, "metadata_generation", config,
                lambda: run_metadata_generation(project_id, transcript_data, config, db)
            )

        # ── Stage 10: Packaging & Upload ─────────────────────────────────────
        if _should_run_stage("packaging", resume_stage):
            update_project_status(db, project_id, "processing", progress=0.95, current_stage="packaging")
            state["packaging"] = run_packaging(
                project_id,
                rendered_output_path,
                (state["shorts_detection"] or {}).get("shorts", []),
                state["metadata_generation"] or {},
                (state["ai_reasoning"] or {}).get("edit_decisions", []),
                workspace_dir,
                drive_service,
                config,
                db
            )
            save_checkpoint(db, drive_service, project_id, "packaging", state["packaging"], config)
        else:
            state["packaging"] = _load_or_rerun_stage(
                drive_service, project_id, "packaging", config,
                lambda: run_packaging(
                    project_id,
                    rendered_output_path,
                    (state["shorts_detection"] or {}).get("shorts", []),
                    state["metadata_generation"] or {},
                    (state["ai_reasoning"] or {}).get("edit_decisions", []),
                    workspace_dir,
                    drive_service,
                    config,
                    db
                )
            )

        # ── Final: Firestore completion update ───────────────────────────────
        packaging_out = state["packaging"] or {}
        zip_drive_url      = packaging_out.get("zip_drive_url") or packaging_out.get("drive_url", "")
        preview_drive_url  = packaging_out.get("preview_drive_url", "")
        metadata_drive_url = packaging_out.get("metadata_drive_url", "")
        shorts_uploaded    = packaging_out.get("shorts_uploaded", 0)

        ai_reasoning_out = state["ai_reasoning"] or {}

        proj_ref.update({
            "status": "completed",
            "progress": 1.0,
            "current_stage": "completed",
            "status_message": "Pipeline processing completed successfully.",
            "output": {
                "edited_video_url":    preview_drive_url or zip_drive_url,
                "output_zip_url":      zip_drive_url,
                "metadata_url":        metadata_drive_url,
                "shorts":              (state["shorts_detection"] or {}).get("shorts", []),
                "shorts_uploaded":     shorts_uploaded,
                "metadata":            state["metadata_generation"] or {},
                "trigger_count":       ai_reasoning_out.get("trigger_count", 0),
                "trigger_log":         ai_reasoning_out.get("trigger_log", []),
                "sample_decisions":    ai_reasoning_out.get("edit_decisions", [])[:5]
            },
            "updated_at": getattr(db, "SERVER_TIMESTAMP", None)
        })

        send_email(
            to=getattr(config, "gmail_recipient", "creator@example.com"),
            subject=f"[AI Editor V2] Project Completed: {project_data.get('name')}",
            body_text=(
                f"Your AI video edit for '{project_data.get('name')}' is ready!\n\n"
                f"Download Package: {zip_drive_url}\n"
                f"Shorts Generated: {(state['shorts_detection'] or {}).get('shorts_count', 0)}\n\n"
                f"Log into your Web Dashboard to review the edit and rate the output."
            ),
            config=config
        )

        logger.info(f"🎉 Project [{project_id}] processing completed successfully!")
        return True

    except Exception as e:
        logger.error(f"❌ Project [{project_id}] failed during execution: {str(e)}", exc_info=True)

        try:
            proj_ref = db.collection("projects").document(project_id)
            proj_ref.update({
                "status": "failed",
                "status_message": f"Pipeline failure: {str(e)}",
                "updated_at": getattr(db, "SERVER_TIMESTAMP", None)
            })
        except Exception:
            pass

        send_email(
            to=getattr(config, "gmail_recipient", "creator@example.com"),
            subject=f"[AI Editor V2 Alert] Project Processing Failed: {project_id}",
            body_text=(
                f"Project {project_id} failed during pipeline processing.\n\n"
                f"Diagnostic Error: {str(e)}\n\n"
                f"All stage checkpoints have been saved to Google Drive. "
                f"You can resume execution from the last valid checkpoint via your Web Dashboard."
            ),
            config=config
        )
        return False
