"""
Stage 10: Packaging Stage.
Assembles the final output artifacts:
- Edited video MP4
- Rendered vertical Shorts
- SEO Metadata JSON
- Edit Decision Report
Uploads the ZIP bundle and individual files to Google Drive, generating streamable preview & download URLs.
"""

import os
import json
import zipfile
import logging
from typing import Dict, Any, List
from pipeline.drive import upload_file

logger = logging.getLogger(__name__)

def run_packaging(
    project_id: str,
    edited_video_path: str,
    shorts_list: List[Dict[str, Any]],
    metadata: Dict[str, Any],
    edit_decisions: List[Dict[str, Any]],
    workspace_dir: str,
    drive_service: Any = None,
    config: Any = None,
    db: Any = None,
    *args,
    **kwargs
) -> Dict[str, Any]:
    """Creates final package ZIP and uploads assets to Google Drive."""
    logger.info(f"[{project_id}] Running Stage 10: Packaging & Google Drive Upload...")

    zip_filename = f"package_{project_id}.zip"
    zip_path = os.path.join(workspace_dir, zip_filename)

    metadata_path = os.path.join(workspace_dir, "metadata.json")
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    report_path = os.path.join(workspace_dir, "edit_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(edit_decisions, f, indent=2)

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
        if os.path.exists(edited_video_path):
            zipf.write(edited_video_path, arcname=os.path.basename(edited_video_path))
        zipf.write(metadata_path, arcname="metadata.json")
        zipf.write(report_path, arcname="edit_report.json")

        for short in shorts_list:
            sp = short.get("file_path")
            if sp and os.path.exists(sp):
                zipf.write(sp, arcname=f"shorts/{os.path.basename(sp)}")

    logger.info(f"ZIP package created: {zip_path} ({os.path.getsize(zip_path)} bytes)")

    output_folder_id = "root"
    if config:
        if hasattr(config, "get"):
            # Check nested drive_folders first
            drive_folders = config.get("drive_folders", {})
            if isinstance(drive_folders, dict) and "output" in drive_folders:
                output_folder_id = drive_folders["output"]
            else:
                output_folder_id = config.get("drive_output_folder") or config.get("drive_output_folder_id", "root")
        else:
            output_folder_id = getattr(config, "drive_output_folder", None) or getattr(config, "drive_output_folder_id", "root")



    zip_file_id = ""
    video_file_id = ""

    if drive_service:
        try:
            zip_file_id = upload_file(drive_service, zip_path, zip_filename, output_folder_id)
            if os.path.exists(edited_video_path):
                video_file_id = upload_file(
                    drive_service,
                    edited_video_path,
                    f"edited_video_{project_id}.mp4",
                    output_folder_id
                )
        except Exception as e:
            logger.warning(f"Drive upload failed in packaging: {e}")

    zip_download_url = f"https://drive.google.com/uc?id={zip_file_id}&export=download" if zip_file_id else "#"
    preview_url = f"https://drive.google.com/file/d/{video_file_id}/preview" if video_file_id else zip_download_url

    logger.info(f"✅ Packaging upload complete. Drive ZIP ID: {zip_file_id}")
    return {
        "zip_file_id": zip_file_id,
        "video_file_id": video_file_id,
        "zip_drive_url": zip_download_url,
        "preview_drive_url": preview_url,
        "package_size_bytes": os.path.getsize(zip_path) if os.path.exists(zip_path) else 0
    }
