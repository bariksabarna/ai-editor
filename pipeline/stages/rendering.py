import os
import subprocess
import logging
import shutil
from typing import Dict, Any, List, Tuple, Optional
from pipeline.firestore_client import update_progress
from pipeline.utils.retry import StageFailed
from pipeline.utils.ffmpeg_helpers import (
    get_video_duration,
    get_video_dimensions,
    get_atempo_filter,
    extract_clip,
    concat_files
)
from pipeline.drive import get_drive_service
from pipeline.utils.checkpoint_manager import load_checkpoint

logger = logging.getLogger("ai_editor")

def rendering(
    project_or_id: Any,
    video_path_or_config: Any = None,
    zoom_planning_or_output: Any = None,
    output_path_or_cut: Any = None,
    config_or_zoom: Any = None,
    db: Any = None
) -> Dict[str, Any]:
    """
    Rendering stage: renders final edited video output.
    Applies edit decisions (keep, speed_up, remove) and zoom events to the source video.
    """
    project_id = project_or_id.id if hasattr(project_or_id, "id") else str(project_or_id)
    video_path = video_path_or_config
    zoom_data = zoom_planning_or_output
    out_video_path = output_path_or_cut
    config = config_or_zoom

    if db and hasattr(db, "collection"):
        update_progress(db, project_id, 'rendering', 5.0, "Loading edit decisions for rendering...")

    # Load cut decisions from checkpoint
    decisions = []
    try:
        drive_service = get_drive_service()
        cut_checkpoint = load_checkpoint(drive_service, project_id, "cut_planning", config)
        if cut_checkpoint and isinstance(cut_checkpoint, dict):
            decisions = cut_checkpoint.get("decisions", [])
    except Exception as e:
        logger.warning(f"Could not load cut_planning checkpoint: {e}")

    # Fallback to default if no decisions loaded
    if not decisions:
        logger.warning("No edit decisions found. Defaulting to keeping the entire video.")
        duration = get_video_duration(video_path) or 60.0
        decisions = [{"start": 0.0, "end": duration, "operation": "keep", "params": {}}]

    # Extract zoom events
    zoom_events = []
    if isinstance(zoom_data, dict):
        zoom_events = zoom_data.get("zoom_events", [])

    logger.info(f"Loaded {len(decisions)} edit decisions and {len(zoom_events)} zoom events.")

    # 1. Gather all boundary timestamps to split segments cleanly
    video_duration = get_video_duration(video_path)
    if video_duration <= 0.0:
        video_duration = max([d.get("end", 0.0) for d in decisions] + [0.0]) or 3600.0

    timestamps = {0.0, video_duration}
    for d in decisions:
        timestamps.add(max(0.0, min(d["start"], video_duration)))
        timestamps.add(max(0.0, min(d["end"], video_duration)))
    for z in zoom_events:
        timestamps.add(max(0.0, min(z["start"], video_duration)))
        timestamps.add(max(0.0, min(z["end"], video_duration)))

    sorted_ts = sorted(list(timestamps))
    logger.info(f"Splitting video into {len(sorted_ts) - 1} sub-segments based on cuts and zooms.")

    # Get video dimensions for cropping/scaling
    width, height = get_video_dimensions(video_path)

    # Temporary directory for rendering clips
    temp_render_dir = f"/tmp/render_{project_id}"
    if os.path.exists(temp_render_dir):
        shutil.rmtree(temp_render_dir)
    os.makedirs(temp_render_dir, exist_ok=True)

    clip_files = []

    # 2. Render each sub-segment
    total_segments = len(sorted_ts) - 1
    rendered_count = 0

    for i in range(total_segments):
        t1 = sorted_ts[i]
        t2 = sorted_ts[i+1]
        duration = t2 - t1
        if duration <= 0.05:
            continue

        # Find which edit decision covers this interval
        active_dec = None
        for d in decisions:
            if d["start"] <= t1 + 0.01 and d["end"] >= t2 - 0.01:
                active_dec = d
                break

        # Default to keep if not specified
        op = "keep"
        params = {}
        if active_dec:
            op = active_dec.get("operation", "keep")
            params = active_dec.get("params", {})

        if op == "remove":
            logger.info(f"Segment [{t1:.2f}s - {t2:.2f}s]: REMOVE (skipped)")
            continue

        # Find if any zoom event covers this interval
        active_zoom = None
        for z in zoom_events:
            if z["start"] <= t1 + 0.01 and z["end"] >= t2 - 0.01:
                active_zoom = z
                break

        # Setup FFmpeg filters
        video_filters = []
        audio_filters = []

        # Apply zoom if active
        if active_zoom:
            region = active_zoom.get("region")
            if region and len(region) == 4:
                rx1, ry1, rx2, ry2 = region
                # Ensure values are even for FFmpeg compatibility
                rw = int(rx2 - rx1)
                rh = int(ry2 - ry1)
                rx = int(rx1)
                ry = int(ry1)
                rw = rw - (rw % 2)
                rh = rh - (rh % 2)
                rx = rx - (rx % 2)
                ry = ry - (ry % 2)
                
                # Constrain to video boundary safety
                rw = max(2, min(rw, width))
                rh = max(2, min(rh, height))
                rx = max(0, min(rx, width - rw))
                ry = max(0, min(ry, height - rh))

                video_filters.append(f"crop={rw}:{rh}:{rx}:{ry}")
                video_filters.append(f"scale={width}:{height}")
                logger.info(f"Segment [{t1:.2f}s - {t2:.2f}s]: Zoom applied region={region}")

        # Apply speed_up if active
        if op == "speed_up":
            mult = float(params.get("multiplier", 3.0))
            if mult > 1.0:
                video_filters.append(f"setpts=PTS/{mult}")
                audio_filters.append(get_atempo_filter(mult))
                logger.info(f"Segment [{t1:.2f}s - {t2:.2f}s]: Speed up {mult}x applied")

        # Compile filters into ffmpeg strings
        vf_str = ",".join(video_filters) if video_filters else None
        af_str = ",".join(audio_filters) if audio_filters else None

        clip_name = f"clip_{rendered_count:04d}.mp4"
        clip_out_path = os.path.join(temp_render_dir, clip_name)

        if db and hasattr(db, "collection"):
            pct = 5.0 + (float(i) / total_segments) * 85.0
            msg = f"Rendering segment {i+1}/{total_segments} ({t1:.1f}s - {t2:.1f}s)..."
            update_progress(db, project_id, 'rendering', pct, msg)

        logger.info(f"Extracting clip: {t1:.2f}s to {t2:.2f}s (dur={duration:.2f}s) to {clip_name}")
        try:
            extract_clip(
                input_path=video_path,
                start=t1,
                duration=duration,
                output_path=clip_out_path,
                video_filter=vf_str,
                audio_filter=af_str
            )
            if os.path.exists(clip_out_path) and os.path.getsize(clip_out_path) > 0:
                clip_files.append(clip_out_path)
                rendered_count += 1
        except Exception as clip_err:
            logger.error(f"Failed to render segment [{t1:.2f}s - {t2:.2f}s]: {clip_err}")
            # Non-fatal: log and continue to preserve rest of the video
            pass

    # 3. Concatenate all segments into the final video
    if not clip_files:
        raise StageFailed("No valid video segments were rendered. Cannot generate final video.")

    if db and hasattr(db, "collection"):
        update_progress(db, project_id, 'rendering', 90.0, "Concatenating rendered clips...")

    logger.info(f"Concatenating {len(clip_files)} clips into final video: {out_video_path}")
    os.makedirs(os.path.dirname(out_video_path), exist_ok=True)
    
    try:
        concat_files(clip_files, out_video_path)
    except Exception as concat_err:
        raise StageFailed(f"Failed to concatenate segments: {concat_err}")

    # Cleanup temporary clips
    try:
        shutil.rmtree(temp_render_dir)
    except Exception:
        pass

    output = {
        'project_id': project_id,
        'final_video_path': out_video_path,
        'preview_video_path': out_video_path,
        'shorts_paths': []
    }

    if db and hasattr(db, "collection"):
        update_progress(db, project_id, 'rendering', 100.0, "Video rendering complete!")
    return output

# Function alias for V2 orchestrator
run_rendering = rendering
