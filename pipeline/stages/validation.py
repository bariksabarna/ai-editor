import os
import shutil
import cv2
import logging
from typing import Dict, Any
from pipeline.drive import get_free_space
from pipeline.firestore_client import update_progress
from pipeline.utils.retry import ResourceError, StageFailed

logger = logging.getLogger("ai_editor")

# Fixed input video path on Google Drive (mounted in Colab at /content/drive)
DRIVE_INPUT_VIDEO_PATH = "/content/drive/MyDrive/ai_editor/input/input_video.mp4"

def validation(
    project_or_id: Any,
    project_data: Any = None,
    config: Any = None,
    drive_service: Any = None,
    db: Any = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Stage 1: Validates input, copies the raw screen recording from the fixed
    Google Drive location (MyDrive/ai_editor/input/input_video.mp4) to local
    Colab disk for fast processing by downstream stages.
    """
    project_id = project_or_id.id if hasattr(project_or_id, "id") else str(project_or_id)

    if db and hasattr(db, 'collection'):
        update_progress(db, project_id, 'validation', 0.0, "Starting project validation...")

    local_input_dir = f"/tmp/ai_editor/{project_id}/input"
    os.makedirs(local_input_dir, exist_ok=True)
    local_video_path = os.path.join(local_input_dir, "input_video.mp4")

    # ── 1. Storage Safety Check ───────────────────────────────────────────────
    # 15GB Drive total: ~6.2GB LLM + ~1.5GB input + ~0.5GB output = ~8.2GB used
    # Require at least 3.5GB free before starting
    if drive_service and hasattr(drive_service, 'files'):
        try:
            free_gb = get_free_space(drive_service)
            margin_gb = getattr(config, 'storage_safety_margin_gb', 3.5)
            logger.info(f"Drive free space: {free_gb:.2f} GB (required: >{margin_gb} GB)")
            if free_gb < margin_gb:
                raise ResourceError(
                    f"Drive storage too low: {free_gb:.2f} GB free. "
                    f"Need at least {margin_gb} GB. "
                    f"Delete old output files from MyDrive/ai_editor/output/ to free space."
                )
        except ResourceError:
            raise
        except Exception as e:
            logger.warning(f"Storage check skipped: {e}")

    # ── 2. Copy Video from Fixed Drive Path ───────────────────────────────────
    # The input video is ALWAYS at: MyDrive/ai_editor/input/input_video.mp4
    if os.path.exists(local_video_path):
        logger.info(f"Input video already cached locally at: {local_video_path}")
    elif os.path.exists(DRIVE_INPUT_VIDEO_PATH):
        logger.info(f"Copying input video from Drive: {DRIVE_INPUT_VIDEO_PATH} → {local_video_path}")
        if db and hasattr(db, 'collection'):
            update_progress(db, project_id, 'validation', 30.0, "Copying input video from Drive to Colab disk...")
        shutil.copy2(DRIVE_INPUT_VIDEO_PATH, local_video_path)
        logger.info(f"Copy complete. Local size: {os.path.getsize(local_video_path) / (1024**3):.2f} GB")
    else:
        raise StageFailed(
            f"Input video not found at: {DRIVE_INPUT_VIDEO_PATH}\n"
            f"Please upload your screen recording to Google Drive at:\n"
            f"  MyDrive → ai_editor → input → input_video.mp4\n"
            f"Supported formats: .mp4 (rename your file to input_video.mp4)"
        )

    # ── 3. Integrity Check ────────────────────────────────────────────────────
    duration_seconds = 0.0
    fps = 30.0
    try:
        cap = cv2.VideoCapture(local_video_path)
        if cap.isOpened():
            fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            duration_seconds = total_frames / fps
            cap.release()
            logger.info(f"✅ Video OK: {duration_seconds:.1f}s at {fps:.1f} FPS")
        else:
            raise StageFailed(f"OpenCV could not open video file: {local_video_path}")
    except StageFailed:
        raise
    except Exception as e:
        logger.warning(f"Video integrity check warning: {e}")

    output = {
        'project_id': project_id,
        'local_video_path': local_video_path,
        'drive_source_path': DRIVE_INPUT_VIDEO_PATH,
        'duration_seconds': round(duration_seconds, 2),
        'fps': round(fps, 2),
        'video_accessible': os.path.exists(local_video_path),
        'local_paths': [local_video_path],
    }

    if db and hasattr(db, 'collection'):
        update_progress(db, project_id, 'validation', 100.0, f"Validation complete. Video: {duration_seconds:.1f}s")
    return output


# Alias for V2 orchestrator
run_validation = validation
