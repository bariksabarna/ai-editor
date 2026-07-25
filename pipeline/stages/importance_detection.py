import json
import logging
from typing import Dict, Any, List
from pipeline.models import Project, Segment, StyleProfile
from pipeline.firestore_client import update_progress, get_style_profile
from pipeline.utils.llm_client import call_llm
from pipeline.utils.retry import LLMUnavailable

logger = logging.getLogger("ai_editor")

IMPORTANCE_SYSTEM_PROMPT = """You are analyzing the transcript of an educational screen-recording video for a YouTube channel.
Your job is to assign an importance score (0.0 to 1.0) to each transcript segment.

Educational content = HIGH importance (0.7-1.0):
- Explaining a concept for the first time
- Demonstrating how something works
- Key insights, aha moments, mistakes with lessons
- Project updates with educational value
- "Important" language: "the key thing", "notice that", "this is why", "remember this"

Dead time = LOW importance (0.0-0.3):
- Silence only (no text)
- "Um", "uh", filler words only
- Off-topic tangents
- Repeated or already-explained content

When uncertain: return 0.5 (the system will default to KEEP for scores 0.3-0.7)

Return ONLY a JSON object with a key "scores" containing an array of objects:
{"scores": [{"start": float, "end": float, "score": float, "reason": str}]}
Do not include any other text, markdown formatting or markdown block wrappers.
"""

def get_activity_at(windows: List[Dict[str, Any]], start: float, end: float) -> float:
    """Returns the maximum visual activity score overlapping the segment [start, end]."""
    scores = [w.get('visual_score', w.get('visual_activity', 0.0)) for w in windows if w.get('start', 0.0) < end and w.get('end', 0.0) > start]
    return max(scores) if scores else 0.0

def is_audio_active_at(windows: List[Dict[str, Any]], start: float, end: float) -> bool:
    """Returns True if audio is active in any window overlapping the segment [start, end]."""
    for w in windows:
        if w.get('start', 0.0) < end and w.get('end', 0.0) > start:
            if w.get('audio_active', False):
                return True
    return False

def run_heuristic_importance(segments: List[Dict[str, Any]], windows: List[Dict[str, Any]], keep_thresh: float) -> List[Dict[str, Any]]:
    """Heuristics-only fallback. Keeps everything with speech or motion, removes pure dead time."""
    logger.warning("LLM unavailable. Falling back to heuristics-only importance detection.")
    for seg in segments:
        text_len = len(seg.get('text', '').strip())
        has_speech = text_len > 0
        has_motion = get_activity_at(windows, seg['start'], seg['end']) > 0.01
        
        if has_speech or has_motion:
            seg['importance_score'] = 0.6
            seg['action'] = 'should_keep'
            seg['reason'] = 'Heuristic: Speech or visual activity detected (LLM unavailable)'
        else:
            seg['importance_score'] = 0.1
            seg['action'] = 'can_remove'
            seg['reason'] = 'Heuristic: No speech and no visual activity (LLM unavailable)'
    return segments

def classify_action(score: float, keep_threshold: float) -> str:
    """
    Classifies the action to perform based on the importance score.
    Strictly keeps any segment with score 0.3-0.7 as 'should_keep'.
    """
    if score >= 0.7:
        return 'must_keep'
    elif score >= keep_threshold:
        return 'should_keep'
    elif score >= 0.15:
        return 'can_compress'
    else:
        return 'can_remove'

def importance_detection(
    project_or_id: Any,
    config: Any,
    transcription_output: Dict[str, Any] = None,
    activity_output: Dict[str, Any] = None,
    db: Any = None
) -> Dict[str, Any]:
    """Importance detection stage: fast heuristic pre-pass, LLM scoring, and fallback handling."""
    project_id = project_or_id.id if hasattr(project_or_id, "id") else str(project_or_id)
    if db:
        update_progress(db, project_id, 'importance_detection', 0.0, "Starting importance detection...")
    
    segments = transcription_output.get('segments', []) if transcription_output else []
    windows = activity_output.get('windows', []) if activity_output else []
    
    keep_thresh = 0.3
    
    # 1. Fast heuristic pre-pass
    for seg in segments:
        duration = seg['end'] - seg['start']
        text = seg.get('text', '').strip()
        
        if duration < 0.2:
            seg['importance_score'] = 0.1
            seg['reason'] = "Heuristic: Segment too short"
        elif len(text) == 0:
            audio_active = is_audio_active_at(windows, seg['start'], seg['end'])
            visual_active = get_activity_at(windows, seg['start'], seg['end']) > 0.01
            
            if not audio_active and not visual_active:
                seg['importance_score'] = 0.05
                seg['reason'] = "Heuristic: Pure silence and idle screen"
            else:
                seg['importance_score'] = 0.4
                seg['reason'] = "Heuristic: Silent but has activity"
        else:
            seg['importance_score'] = 0.5
            seg['reason'] = ""
            
    uncertain_segments = [s for s in segments if 0.3 <= s['importance_score'] <= 0.7]
    
    if uncertain_segments:
        batch_size = getattr(config, 'llm_batch_size', 50)
        batches = [uncertain_segments[i:i + batch_size] for i in range(0, len(uncertain_segments), batch_size)]
        
        try:
            for b_idx, batch in enumerate(batches):
                llm_input = [{'start': s['start'], 'end': s['end'], 'text': s['text']} for s in batch]
                try:
                    result = call_llm(IMPORTANCE_SYSTEM_PROMPT, json.dumps(llm_input), config)
                    scores_list = result.get('scores', [])
                    for seg, score_data in zip(batch, scores_list):
                        seg['importance_score'] = float(score_data.get('score', 0.5))
                        seg['reason'] = score_data.get('reason', 'LLM evaluated')
                except LLMUnavailable:
                    raise
                except Exception as batch_err:
                    for seg in batch:
                        seg['importance_score'] = 0.5
                        seg['reason'] = f"LLM error: default score applied"
        except LLMUnavailable:
            segments = run_heuristic_importance(segments, windows, keep_thresh)
            
    for seg in segments:
        seg['action'] = classify_action(seg['importance_score'], keep_thresh)
        if not seg.get('reason'):
            seg['reason'] = f"Classified as {seg['action']} based on score {seg['importance_score']}"
            
    output = {
        'segments': segments
    }
    
    if db:
        update_progress(db, project_id, 'importance_detection', 100.0, "Importance detection complete.")
    return output

# Function alias for V2 orchestrator
run_importance_detection = importance_detection
