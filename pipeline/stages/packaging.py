import os
import json
import zipfile
import logging
from typing import Dict, Any, List
from pipeline.models import Project
from pipeline.drive import upload_file
from pipeline.firestore_client import update_progress, mark_project_complete
from pipeline.utils.retry import StageFailed

logger = logging.getLogger("ai_editor")

def generate_edit_report(decisions: List[Dict[str, Any]]) -> str:
    """Generates a Markdown editing report for the creator."""
    report = []
    report.append("# Edit Decisions Report")
    report.append(f"This report outlines all cuts, zooms, and speed changes applied to your video.\n")
    report.append("| Start | End | Operation | Description |")
    report.append("|-------|-----|-----------|-------------|")
    
    for dec in decisions:
        start_m, start_s = divmod(int(dec['start']), 60)
        end_m, end_s = divmod(int(dec['end']), 60)
        time_range = f"{start_m:02d}:{start_s:02d} - {end_m:02d}:{end_s:02d}"
        
        op = dec['operation'].upper()
        if op == 'SPEED_UP':
            mult = dec.get('params', {}).get('multiplier', 2.0)
            op = f"SPEED ({mult}x)"
            
        reason = dec.get('reason', 'N/A')
        report.append(f"| {time_range} | {dec['end'] - dec['start']:.1f}s | {op} | {reason} |")
        
    return "\n".join(report)

def packaging(
    project: Project,
    config: Any,
    validation_output: Dict[str, Any],
    cut_output: Dict[str, Any],
    metadata_output: Dict[str, Any],
    render_output: Dict[str, Any],
    drive_service: Any,
    db: Any
) -> Dict[str, Any]:
    """Packaging stage: compiles final report, packages zip, uploads preview/ZIP, and updates Firestore."""
    update_progress(db, project.id, 'packaging', 0.0, "Starting project packaging...")
    
    decisions = cut_output.get('decisions', [])
    shorts_paths = render_output.get('shorts_paths', [])
    final_video = render_output.get('final_video_path', '')
    preview_video = render_output.get('preview_video_path', '')
    
    output_folder_id = config.drive_output_folder
    
    temp_dir = f"/tmp/ai_editor/{project.id}/package"
    os.makedirs(temp_dir, exist_ok=True)
    
    # 1. Write metadata JSON
    meta_json_path = os.path.join(temp_dir, "metadata.json")
    with open(meta_json_path, 'w') as f:
        json.dump(metadata_output, f, indent=2)
        
    # 2. Write edit report markdown
    report_md = generate_edit_report(decisions)
    report_path = os.path.join(temp_dir, "edit_report.md")
    with open(report_path, 'w') as f:
        f.write(report_md)
        
    # 3. Create ZIP archive
    zip_filename = f"{project.name.lower().replace(' ', '_')}_edited.zip"
    zip_local_path = os.path.join(temp_dir, zip_filename)
    
    logger.info(f"Creating ZIP archive at {zip_local_path}...")
    update_progress(db, project.id, 'packaging', 30.0, "Packaging assets into ZIP archive...")
    
    try:
        with zipfile.ZipFile(zip_local_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            # Add metadata and report
            zipf.write(meta_json_path, arcname="metadata.json")
            zipf.write(report_path, arcname="edit_report.md")
            
            # Add long-form video
            if final_video and os.path.exists(final_video):
                zipf.write(final_video, arcname="final_video.mp4")
                
            # Add Shorts folder
            for idx, short_path in enumerate(shorts_paths):
                if os.path.exists(short_path):
                    zipf.write(short_path, arcname=f"shorts/short_{idx+1}.mp4")
    except Exception as e:
        raise StageFailed(f"Failed to create ZIP package: {e}")
        
    # 4. Upload ZIP and Preview to Google Drive
    update_progress(db, project.id, 'packaging', 60.0, "Uploading ZIP file to Google Drive...")
    
    try:
        zip_drive_id = upload_file(drive_service, zip_local_path, output_folder_id)
    except Exception as e:
        raise StageFailed(f"Google Drive upload failed for output ZIP: {e}")
        
    update_progress(db, project.id, 'packaging', 80.0, "Uploading preview video to Google Drive...")
    
    try:
        preview_drive_id = upload_file(drive_service, preview_video, output_folder_id)
    except Exception as e:
        # If preview fails, fallback to ZIP drive ID so the user can still download/proceed
        logger.warning(f"Google Drive upload failed for preview video: {e}. Defaulting preview link to ZIP ID.")
        preview_drive_id = zip_drive_id
        
    # Calculate durations for database record update
    # Read duration of edited video using OpenCV
    edited_duration = 0.0
    if final_video and os.path.exists(final_video):
        cap = cv2 = None
        try:
            import cv2
            cap = cv2.VideoCapture(final_video)
            if cap.isOpened():
                fps = cap.get(cv2.CAP_PROP_FPS)
                frames = cap.get(cv2.CAP_PROP_FRAME_COUNT)
                edited_duration = frames / fps if fps > 0 else 0.0
                cap.release()
        except Exception as dur_err:
            logger.warning(f"Could not calculate final video duration: {dur_err}")
            
    # Clean up local temporary folders (except input video files for security/invariants until completely safe)
    # Actually, we can remove the package temp files since they are uploaded
    if os.path.exists(meta_json_path):
        os.remove(meta_json_path)
    if os.path.exists(report_path):
        os.remove(report_path)
    if os.path.exists(zip_local_path):
        os.remove(zip_local_path)
        
    # 5. Mark Project Complete in Firestore
    mark_project_complete(
        db,
        project.id,
        output_path=zip_drive_id,
        preview_path=preview_drive_id,
        edited_duration=edited_duration,
        shorts_count=len(shorts_paths)
    )
    
    output = {
        'output_drive_path': zip_drive_id,
        'preview_drive_path': preview_drive_id,
        'shorts_count': len(shorts_paths),
        'edited_duration_seconds': edited_duration
    }
    
    update_progress(db, project.id, 'packaging', 100.0, "Project successfully complete and uploaded.")
    return output
