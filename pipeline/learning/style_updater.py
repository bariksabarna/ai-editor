import datetime
from datetime import timezone
import json
import logging
from typing import Any, Dict, List
from pipeline.models import StyleProfile
from pipeline.utils.llm_client import call_llm

logger = logging.getLogger("ai_editor")

STYLE_UPDATER_SYSTEM_PROMPT = """You are the learning engine of the Personal AI Video Editor.
Your job is to analyze creator feedback on a completed project and suggest parameter changes to the style profile.

Parameters and their strict bounds:
- long_form.min_silence_remove_seconds: min 0.5, max 10.0 (Default 2.0)
- long_form.min_idle_remove_seconds: min 1.0, max 15.0 (Default 3.0)
- long_form.importance_keep_threshold: min 0.1, max 0.5 (Default 0.3, CANNOT exceed 0.5)
- long_form.preferred_avg_segment_duration_s: min 2.0, max 60.0 (Default 8.5)
- long_form.zoom_min_duration_s: min 1.0, max 5.0 (Default 2.0)
- long_form.zoom_max_duration_s: min 3.0, max 15.0 (Default 8.0)
- long_form.speed_multipliers.loading: min 2.0, max 16.0 (Default 6.0)
- long_form.speed_multipliers.repetitive: min 1.5, max 8.0 (Default 3.0)
- shorts.min_duration_seconds: min 15, max 60 (Default 30)
- shorts.max_duration_seconds: min 45, max 180 (Default 90)
- shorts.quality_threshold: min 0.3, max 0.9 (Default 0.65)

Guideline mappings:
- "Too many cuts", "hyper-active editing" -> INCREASE min_silence_remove_seconds, DECREASING importance_keep_threshold (keeps more content, making it smoother).
- "Too slow", "dead air" -> DECREASE min_silence_remove_seconds, INCREASE importance_keep_threshold.
- "Too fast/too sped up" -> DECREASE speed_multipliers.

Output ONLY a JSON object:
{
  "changes": [
    {"parameter": "dotted_path_to_parameter", "new_value": float, "reason": "string"}
  ]
}
"""

PARAM_BOUNDS = {
    "long_form.min_silence_remove_seconds": (0.5, 10.0),
    "long_form.min_idle_remove_seconds": (1.0, 15.0),
    "long_form.importance_keep_threshold": (0.1, 0.5),
    "long_form.preferred_avg_segment_duration_s": (2.0, 60.0),
    "long_form.zoom_min_duration_s": (1.0, 5.0),
    "long_form.zoom_max_duration_s": (3.0, 15.0),
    "long_form.speed_multipliers.loading": (2.0, 16.0),
    "long_form.speed_multipliers.repetitive": (1.5, 8.0),
    "shorts.min_duration_seconds": (15.0, 60.0),
    "shorts.max_duration_seconds": (45.0, 180.0),
    "shorts.quality_threshold": (0.3, 0.9),
}

def get_nested_val(d: dict, path: str) -> Any:
    """Helper to get nested dictionary value by dotted path."""
    keys = path.split('.')
    curr = d
    for k in keys:
        if isinstance(curr, dict) and k in curr:
            curr = curr[k]
        else:
            return None
    return curr

def set_nested_val(d: dict, path: str, val: Any) -> None:
    """Helper to set nested dictionary value by dotted path."""
    keys = path.split('.')
    curr = d
    for k in keys[:-1]:
        if k not in curr:
            curr[k] = {}
        curr = curr[k]
    curr[keys[-1]] = val

def update_style_profile_with_feedback(
    db: Any,
    rating: int,
    feedback_text: str,
    project_id: str,
    config: Any
) -> None:
    """Loads current style profile, computes changes using LLM, validates/clamps them, and updates Firestore."""
    logger.info(f"Triggering style profile update based on rating={rating}, feedback='{feedback_text}'...")
    
    # 1. Fetch current style profile
    profile_ref = db.collection('style_profile').document('current')
    profile_snap = profile_ref.get()
    
    if profile_snap.exists:
        profile_dict = profile_snap.to_dict()
    else:
        # Fallback to style_profiles/default for backward compatibility
        fallback_ref = db.collection('style_profiles').document('default')
        fallback_snap = fallback_ref.get()
        if fallback_snap.exists:
            profile_dict = fallback_snap.to_dict()
        else:
            profile_dict = StyleProfile().to_dict()
        
    if not feedback_text.strip():
        logger.info("Feedback text is empty. Skipping LLM parameter updates.")
        # Increment processed counter
        profile_dict['projects_processed'] = profile_dict.get('projects_processed', 0) + 1
        profile_ref.set(profile_dict)
        db.collection('style_profiles').document('default').set(profile_dict)
        return


    # 2. Call LLM to suggest updates
    user_prompt = {
        "current_profile": profile_dict,
        "feedback": {
            "rating": rating,
            "feedback_text": feedback_text,
            "project_id": project_id
        }
    }
    
    try:
        result = call_llm(STYLE_UPDATER_SYSTEM_PROMPT, json.dumps(user_prompt), config)
        changes = result.get('changes', [])
    except Exception as e:
        logger.error(f"Failed to analyze style feedback via LLM: {e}. Skipping updates.")
        return

    applied_changes = {}
    
    # 3. Apply and validate changes
    for change in changes:
        param_path = change.get('parameter', '')
        new_val = change.get('new_value')
        
        if param_path in PARAM_BOUNDS and new_val is not None:
            min_b, max_b = PARAM_BOUNDS[param_path]
            # Clamp value to bounds
            clamped_val = float(min(max_b, max(min_b, new_val)))
            
            old_val = get_nested_val(profile_dict, param_path)
            
            if old_val != clamped_val:
                set_nested_val(profile_dict, param_path, clamped_val)
                applied_changes[param_path] = {
                    "old": old_val,
                    "new": clamped_val
                }
                logger.info(f"Adjusted style parameter {param_path}: {old_val} -> {clamped_val} ({change.get('reason')})")

    # 4. Enforce immutable rules
    # long_form.preserve_uncertain_content must remain true
    if 'long_form' in profile_dict:
        profile_dict['long_form']['preserve_uncertain_content'] = True
        # Clamp importance_keep_threshold strictly at 0.5 max
        val = profile_dict['long_form'].get('importance_keep_threshold', 0.3)
        if val > 0.5:
            profile_dict['long_form']['importance_keep_threshold'] = 0.5
            
    # 5. Log to history and save
    if applied_changes:
        history_entry = {
            "timestamp": datetime.datetime.now(timezone.utc).isoformat(),
            "trigger": "feedback",
            "project_id": project_id,
            "rating": rating,
            "changes": applied_changes,
            "feedback_summary": feedback_text
        }
        if 'learning_history' not in profile_dict:
            profile_dict['learning_history'] = {"adjustments": []}
        profile_dict['learning_history']['adjustments'].append(history_entry)
        
    profile_dict['projects_processed'] = profile_dict.get('projects_processed', 0) + 1
    profile_dict['last_updated'] = datetime.datetime.now(timezone.utc).isoformat()
    
    profile_ref.set(profile_dict)
    db.collection('style_profiles').document('default').set(profile_dict)
    logger.info("Style profile update complete.")

