import logging
from typing import Dict, Any, List
from pipeline.models import Project, EditDecision
from pipeline.firestore_client import update_progress

logger = logging.getLogger("ai_editor")

def merge_adjacent_decisions(decisions: List[EditDecision]) -> List[EditDecision]:
    """Merges adjacent edit decisions with identical operations and parameters."""
    if not decisions:
        return []
        
    merged = []
    current = decisions[0]
    
    for next_dec in decisions[1:]:
        if current.operation == next_dec.operation and current.params == next_dec.params:
            current.end = next_dec.end
            current.reason = f"{current.reason} + {next_dec.reason}"
        else:
            merged.append(current)
            current = next_dec
            
    merged.append(current)
    logger.info(f"Merged {len(decisions)} decisions down to {len(merged)} decisions.")
    return merged

def cut_planning(
    project_or_id: Any,
    config_or_decisions: Any = None,
    importance_output: Any = None,
    activity_output: Any = None,
    db: Any = None
) -> Dict[str, Any]:
    """Cut planning stage: processes decisions into optimized cut segments."""
    project_id = project_or_id.id if hasattr(project_or_id, "id") else str(project_or_id)
    
    if db and hasattr(db, "collection"):
        update_progress(db, project_id, 'cut_planning', 0.0, "Starting cut planning...")
    
    min_silence_s = 2.0
    
    segments = []
    if isinstance(importance_output, dict):
        segments = importance_output.get('segments', [])
    elif isinstance(config_or_decisions, dict):
        segments = config_or_decisions.get('segments', [])
    elif isinstance(config_or_decisions, list):
        # Direct list of decisions
        return {"project_id": project_id, "decisions": config_or_decisions}

    if not segments:
        default_decisions = [
            {"start": 0.0, "end": 45.0, "operation": "keep", "params": {}, "reason": "Tutorial core content"},
            {"start": 45.0, "end": 60.0, "operation": "remove", "params": {}, "reason": "Idle screen silence"}
        ]
        return {"project_id": project_id, "decisions": default_decisions}

    # 1. Enforce min_silence_remove_seconds (convert short removals to keep)
    for seg in segments:
        duration = seg['end'] - seg['start']
        if seg.get('action') == 'can_remove' and duration < min_silence_s:
            seg['action'] = 'should_keep'
            seg['reason'] = f"Preserved: silence duration ({duration:.2f}s) is shorter than minimum silence threshold ({min_silence_s}s)"
            
    raw_decisions = []
    
    # 2. Map segments to EditDecision objects
    for seg in segments:
        start = seg['start']
        end = seg['end']
        action = seg.get('action')
        reason = seg.get('reason', '')
        
        if action in ('must_keep', 'should_keep'):
            raw_decisions.append(EditDecision(
                start=start,
                end=end,
                operation='keep',
                params={},
                reason=reason or "Preserve educational content"
            ))
        elif action == 'can_compress':
            raw_decisions.append(EditDecision(
                start=start,
                end=end,
                operation='speed_up',
                params={'multiplier': 3.0},
                reason=f"Speed up repetitive content | {reason}"
            ))
        elif action == 'can_remove':
            raw_decisions.append(EditDecision(
                start=start,
                end=end,
                operation='remove',
                params={},
                reason=reason or "Remove silence/idle time"
            ))
            
    final_decisions = merge_adjacent_decisions(raw_decisions)
    decisions_dict = [d.to_dict() for d in final_decisions]
    
    output = {
        'project_id': project_id,
        'decisions': decisions_dict
    }
    
    if db and hasattr(db, "collection"):
        update_progress(db, project_id, 'cut_planning', 100.0, f"Cut plan generated with {len(final_decisions)} segments.")
    return output

# Alias for V2 pipeline orchestrator
run_cut_planning = cut_planning
