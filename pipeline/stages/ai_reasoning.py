"""
Multimodal AI Reasoning Stage for AI Editor V2.
Constructs a comprehensive multimodal representation of the video (visual, audio, transcript, style, reference behaviors)
and passes it to the Local LLM (Qwen) to generate structured edit decisions with explicit human-readable reasoning.

NEW: Trigger phrase decisions (fast-forward, zoom, cut commands voiced by the creator) are extracted
FIRST from the transcript and merged on top of LLM decisions with highest priority.
"""

import logging
from typing import Dict, Any, List
from pipeline.utils.local_llm_client import LocalLLMClient
from pipeline.learning.behavior_db import BehaviorDatabase
from pipeline.stages.trigger_phrase_detector import detect_trigger_phrases, merge_trigger_decisions_with_llm

logger = logging.getLogger(__name__)

def run_multimodal_ai_reasoning(
    project_id: str,
    transcript_data: List[Dict[str, Any]],
    video_analysis: Dict[str, Any],
    audio_analysis: Dict[str, Any],
    style_profile: Any,
    db: Any = None,
    config: Any = None,
    *args,
    **kwargs
) -> Dict[str, Any]:
    """Generates structured video edit decisions using trigger phrases + Local LLM multimodal reasoning."""
    logger.info(f"[{project_id}] Running Stage 4: Multimodal AI Reasoning Engine (Local LLM + Trigger Phrases)...")

    # Coerce style_profile to dict — Firestore sometimes returns lists or None
    if not isinstance(style_profile, dict):
        logger.warning(f"style_profile is type {type(style_profile).__name__} — resetting to empty dict.")
        style_profile = {}

    duration_sec = video_analysis.get("duration_seconds", 60.0) if isinstance(video_analysis, dict) else 60.0
    silence_windows = audio_analysis.get("silence_windows", []) if isinstance(audio_analysis, dict) else []
    visual_timeline = video_analysis.get("visual_timeline", []) if isinstance(video_analysis, dict) else []
    scene_changes = video_analysis.get("scene_changes", []) if isinstance(video_analysis, dict) else []

    # ── STEP 1: Trigger Phrase Detection (highest priority) ─────────────────
    # Scan transcript for creator-voiced commands (fast forward start/stop, zoom in/out, etc.)
    ff_multiplier = 5.0
    if isinstance(style_profile, dict):
        lf = style_profile.get("long_form", {})
        ff_multiplier = lf.get("speed_multipliers", {}).get("repetitive", 5.0) if isinstance(lf, dict) else 5.0

    trigger_result = detect_trigger_phrases(
        transcript=transcript_data,
        ff_multiplier=ff_multiplier,
        video_duration=duration_sec,
    )
    trigger_decisions = trigger_result["trigger_decisions"]
    trigger_count     = trigger_result["trigger_count"]
    trigger_log       = trigger_result["trigger_log"]

    if trigger_count > 0:
        logger.info(f"[{project_id}] ✅ Detected {trigger_count} creator-voiced trigger commands.")
        for entry in trigger_log:
            logger.info(f"  {entry}")

    # ── STEP 2: Reference Behaviors from DB ──────────────────────────────────
    reference_behaviors = []
    if db:
        try:
            behavior_db = BehaviorDatabase(db)
            sample_keywords = ["concept", "explanation", "silence", "code", "typing"]
            reference_behaviors = behavior_db.retrieve_similar_behaviors(sample_keywords, limit=3)
        except Exception as e:
            logger.warning(f"Could not retrieve reference behaviors from DB: {e}")

    # ── STEP 3: Prepare Transcript Summary ───────────────────────────────────
    transcript_summary = []
    if isinstance(transcript_data, list):
        for seg in transcript_data[:40]:
            start = seg.get("start", 0.0)
            end = seg.get("end", 0.0)
            text = seg.get("text") or seg.get("word") or ""
            if text.strip():
                transcript_summary.append(f"[{start:.1f}s - {end:.1f}s]: {text.strip()}")

    transcript_text_block = "\n".join(transcript_summary[:30])

    # ── STEP 4: LLM Reasoning ────────────────────────────────────────────────
    system_prompt = (
        "You are an expert personal video editor AI. Your role is to reason over a multimodal representation "
        "of a raw video recording (transcript, audio silence, screen content, visual motion, creator style profile, "
        "and past reference behaviors) and output a structured list of precise edit decisions.\n\n"
        "Editing Principles:\n"
        "- Remove uninformative long silences (>2s) and empty screen idle periods.\n"
        "- Apply speed-ups (3x - 6x) to repetitive code typing or build compilation waiting.\n"
        "- Apply subtle zoom-ins (110%) when speaker introduces key concepts or key explanations.\n"
        "- Protect important educational explanations and speech segments.\n"
        "- NOTE: Creator-voiced trigger commands (fast forward, zoom in) have already been extracted separately. "
        "Do NOT duplicate those regions — focus on content NOT covered by trigger decisions.\n"
        "- ALWAYS provide a clear, human-readable 'reason' for every decision."
    )

    # List trigger-covered intervals so LLM can avoid duplicating them
    trigger_interval_text = ""
    if trigger_decisions:
        trigger_interval_text = "\n".join(
            f"  [{d['start_sec']:.1f}s - {d['end_sec']:.1f}s]: {d['action']} ({d['reason'][:60]})"
            for d in trigger_decisions
        )
    else:
        trigger_interval_text = "  (none detected)"

    user_prompt = f"""
PROJECT METADATA:
- Total Duration: {duration_sec}s
- Silence Windows Detected: {len(silence_windows)}
- Scene Changes Detected: {len(scene_changes)}

CREATOR STYLE PROFILE:
- Silence Removal Threshold: {style_profile.get('long_form', {}).get('min_silence_remove_seconds', 2.0) if isinstance(style_profile, dict) else 2.0}s
- Zoom Frequency Target: {style_profile.get('long_form', {}).get('zoom_frequency_target', 'medium') if isinstance(style_profile, dict) else 'medium'}
- Preserve Educational Content: True

CREATOR-VOICED TRIGGER DECISIONS (already resolved — do NOT overlap these):
{trigger_interval_text}

PAST CREATOR REFERENCE BEHAVIORS:
{reference_behaviors}

SAMPLE TRANSCRIPT TIMELINE:
{transcript_text_block}

SAMPLE SILENCE WINDOWS:
{silence_windows[:5]}

Generate a JSON object containing an array 'edit_decisions'. Each decision must be an object with:
- "start_sec": float
- "end_sec": float
- "action": string (one of: "keep", "remove", "speed_up", "zoom")
- "reason": string explaining WHY this decision matches the creator's style
- "params": object (e.g. {{"multiplier": 4.0}} for speed_up, {{"zoom_factor": 1.1}} for zoom)
- "confidence": float (0.0 to 1.0)
"""

    llm_client = LocalLLMClient(cache_dir=getattr(config, 'model_cache_dir', None) if config else None)
    
    llm_decisions = []
    try:
        reasoning_result = llm_client.generate_json_reasoning(user_prompt, system_prompt=system_prompt)
        llm_decisions = reasoning_result.get("edit_decisions", [])
        
        if not llm_decisions:
            logger.warning("Local LLM returned empty edit_decisions array. Using structured fallback.")
            llm_decisions = _generate_structured_fallback_decisions(duration_sec, silence_windows)

        logger.info(f"[{project_id}] LLM produced {len(llm_decisions)} raw decisions.")

    except Exception as e:
        logger.warning(f"Stage 4 Multimodal AI Reasoning fallback engaged: {str(e)}")
        llm_decisions = _generate_structured_fallback_decisions(duration_sec, silence_windows)

    # ── STEP 5: Merge trigger decisions (priority) + LLM decisions ───────────
    final_decisions = merge_trigger_decisions_with_llm(trigger_decisions, llm_decisions)

    logger.info(f"✅ AI Reasoning complete: {len(final_decisions)} total edit decisions "
                f"({len(trigger_decisions)} trigger + {len(llm_decisions)} LLM).")

    return {
        "project_id": project_id,
        "total_decisions": len(final_decisions),
        "edit_decisions": final_decisions,
        "trigger_count": trigger_count,
        "trigger_log": trigger_log,
        "multimodal_summary": {
            "duration_sec": duration_sec,
            "silence_count": len(silence_windows),
            "scene_count": len(scene_changes)
        }
    }


def _generate_structured_fallback_decisions(duration_sec: float, silence_windows: List[Dict[str, float]]) -> List[Dict[str, Any]]:
    """Generates structured decisions with explicit reasoning if LLM output requires normalization."""
    decisions = []
    
    for sil in silence_windows:
        if sil.get("duration_sec", 0.0) >= 2.0:
            decisions.append({
                "start_sec": sil.get("start_sec", 0.0),
                "end_sec": sil.get("end_sec", 0.0),
                "action": "remove",
                "reason": f"Removed uninformative silence of duration {sil.get('duration_sec', 0.0)}s",
                "params": {},
                "confidence": 0.95,
                "source": "fallback"
            })

    if not decisions:
        decisions.append({
            "start_sec": 0.0,
            "end_sec": duration_sec,
            "action": "keep",
            "reason": "Preserving core video tutorial content",
            "params": {},
            "confidence": 1.0,
            "source": "fallback"
        })

    return decisions
