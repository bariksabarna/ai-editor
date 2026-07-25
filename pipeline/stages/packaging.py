"""
Stage 10: Packaging Stage.
Assembles the final output artifacts:
- Edited video MP4
- Rendered vertical Shorts (mp4 files)
- SEO Metadata JSON  +  human-readable metadata.md / metadata.txt
- Edit Decision Report

Uploads the ZIP bundle and individual files to Google Drive, generating streamable preview & download URLs.
"""

import os
import json
import zipfile
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List
from pipeline.drive import upload_file

logger = logging.getLogger(__name__)


def _build_metadata_md(metadata: Dict[str, Any], project_id: str) -> str:
    """Renders metadata as a clean Markdown document for copy-paste into YouTube Studio."""
    titles    = metadata.get("titles", [])
    desc      = metadata.get("description", "")
    hashtags  = metadata.get("hashtags", [])
    chapters  = metadata.get("chapters", [])
    shorts_md = metadata.get("shorts_metadata", [])

    lines = [
        f"# YouTube Metadata Package",
        f"",
        f"**Project ID:** `{project_id}`  ",
        f"**Generated:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        f"",
        f"---",
        f"",
        f"## 🎬 Video Titles (pick one)",
        f"",
    ]
    for i, t in enumerate(titles, 1):
        lines.append(f"{i}. {t}")

    lines += [
        f"",
        f"---",
        f"",
        f"## 📝 Description",
        f"",
        desc,
        f"",
        f"---",
        f"",
        f"## #️⃣ Hashtags ({len(hashtags)})",
        f"",
        " ".join(hashtags),
        f"",
        f"---",
        f"",
        f"## 📑 Chapters",
        f"",
    ]
    for ch in chapters:
        lines.append(f"- `{ch.get('timestamp', '')}` — {ch.get('title', '')}")

    if shorts_md:
        lines += [
            f"",
            f"---",
            f"",
            f"## 📱 Shorts Titles & Descriptions",
            f"",
        ]
        for s in shorts_md:
            lines.append(f"### Short #{s.get('id', '?')} — {s.get('title', '')}")
            lines.append(f"")
            lines.append(s.get("description", ""))
            lines.append(f"")

    return "\n".join(lines)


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

    os.makedirs(workspace_dir, exist_ok=True)

    zip_filename = f"package_{project_id}.zip"
    zip_path     = os.path.join(workspace_dir, zip_filename)

    # ── 1. Write Metadata Files ──────────────────────────────────────────────
    metadata_json_path = os.path.join(workspace_dir, "metadata.json")
    with open(metadata_json_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)

    metadata_md_path = os.path.join(workspace_dir, "metadata.md")
    md_content = _build_metadata_md(metadata, project_id)
    with open(metadata_md_path, "w", encoding="utf-8") as f:
        f.write(md_content)

    metadata_txt_path = os.path.join(workspace_dir, "metadata.txt")
    with open(metadata_txt_path, "w", encoding="utf-8") as f:
        # Plain-text version: strip markdown formatting
        f.write(md_content.replace("#", "").replace("---", "-" * 60).replace("**", ""))

    # ── 2. Write Edit Decision Report ────────────────────────────────────────
    report_path = os.path.join(workspace_dir, "edit_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(edit_decisions, f, indent=2, ensure_ascii=False)

    # ── 3. Build ZIP ─────────────────────────────────────────────────────────
    logger.info(f"Building ZIP package: {zip_path}")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
        # Main edited video
        if edited_video_path and os.path.exists(edited_video_path):
            zipf.write(edited_video_path, arcname=os.path.basename(edited_video_path))
            logger.info(f"  + Added edited video: {os.path.basename(edited_video_path)}")
        else:
            logger.warning(f"Edited video not found at '{edited_video_path}' — skipping from ZIP.")

        # Metadata files
        zipf.write(metadata_json_path, arcname="metadata.json")
        zipf.write(metadata_md_path,   arcname="metadata.md")
        zipf.write(metadata_txt_path,  arcname="metadata.txt")
        zipf.write(report_path,        arcname="edit_report.json")

        # Shorts videos
        shorts_added = 0
        for short in shorts_list:
            sp = short.get("file_path")
            if sp and os.path.exists(sp):
                zipf.write(sp, arcname=f"shorts/{os.path.basename(sp)}")
                logger.info(f"  + Added Short: {os.path.basename(sp)}")
                shorts_added += 1
            else:
                logger.warning(f"Short file not found: {sp}")

        logger.info(f"  + Added {shorts_added}/{len(shorts_list)} Shorts to ZIP.")

    zip_size_mb = os.path.getsize(zip_path) / (1024 * 1024)
    logger.info(f"ZIP package created: {zip_path} ({zip_size_mb:.1f} MB)")

    # ── 4. Resolve Output Drive Folder ───────────────────────────────────────
    output_folder_id = "root"
    if config:
        if hasattr(config, "get"):
            drive_folders = config.get("drive_folders", {})
            if isinstance(drive_folders, dict) and "output" in drive_folders:
                output_folder_id = drive_folders["output"]
            else:
                output_folder_id = config.get("drive_output_folder") or config.get("drive_output_folder_id", "root")
        else:
            output_folder_id = getattr(config, "drive_output_folder", None) or getattr(config, "drive_output_folder_id", "root")

    # ── 5. Upload to Google Drive ─────────────────────────────────────────────
    zip_file_id   = ""
    video_file_id = ""
    md_file_id    = ""
    shorts_file_ids = []

    if drive_service:
        # Upload main ZIP
        try:
            zip_file_id = upload_file(drive_service, zip_path, zip_filename, output_folder_id)
            logger.info(f"✅ Uploaded ZIP to Drive: {zip_file_id}")
        except Exception as e:
            logger.warning(f"Drive ZIP upload failed: {e}")

        # Upload edited video separately (for direct preview)
        if edited_video_path and os.path.exists(edited_video_path):
            try:
                video_file_id = upload_file(
                    drive_service,
                    edited_video_path,
                    f"edited_video_{project_id}.mp4",
                    output_folder_id
                )
                logger.info(f"✅ Uploaded edited video to Drive: {video_file_id}")
            except Exception as e:
                logger.warning(f"Drive edited video upload failed: {e}")

        # Upload metadata.md (easy to open & copy from Drive)
        try:
            md_file_id = upload_file(
                drive_service,
                metadata_md_path,
                f"metadata_{project_id}.md",
                output_folder_id
            )
            logger.info(f"✅ Uploaded metadata.md to Drive: {md_file_id}")
        except Exception as e:
            logger.warning(f"Drive metadata.md upload failed: {e}")

        # Upload each Short individually
        for short in shorts_list:
            sp = short.get("file_path")
            if sp and os.path.exists(sp):
                try:
                    short_file_id = upload_file(
                        drive_service,
                        sp,
                        os.path.basename(sp),
                        output_folder_id
                    )
                    shorts_file_ids.append(short_file_id)
                    logger.info(f"✅ Uploaded Short to Drive: {os.path.basename(sp)} → {short_file_id}")
                except Exception as e:
                    logger.warning(f"Drive Short upload failed ({os.path.basename(sp)}): {e}")
    else:
        logger.warning("No drive_service provided — skipping Drive upload.")

    # ── 6. Generate URLs ──────────────────────────────────────────────────────
    zip_download_url = f"https://drive.google.com/uc?id={zip_file_id}&export=download" if zip_file_id else "#"
    preview_url      = f"https://drive.google.com/file/d/{video_file_id}/preview" if video_file_id else zip_download_url
    metadata_url     = f"https://drive.google.com/file/d/{md_file_id}/view" if md_file_id else "#"

    logger.info(f"✅ Packaging complete. Files uploaded to Drive folder: {output_folder_id}")
    return {
        "zip_file_id":       zip_file_id,
        "video_file_id":     video_file_id,
        "metadata_md_id":    md_file_id,
        "shorts_file_ids":   shorts_file_ids,
        "zip_drive_url":     zip_download_url,
        "preview_drive_url": preview_url,
        "metadata_drive_url": metadata_url,
        "package_size_bytes": os.path.getsize(zip_path) if os.path.exists(zip_path) else 0,
        "shorts_uploaded":   len(shorts_file_ids),
    }
