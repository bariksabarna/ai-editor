import os
import subprocess
import logging
from typing import Dict, Any, List, Tuple, Optional
from pipeline.models import Project
from pipeline.firestore_client import update_progress
from pipeline.stages.zoom_planning import get_video_for_time
from pipeline.utils.retry import StageFailed

logger = logging.getLogger("ai_editor")

def get_atempo_filter(multiplier: float) -> str:
    """Chains atempo filters since FFmpeg caps single atempo filter to [0.5, 2.0]."""
    filters = []
    rem = multiplier
    while rem > 2.0:
        filters.append("atempo=2.0")
        rem /= 2.0
    if rem >= 0.5:
        filters.append(f"atempo={rem:.2f}")
    elif rem > 0:
        filters.append("atempo=0.5")
    return ",".join(filters)

def render_segment(
    input_path: str,
    start_local: float,
    end_local: float,
    operation: str,
    params: Dict[str, Any],
    zoom: Optional[Dict[str, Any]],
    output_path: str,
    crop_916: Optional[Dict[str, Any]] = None
) -> None:
    """Renders a single video segment with optional zoom, padding to 1080p, or vertical crop."""
    duration = end_local - start_local
    if duration <= 0.05:
        # Skip extremely short segments to avoid FFmpeg failures
        return

    # Build video filter chain
    vf_parts = []
    
    if crop_916:
        # Render as vertical Short: Crop first, then scale
        x, y, w, h = crop_916['x'], crop_916['y'], crop_916['w'], crop_916['h']
        out_w, out_h = crop_916['output_w'], crop_916['output_h']
        vf_parts.append(f"crop={w}:{h}:{x}:{y}")
        vf_parts.append(f"scale={out_w}:{out_h}:flags=lanczos")
    else:
        # Render as landscape long-form
        if zoom:
            # Apply zoom crop
            zx, zy, zw, zh = zoom['region']
            vf_parts.append(f"crop={zw}:{zh}:{zx}:{zy}")
            
        # Scale to standard 1920x1050 and pad to 1920x1080 with 15px black bars
        vf_parts.append("scale=1920:1050")
        vf_parts.append("pad=1920:1080:(ow-iw)/2:(oh-ih)/2:black")

    has_audio = True
    
    if operation == 'keep':
        vf = ",".join(vf_parts)
        cmd = [
            'ffmpeg', '-y',
            '-ss', f"{start_local:.3f}",
            '-to', f"{end_local:.3f}",
            '-i', input_path,
            '-vf', vf,
            '-c:v', 'libx264', '-preset', 'fast', '-crf', '21',
            '-c:a', 'aac', '-b:a', '128k',
            output_path
        ]
    elif operation == 'speed_up':
        mult = float(params.get('multiplier', 2.0))
        vf_parts.append(f"setpts=1/{mult}*PTS")
        vf = ",".join(vf_parts)
        af = get_atempo_filter(mult)
        
        cmd = [
            'ffmpeg', '-y',
            '-ss', f"{start_local:.3f}",
            '-to', f"{end_local:.3f}",
            '-i', input_path,
            '-filter_complex', f"[0:v]{vf}[v];[0:a]{af}[a]",
            '-map', '[v]', '-map', '[a]',
            '-c:v', 'libx264', '-preset', 'fast', '-crf', '21',
            '-c:a', 'aac', '-b:a', '128k',
            output_path
        ]
    else:
        # Operation is 'remove' — should not call render_segment for removed segments
        return

    # Run FFmpeg
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode != 0:
        error_msg = result.stderr.decode()
        logger.error(f"FFmpeg segment render failed: {error_msg}")
        raise StageFailed(f"FFmpeg rendering failed for segment {start_local:.2f}-{end_local:.2f}: {error_msg}")

def concat_segments(segment_paths: List[str], output_path: str) -> None:
    """Concatenates multiple video segments using FFmpeg's concat demuxer."""
    if not segment_paths:
        raise StageFailed("Cannot concatenate: segment list is empty.")
        
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    list_path = output_path + ".txt"
    
    with open(list_path, 'w') as f:
        for path in segment_paths:
            f.write(f"file '{path}'\n")
            
    cmd = [
        'ffmpeg', '-y',
        '-f', 'concat',
        '-safe', '0',
        '-i', list_path,
        '-c', 'copy',
        output_path
    ]
    
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if os.path.exists(list_path):
        os.remove(list_path)
        
    if result.returncode != 0:
        error_msg = result.stderr.decode()
        logger.error(f"FFmpeg concat failed: {error_msg}")
        raise StageFailed(f"FFmpeg concatenation failed: {error_msg}")

def rendering(
    project: Project,
    config: Any,
    validation_output: Dict[str, Any],
    cut_output: Dict[str, Any],
    zoom_output: Dict[str, Any],
    shorts_output: Dict[str, Any],
    db: Any
) -> Dict[str, Any]:
    """Rendering stage: renders long-form and short-form video files chunk-by-chunk."""
    update_progress(db, project.id, 'rendering', 0.0, "Starting video rendering...")
    
    video_details = validation_output.get('video_details', [])
    decisions = cut_output.get('decisions', [])
    zoom_events = zoom_output.get('zoom_events', [])
    shorts = shorts_output.get('shorts', [])
    
    temp_dir = f"/tmp/ai_editor/{project.id}/render"
    os.makedirs(temp_dir, exist_ok=True)
    
    # 1. Render Long-Form Video Segments
    logger.info("Rendering long-form video segments...")
    long_segment_files = []
    
    kept_decisions = [d for d in decisions if d['operation'] != 'remove']
    total_segments = len(kept_decisions)
    
    for i, dec in enumerate(kept_decisions):
        update_progress(
            db, project.id, 'rendering',
            (i / (total_segments + len(shorts) + 1)) * 90.0,
            f"Rendering main video segment {i+1} of {total_segments}..."
        )
        
        start = dec['start']
        end = dec['end']
        op = dec['operation']
        params = dec.get('params', {})
        
        # Check for overlapping zoom event
        overlapping_zoom = None
        for z in zoom_events:
            if z['start'] <= start < z['end']:
                overlapping_zoom = z
                break
                
        # Resolve which input video and local offset
        video_path, local_time, offset = get_video_for_time(start, video_details)
        if not video_path:
            continue
            
        local_start = local_time
        local_end = local_time + (end - start)
        
        seg_output_path = os.path.join(temp_dir, f"main_seg_{i:04d}.mp4")
        
        render_segment(
            input_path=video_path,
            start_local=local_start,
            end_local=local_end,
            operation=op,
            params=params,
            zoom=overlapping_zoom,
            output_path=seg_output_path
        )
        
        if os.path.exists(seg_output_path):
            long_segment_files.append(seg_output_path)
            
    # Concatenate main video segments
    logger.info("Concatenating main video segments...")
    final_video_path = os.path.join(temp_dir, f"final_edited_video.mp4")
    concat_segments(long_segment_files, final_video_path)
    
    # Clean up temporary main segment files
    for path in long_segment_files:
        if os.path.exists(path):
            os.remove(path)
            
    # 2. Render Shorts
    logger.info("Rendering Shorts...")
    rendered_shorts_paths = []
    
    for idx, s in enumerate(shorts):
        short_pct = 90.0 * (total_segments + idx) / (total_segments + len(shorts) + 1)
        update_progress(db, project.id, 'rendering', short_pct, f"Rendering Short {idx+1} of {len(shorts)}: {s['title']}...")
        
        short_start = s['start']
        short_end = s['end']
        crop_region = s['crop_region']
        
        # Find decisions overlapping with this short
        short_segment_files = []
        seg_counter = 0
        
        for dec in decisions:
            if dec['operation'] == 'remove':
                continue
            # Check overlap
            if not (dec['end'] <= short_start or dec['start'] >= short_end):
                overlap_start = max(dec['start'], short_start)
                overlap_end = min(dec['end'], short_end)
                
                video_path, local_time, offset = get_video_for_time(overlap_start, video_details)
                if not video_path:
                    continue
                    
                local_start = local_time
                local_end = local_time + (overlap_end - overlap_start)
                
                short_seg_path = os.path.join(temp_dir, f"short_{idx}_seg_{seg_counter:04d}.mp4")
                
                render_segment(
                    input_path=video_path,
                    start_local=local_start,
                    end_local=local_end,
                    operation=dec['operation'],
                    params=dec.get('params', {}),
                    zoom=None,  # No landscape zoom on vertical Shorts
                    output_path=short_seg_path,
                    crop_916=crop_region
                )
                
                if os.path.exists(short_seg_path):
                    short_segment_files.append(short_seg_path)
                    seg_counter += 1
                    
        # Concatenate short segments
        short_output_path = os.path.join(temp_dir, f"short_{idx}.mp4")
        concat_segments(short_segment_files, short_output_path)
        rendered_shorts_paths.append(short_output_path)
        
        # Clean up temporary short segments
        for path in short_segment_files:
            if os.path.exists(path):
                os.remove(path)
                
    # 3. Create 720p Preview Streamable Video
    update_progress(db, project.id, 'rendering', 95.0, "Creating low-resolution preview video...")
    preview_video_path = os.path.join(temp_dir, "preview_720p.mp4")
    
    cmd_preview = [
        'ffmpeg', '-y',
        '-i', final_video_path,
        '-vf', 'scale=-2:720',
        '-c:v', 'libx264', '-preset', 'fast', '-crf', '28',
        '-c:a', 'aac', '-b:a', '96k',
        preview_video_path
    ]
    
    result_preview = subprocess.run(cmd_preview, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result_preview.returncode != 0:
        logger.warning(f"Could not generate low-res preview: {result_preview.stderr.decode()}. Defaulting preview to final video.")
        # fallback copy
        import shutil
        shutil.copyfile(final_video_path, preview_video_path)
        
    output = {
        'final_video_path': final_video_path,
        'preview_video_path': preview_video_path,
        'shorts_paths': rendered_shorts_paths
    }
    
    update_progress(db, project.id, 'rendering', 100.0, "Video rendering complete.")
    return output
