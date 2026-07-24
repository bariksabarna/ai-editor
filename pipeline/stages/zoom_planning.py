import cv2
import logging
from typing import Dict, Any, List, Tuple
from pipeline.models import Project, ZoomEvent
from pipeline.firestore_client import update_progress, get_style_profile
from pipeline.utils.retry import StageFailed

logger = logging.getLogger("ai_editor")

def get_video_for_time(timestamp: float, video_details: List[Dict[str, Any]]) -> Tuple[str, float, float]:
    """Resolves the local video path, local timestamp, and global offset for a global timestamp."""
    offset = 0.0
    for detail in video_details:
        duration = detail['duration_seconds']
        if offset <= timestamp < offset + duration:
            return detail['local_path'], timestamp - offset, offset
        offset += duration
        
    if video_details:
        last = video_details[-1]
        last_offset = offset - last['duration_seconds']
        return last['local_path'], timestamp - last_offset, last_offset
    return "", timestamp, 0.0

def find_visual_centroid(video_path: str, start_local: float, end_local: float) -> Tuple[int, int]:
    """Computes the visual motion centroid between start, middle, and end frames of a segment."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return (960, 525)  # Screen center default for 1920x1050
        
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        fps = 30.0
        
    mid = (start_local + end_local) / 2
    timestamps = [start_local + 0.2, mid, end_local - 0.2]
    frames = []
    
    for t in timestamps:
        frame_idx = int(t * fps)
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, frame = cap.read()
        if ret:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            # Downscale frame to speed up moments calculation
            gray = cv2.resize(gray, (320, 180))
            frames.append(gray)
            
    cap.release()
    
    if len(frames) < 2:
        return (960, 525)
        
    # Compute absolute differences
    diff1 = cv2.absdiff(frames[0], frames[1])
    diff2 = cv2.absdiff(frames[1], frames[-1])
    combined = cv2.bitwise_or(diff1, diff2)
    
    # Calculate moments of the diff to find motion centroid
    M = cv2.moments(combined)
    if M["m00"] > 0:
        cx_320 = M["m10"] / M["m00"]
        cy_180 = M["m01"] / M["m00"]
        # Scale back to 1920x1050
        cx = int(cx_320 * (1920 / 320))
        cy = int(cy_180 * (1050 / 180))
        return (cx, cy)
        
    return (960, 525)

def zoom_planning(
    project: Project,
    config: Any,
    validation_output: Dict[str, Any],
    importance_output: Dict[str, Any],
    cut_output: Dict[str, Any],
    db: Any
) -> Dict[str, Any]:
    """Zoom planning stage: maps trigger words and motion centroids to generate camera zoom transitions."""
    update_progress(db, project.id, 'zoom_planning', 0.0, "Starting zoom planning...")
    
    video_details = validation_output.get('video_details', [])
    segments = importance_output.get('segments', [])
    decisions = cut_output.get('decisions', [])
    
    style_profile = get_style_profile(db)
    long_form = style_profile.long_form
    
    # Load configuration parameters
    zoom_triggers = long_form.get('zoom_trigger_phrases', getattr(config, 'zoom_trigger_phrases', []))
    zoom_min_dur = float(long_form.get('zoom_min_duration_s', 2.0))
    zoom_max_dur = float(long_form.get('zoom_max_duration_s', 8.0))
    
    zoom_events = []
    
    # Loop over kept segments and look for trigger phrases
    for seg in segments:
        text = seg.get('text', '').lower()
        start = seg['start']
        end = seg['end']
        duration = end - start
        
        # Check if segment matches trigger phrases and is kept
        matched_trigger = next((trig for trig in zoom_triggers if trig in text), None)
        
        if matched_trigger and seg['action'] in ('must_keep', 'should_keep'):
            # Verify that segment is not fully removed in the cut decisions
            is_kept = any(d['operation'] == 'keep' and d['start'] <= start < d['end'] for d in decisions)
            if not is_kept:
                continue
                
            # Get video path and local time offset
            video_path, local_time, offset = get_video_for_time(start, video_details)
            if not video_path:
                continue
                
            # Find motion centroid
            local_start = local_time
            local_end = local_time + duration
            cx, cy = find_visual_centroid(video_path, local_start, local_end)
            
            # Zoom parameters (1.8x zoom level)
            zoom_level = 1.8
            w = int(1920 / zoom_level)
            h = int(1050 / zoom_level)
            
            # Center the crop region around the centroid, clamp to video boundaries
            x = max(0, min(1920 - w, cx - w // 2))
            y = max(0, min(1050 - h, cy - h // 2))
            
            zoom_duration = min(duration, zoom_max_dur)
            if zoom_duration >= zoom_min_dur:
                zoom_events.append(ZoomEvent(
                    start=start,
                    end=start + zoom_duration,
                    region=[x, y, w, h],
                    zoom_level=zoom_level,
                    reason=f"Transcript trigger: '{matched_trigger}' (centroid: {cx}, {cy})"
                ))
                
    # Serialize to dictionary for checkpoint output
    zoom_events_dict = [z.to_dict() for z in zoom_events]
    output = {
        'zoom_events': zoom_events_dict
    }
    
    update_progress(db, project.id, 'zoom_planning', 100.0, f"Zoom planning complete. Planned {len(zoom_events)} zoom events.")
    return output
