import logging
from typing import Dict, Any, List
from pipeline.models import Project, EditDecision
from pipeline.firestore_client import update_progress, get_style_profile
from pipeline.stages.importance_detection import get_activity_at, is_audio_active_at
from pipeline.utils.retry import StageFailed

logger = logging.getLogger("ai_editor")

def merge_adjacent_decisions(decisions: List[EditDecision]) -> List[EditDecision]:
    """Merges adjacent edit decisions with identical operations and parameters."""
    if not decisions:
        return []
        
    merged = []
    current = decisions[0]
    
    for next_dec in decisions[1:]:
        # Merge criteria: same operation and same parameters (e.g. speed multiplier)
        if current.operation == next_dec.operation and current.params == next_dec.params:
            # Extend current decision end time
            current.end = next_dec.end
            current.reason = f"{current.reason} + {next_dec.reason}"
        else:
            merged.append(current)
            current = next_dec
            
    merged.append(current)
    logger.info(f"Merged {len(decisions)} decisions down to {len(merged)} decisions.")
    return merged

def cut_planning(
    project: Project,
    config: Any,
    importance_output: Dict[str, Any],
    activity_output: Dict[str, Any],
    db: Any
) -> Dict[str, Any]:
    """Cut planning stage: analyzes importance classification and activity to formulate a cut plan."""
    update_progress(db, project.id, 'cut_planning', 0.0, "Starting cut planning...")
    
    segments = importance_output.get('segments', [])
    windows = activity_output.get('windows', [])
    
    style_profile = get_style_profile(db)
    
    # Get parameters from style profile
    min_silence_s = style_profile.long_form.get('min_silence_remove_seconds', 2.0)
    multipliers = style_profile.long_form.get('speed_multipliers', {})
    
    speed_loading = min(16.0, max(1.5, float(multipliers.get('loading', 6.0))))
    speed_repetitive = min(16.0, max(1.5, float(multipliers.get('repetitive', 3.0))))
    speed_idle = min(16.0, max(1.5, float(multipliers.get('idle', 4.0))))
    speed_slow_typing = min(16.0, max(1.5, float(multipliers.get('slow_typing', 1.5))))
    
    # 1. Enforce min_silence_remove_seconds (convert short removals to keep)
    for seg in segments:
        duration = seg['end'] - seg['start']
        if seg['action'] == 'can_remove' and duration < min_silence_s:
            seg['action'] = 'should_keep'
            seg['reason'] = f"Preserved: silence duration ({duration:.2f}s) is shorter than minimum silence threshold ({min_silence_s}s)"
            
    raw_decisions = []
    
    # 2. Map segments to edit decisions
    for i, seg in enumerate(segments):
        start = seg['start']
        end = seg['end']
        action = seg['action']
        reason = seg.get('reason', '')
        
        # Security invariant: must_keep and should_keep must never be removed
        if action in ('must_keep', 'should_keep'):
            raw_decisions.append(EditDecision(
                start=start,
                end=end,
                operation='keep',
                params={},
                reason=reason or "Preserve educational content"
            ))
            
        elif action == 'can_compress':
            # Check visual activity to determine speed multiplier
            visual_activity = get_activity_at(windows, start, end)
            
            # Simple heuristic mapping for speed multiplier
            if visual_activity >= 0.04:
                multiplier = speed_loading
                op_reason = f"Speed up ({multiplier}x): Loading or compile screen detected"
            elif visual_activity >= 0.015:
                multiplier = speed_repetitive
                op_reason = f"Speed up ({multiplier}x): Typing or active scrolling detected"
            else:
                multiplier = speed_slow_typing
                op_reason = f"Speed up ({multiplier}x): Slow typing or low-activity transition"
                
            raw_decisions.append(EditDecision(
                start=start,
                end=end,
                operation='speed_up',
                params={'multiplier': multiplier},
                reason=f"{op_reason} | {reason}"
            ))
            
        elif action == 'can_remove':
            raw_decisions.append(EditDecision(
                start=start,
                end=end,
                operation='remove',
                params={},
                reason=reason or "Remove silence/idle time"
            ))
            
    # 3. Merge adjacent decisions to optimize video render chunks
    final_decisions = merge_adjacent_decisions(raw_decisions)
    
    decisions_dict = [d.to_dict() for d in final_decisions]
    output = {
        'decisions': decisions_dict
    }
    
    update_progress(db, project.id, 'cut_planning', 100.0, f"Cut plan generated with {len(final_decisions)} editing segments.")
    return output
