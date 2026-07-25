import os
import cv2
import logging
from typing import Dict, Any, List
from pipeline.models import Project
from pipeline.drive import get_free_space, download_file, file_exists, list_folder
from pipeline.firestore_client import update_progress
from pipeline.utils.retry import ResourceError, StageFailed

logger = logging.getLogger("ai_editor")

# Supported input video extensions
SUPPORTED_VIDEO_EXTENSIONS = {'.mp4', '.mkv', '.mov', '.avi', '.webm', '.m4v', '.flv', '.ts'}

def _find_video_file_id(drive_service, project_data: dict) -> str:
    """
    Finds the Google Drive file ID for the project's input video.
    Checks: project_data['video_file_id'], project_data['input_file_id'],
    or searches the configured input folder.
    """
    # Try direct file ID fields first
    for field in ('video_file_id', 'input_file_id', 'raw_file_id', 'file_id'):
        fid = project_data.get(field)
        if fid:
            return fid
    
    # Try searching by filename in the input folder
    input_folder_id = project_data.get('drive_input_folder_id') or project_data.get('input_folder_id')
    if input_folder_id:
        files = list_folder(drive_service, input_folder_id)
        for f in files:
            ext = os.path.splitext(f['name'])[1].lower()
            if ext in SUPPORTED_VIDEO_EXTENSIONS:
                logger.info(f"Found video in input folder: {f['name']} (ID: {f['id']})")
                return f['id']

    return None


def validation(
    project_or_id: Any,
    project_data: Any = None,
    config: Any = None,
    drive_service: Any = None,
    db: Any = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Stage 1: Validates the project, downloads the raw input video from Google Drive,
    and verifies storage capacity before processing begins.
    """
    project_id = project_or_id.id if hasattr(project_or_id, "id") else str(project_or_id)
    
    if db and hasattr(db, 'collection'):
        update_progress(db, project_id, 'validation', 0.0, "Starting project validation...")
    
    local_input_dir = f"/tmp/ai_editor/{project_id}/input"
    os.makedirs(local_input_dir, exist_ok=True)

    # ── 1. Storage Check ─────────────────────────────────────────────────────
    if drive_service and hasattr(drive_service, 'files'):
        try:
            free_gb = get_free_space(drive_service)
            # With 15GB Drive + ~6GB LLM model + 1.5GB input video, warn below 4GB
            margin_gb = getattr(config, 'storage_safety_margin_gb', 3.5)
            logger.info(f"Drive free space: {free_gb:.2f} GB (margin: {margin_gb} GB)")
            if free_gb < margin_gb:
                raise ResourceError(
                    f"Drive storage critically low: {free_gb:.2f} GB free "
                    f"(minimum required: {margin_gb} GB). "
                    f"Please free up space — LLM model cache + input video + output requires ~8 GB."
                )
        except ResourceError:
            raise
        except Exception as e:
            logger.warning(f"Storage check skipped: {e}")

    # ── 2. Video Download from Drive ─────────────────────────────────────────
    video_file_id = None
    video_filename = "input_video.mp4"
    local_video_path = os.path.join(local_input_dir, video_filename)

    pdata = project_data if isinstance(project_data, dict) else {}

    if drive_service and hasattr(drive_service, 'files') and pdata:
        video_file_id = _find_video_file_id(drive_service, pdata)
        
        if video_file_id:
            # Get the original filename from Drive
            try:
                meta = drive_service.files().get(fileId=video_file_id, fields="name,size").execute()
                orig_name = meta.get('name', 'input_video.mp4')
                ext = os.path.splitext(orig_name)[1].lower()
                if ext in SUPPORTED_VIDEO_EXTENSIONS:
                    video_filename = orig_name
                else:
                    video_filename = f"input_video{ext or '.mp4'}"
                local_video_path = os.path.join(local_input_dir, video_filename)
                
                size_bytes = int(meta.get('size', 0))
                size_gb = size_bytes / (1024 ** 3)
                logger.info(f"Input video: '{orig_name}' ({size_gb:.2f} GB)")
            except Exception as e:
                logger.warning(f"Could not read video metadata: {e}")

            if not os.path.exists(local_video_path):
                logger.info(f"Downloading input video from Drive (ID: {video_file_id})...")
                if db and hasattr(db, 'collection'):
                    update_progress(db, project_id, 'validation', 30.0, "Downloading input video from Drive...")
                download_file(drive_service, video_file_id, local_video_path)
                logger.info(f"Download complete: {local_video_path}")
            else:
                logger.info(f"Input video already cached locally: {local_video_path}")
        else:
            logger.warning(
                f"No Drive video file ID found for project {project_id}. "
                f"Project data keys: {list(pdata.keys())}. "
                f"Proceeding with virtual profile — stages will use fallback analysis."
            )
    else:
        logger.warning("Drive service not available — skipping video download.")

    # ── 3. Basic Integrity Check ─────────────────────────────────────────────
    duration_seconds = 0.0
    if os.path.exists(local_video_path):
        try:
            cap = cv2.VideoCapture(local_video_path)
            fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            duration_seconds = total_frames / fps
            cap.release()
            logger.info(f"Video integrity OK: {duration_seconds:.1f}s duration at {fps:.1f} FPS")
        except Exception as e:
            logger.warning(f"Video integrity check failed: {e}")

    output = {
        'project_id': project_id,
        'video_file_id': video_file_id,
        'video_filename': video_filename,
        'local_video_path': local_video_path,
        'duration_seconds': round(duration_seconds, 2),
        'video_accessible': os.path.exists(local_video_path),
        'video_details': [{
            'file_id': video_file_id or 'unknown',
            'name': video_filename,
            'local_path': local_video_path,
            'duration_seconds': round(duration_seconds, 2)
        }],
        'local_paths': [local_video_path],
    }

    if db and hasattr(db, 'collection'):
        update_progress(db, project_id, 'validation', 100.0, "Validation complete.")
    return output


# Alias for V2 orchestrator signature
run_validation = validation
