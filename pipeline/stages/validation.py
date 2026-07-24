import os
import cv2
import logging
from typing import Dict, Any, List
from pipeline.models import Project
from pipeline.drive import get_free_space, download_file
from pipeline.firestore_client import update_progress
from pipeline.utils.retry import ResourceError, StageFailed

logger = logging.getLogger("ai_editor")

def validation(project: Project, config: Any, drive_service: Any, db: Any) -> Dict[str, Any]:
    """
    Validates input video files, checks Drive storage capacity,
    downloads videos locally, and verifies their integrity.
    """
    update_progress(db, project.id, 'validation', 0.0, "Starting project validation...")
    
    if not project.video_drive_paths:
        raise StageFailed("Validation failed: video_drive_paths is empty.")
    
    # 1. Check Google Drive free space
    free_gb = get_free_space(drive_service)
    margin_gb = getattr(config, 'storage_safety_margin_gb', 2.0)
    if free_gb < margin_gb:
        raise ResourceError(f"Drive storage is full or below safety margin. Free space: {free_gb:.2f} GB (Margin: {margin_gb} GB)")
    
    local_input_dir = f"/tmp/ai_editor/{project.id}/input"
    os.makedirs(local_input_dir, exist_ok=True)
    
    local_paths = []
    video_details = []
    total_duration = 0.0
    
    # 2. Process and download each video file
    for i, file_id in enumerate(project.video_drive_paths):
        update_progress(db, project.id, 'validation', 10.0 + (i / len(project.video_drive_paths)) * 70.0, f"Downloading video {i+1} of {len(project.video_drive_paths)}...")
        
        # Get file metadata
        try:
            meta = drive_service.files().get(fileId=file_id, fields="name,size,mimeType").execute()
            name = meta.get('name', f"video_{i}.mp4")
            size_bytes = int(meta.get('size', 0))
        except Exception as e:
            raise StageFailed(f"Could not retrieve metadata for Drive file ID {file_id}: {e}")
            
        local_path = os.path.join(local_input_dir, f"{file_id}_{name}")
        
        # Download file
        try:
            download_file(drive_service, file_id, local_path)
        except Exception as e:
            raise StageFailed(f"Download failed for file ID {file_id}: {e}")
            
        # 3. Verify video using OpenCV
        cap = cv2.VideoCapture(local_path)
        if not cap.isOpened():
            raise StageFailed(f"File {name} is not a valid video file or is corrupted.")
            
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
        width = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
        height = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
        duration = frame_count / fps if fps > 0 else 0.0
        cap.release()
        
        total_duration += duration
        local_paths.append(local_path)
        video_details.append({
            'file_id': file_id,
            'name': name,
            'size_bytes': size_bytes,
            'local_path': local_path,
            'duration_seconds': duration,
            'width': width,
            'height': height,
            'fps': fps
        })
        logger.info(f"Downloaded and validated {name} ({duration:.2f}s, {width}x{height} @ {fps}fps)")
        
    # Update project total duration in Firestore
    db.collection('projects').document(project.id).update({
        'total_duration_seconds': total_duration
    })
    
    output = {
        'project_id': project.id,
        'video_details': video_details,
        'total_duration': total_duration,
        'local_paths': local_paths
    }
    
    update_progress(db, project.id, 'validation', 100.0, "Validation complete.")
    return output
