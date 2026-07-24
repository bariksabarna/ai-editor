import json
import logging
from typing import Dict, Any, List
from pipeline.models import Project, ShortPlan
from pipeline.firestore_client import update_progress, get_style_profile
from pipeline.stages.zoom_planning import get_video_for_time, find_visual_centroid
from pipeline.utils.llm_client import call_llm

logger = logging.getLogger("ai_editor")

SHORTS_TITLE_PROMPT = """You are creating a YouTube Short from a longer coding tutorial.
Generate a punchy, click-worthy (but not spammy) title of less than 60 characters for this Short based on its transcript.
Return ONLY a JSON object with key "title":
{"title": "Your Generated Title"}
Do not include any other text, markdown formatting, or markdown block wrappers.
"""

def generate_short_title(transcript_text: str, config: Any) -> str:
    """Generates a title for a Short using LLM, with fallback."""
    try:
        result = call_llm(SHORTS_TITLE_PROMPT, f"Short Transcript:\n{transcript_text}", config)
        return result.get('title', "Educational Coding Insight").strip()
    except Exception as e:
        logger.warning(f"Failed to generate Short title via LLM: {e}. Using heuristic title.")
        # Heuristic title from first few words
        words = [w for w in transcript_text.split() if w]
        snippet = " ".join(words[:5]) if words else "Useful Concept"
        return f"Coding Tip: {snippet}..."

def shorts_detection(
    project: Project,
    config: Any,
    validation_output: Dict[str, Any],
    importance_output: Dict[str, Any],
    db: Any
) -> Dict[str, Any]:
    """Shorts detection stage: finds high-quality 30-90s educational segments to produce vertical shorts."""
    update_progress(db, project.id, 'shorts_detection', 0.0, "Starting shorts detection...")
    
    video_details = validation_output.get('video_details', [])
    segments = importance_output.get('segments', [])
    
    style_profile = get_style_profile(db)
    shorts_settings = style_profile.shorts
    
    min_dur = float(shorts_settings.get('min_duration_seconds', getattr(config, 'shorts_min_seconds', 30)))
    max_dur = float(shorts_settings.get('max_duration_seconds', getattr(config, 'shorts_max_seconds', 90)))
    quality_thresh = float(shorts_settings.get('quality_threshold', getattr(config, 'shorts_quality_threshold', 0.65)))
    max_shorts = int(shorts_settings.get('max_per_video', 10))
    
    candidates = []
    n = len(segments)
    
    # 1. Greedy sliding window search for candidate segments
    for i in range(n):
        seg_i = segments[i]
        # Only start candidates on kept segments to ensure good starting content
        if seg_i['action'] not in ('must_keep', 'should_keep'):
            continue
            
        current_text = []
        duration = 0.0
        j = i
        
        while j < n:
            seg_j = segments[j]
            seg_dur = seg_j['end'] - seg_j['start']
            
            # Avoid extending the short if it exceeds max duration
            if duration + seg_dur > max_dur:
                break
                
            duration += seg_dur
            current_text.append(seg_j.get('text', ''))
            
            # Check if this window length meets the minimum duration constraint
            if duration >= min_dur:
                window_segs = segments[i:j+1]
                # Calculate average importance score of segments in this window
                avg_score = sum(s.get('importance_score', 0.0) for s in window_segs) / len(window_segs)
                
                if avg_score >= quality_thresh:
                    candidates.append({
                        'start_idx': i,
                        'end_idx': j,
                        'start': seg_i['start'],
                        'end': seg_j['end'],
                        'duration': duration,
                        'avg_score': avg_score,
                        'text': " ".join(current_text)
                    })
            j += 1
            
    # Sort candidates by average score descending to select the best ones first
    candidates.sort(key=lambda x: x['avg_score'], reverse=True)
    
    selected_shorts = []
    used_ranges = []  # List of (start, end) tuples to prevent overlapping shorts
    
    # 2. Greedy interval scheduling (non-overlapping)
    for cand in candidates:
        if len(selected_shorts) >= max_shorts:
            break
            
        # Check overlap
        overlap = False
        for u_start, u_end in used_ranges:
            # Overlap if candidate start is inside used range, or candidate end is inside used range
            if not (cand['end'] <= u_start or cand['start'] >= u_end):
                overlap = True
                break
                
        if not overlap:
            selected_shorts.append(cand)
            used_ranges.append((cand['start'], cand['end']))
            
    # Sort chosen shorts chronologically
    selected_shorts.sort(key=lambda x: x['start'])
    logger.info(f"Detected {len(selected_shorts)} non-overlapping shorts candidates.")
    
    # 3. Create ShortPlan objects with crops and titles
    final_shorts = []
    for idx, s in enumerate(selected_shorts):
        update_progress(db, project.id, 'shorts_detection', 20.0 + (idx / len(selected_shorts)) * 70.0, f"Processing short {idx+1} of {len(selected_shorts)}...")
        
        # Get video path and local time offset for center of short to run centroid check
        midpoint = (s['start'] + s['end']) / 2
        video_path, local_time, offset = get_video_for_time(midpoint, video_details)
        
        cx, cy = 960, 525  # default screen center
        if video_path:
            local_mid = local_time
            # Get centroid using a short 2-second range around the midpoint
            cx, cy = find_visual_centroid(video_path, max(0.0, local_mid - 1.0), local_mid + 1.0)
            
        # 9:16 Crop: width = 1050 * (9/16) ≈ 591px. height = 1050
        crop_w = int(1050 * 9 / 16)
        crop_h = 1050
        crop_x = max(0, min(1920 - crop_w, cx - crop_w // 2))
        crop_y = 0
        
        crop_region = {
            'x': crop_x,
            'y': crop_y,
            'w': crop_w,
            'h': crop_h,
            'output_w': 1080,
            'output_h': 1920
        }
        
        # Generate title using LLM
        title = generate_short_title(s['text'], config)
        
        # Collect constituent segments for display/metadata
        constituent_segs = segments[s['start_idx']:s['end_idx']+1]
        
        final_shorts.append(ShortPlan(
            start=s['start'],
            end=s['end'],
            crop_region=crop_region,
            title=title,
            segments=constituent_segs
        ))
        
    # Update project shorts count in Firestore
    db.collection('projects').document(project.id).update({
        'shorts_count': len(final_shorts)
    })
    
    shorts_dict = [fs.to_dict() for fs in final_shorts]
    output = {
        'shorts': shorts_dict
    }
    
    update_progress(db, project.id, 'shorts_detection', 100.0, f"Shorts detection complete. Created {len(final_shorts)} shorts.")
    return output
