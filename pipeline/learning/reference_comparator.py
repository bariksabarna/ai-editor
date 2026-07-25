"""
Reference Comparator for AI Editor V2.
Compares a raw video against a final edited video to discover cut points, zooms, speedups, and pacing choices.
Converts observed differences into training behaviors for the Behavior Database and calibrates style profile.
"""

import argparse
import os
import json
import logging
import datetime
from datetime import timezone
from typing import List, Dict, Any, Optional

import firebase_admin
from firebase_admin import credentials, firestore

from pipeline.config import load_config
from pipeline.learning.behavior_db import BehaviorDatabase
from pipeline.stages.transcription import transcription
from pipeline.learning.style_updater import PARAM_BOUNDS, get_nested_val, set_nested_val

logger = logging.getLogger("ai_editor")

def compare_raw_and_edited_video(
    raw_transcript: List[Dict[str, Any]],
    edited_transcript: List[Dict[str, Any]],
    raw_duration: float,
    edited_duration: float
) -> List[Dict[str, Any]]:
    """Discovers creator editing behaviors by comparing raw transcript vs edited transcript."""
    logger.info(f"Comparing raw video ({raw_duration}s) against edited video ({edited_duration}s)...")

    edited_words = set((w.get("word") or "").lower().strip() for w in edited_transcript)
    observed_behaviors: List[Dict[str, Any]] = []

    # Detect removed segments
    removed_segments = []
    current_removed = None

    for seg in raw_transcript:
        word_text = (seg.get("word") or "").lower().strip()
        is_kept = word_text in edited_words

        if not is_kept:
            if current_removed is None:
                current_removed = {"start": seg.get("start"), "end": seg.get("end"), "text": [word_text]}
            else:
                current_removed["end"] = seg.get("end")
                current_removed["text"].append(word_text)
        else:
            if current_removed is not None:
                removed_segments.append(current_removed)
                current_removed = None

    if current_removed is not None:
        removed_segments.append(current_removed)

    for seg in removed_segments:
        text_str = " ".join(seg["text"])
        duration = round(seg["end"] - seg["start"], 2)
        
        if duration >= 1.5:
            observed_behaviors.append({
                "situation": f"Raw video segment of duration {duration}s containing text: '{text_str[:50]}...'",
                "action": "Creator removed this segment during manual edit",
                "context": {
                    "start_sec": seg["start"],
                    "end_sec": seg["end"],
                    "duration_sec": duration,
                    "removed_text": text_str
                }
            })

    logger.info(f"Reference comparison complete: Discovered {len(observed_behaviors)} editing behaviors.")
    return observed_behaviors

def initialize_firestore(service_account_path: Optional[str] = None) -> Any:
    """Initializes and returns Firestore db client checking multiple certificate locations."""
    if firebase_admin._apps:
        return firestore.client()

    paths_to_check = []
    if service_account_path:
        paths_to_check.append(service_account_path)
    
    # Common default paths
    paths_to_check.extend([
        "firebase-service-account.json",
        "../firebase-service-account.json",
        "/content/drive/MyDrive/ai_editor/firebase-service-account.json",
        "/home/sabarna/ai editor/firebase-service-account.json",
        "ai_editor/firebase-service-account.json"
    ])

    for p in paths_to_check:
        if os.path.exists(p):
            logger.info(f"Initializing Firebase with certificate found at: {p}")
            cred = credentials.Certificate(p)
            firebase_admin.initialize_app(cred)
            return firestore.client()

    logger.warning("Could not find firebase service account certificate file. Initializing in default environment.")
    firebase_admin.initialize_app()
    return firestore.client()

def calibrate_profile_from_comparison(
    db: Any,
    raw_duration: float,
    edited_duration: float,
    behaviors: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """Auto-calibrates style profile parameters based on manual editing results."""
    logger.info("Auto-calibrating creator style profile from reference video comparison...")

    # Load current style profile
    profile_ref = db.collection('style_profile').document('current')
    profile_snap = profile_ref.get()
    
    if profile_snap.exists:
        profile_dict = profile_snap.to_dict()
    else:
        # Fallback default
        from pipeline.models import StyleProfile
        profile_dict = StyleProfile().to_dict()

    applied_changes = {}

    # Calibrate silence threshold based on removed durations
    removed_durations = [b["context"]["duration_sec"] for b in behaviors if "duration_sec" in b.get("context", {})]
    if removed_durations:
        # Set the min silence removal to be slightly below the minimum segment duration that the user manually removed
        min_manually_removed = min(removed_durations)
        new_silence_remove = max(0.5, min(10.0, round(min_manually_removed - 0.2, 2)))
        old_silence_remove = get_nested_val(profile_dict, "long_form.min_silence_remove_seconds") or 2.0
        
        if old_silence_remove != new_silence_remove:
            set_nested_val(profile_dict, "long_form.min_silence_remove_seconds", new_silence_remove)
            applied_changes["long_form.min_silence_remove_seconds"] = {
                "old": old_silence_remove,
                "new": new_silence_remove,
                "reason": f"Discovered manual cuts at {min_manually_removed:.2f}s in raw comparison."
            }

    # Calibrate average segment duration (pacing)
    # Estimate keep ratio to adjust preferred avg segment duration
    if raw_duration > 0:
        keep_ratio = edited_duration / raw_duration
        old_avg_seg = get_nested_val(profile_dict, "long_form.preferred_avg_segment_duration_s") or 8.5
        # If user cut a lot, they prefer faster pacing (shorter segments)
        new_avg_seg = max(2.0, min(60.0, round(old_avg_seg * (0.5 + 0.5 * keep_ratio), 2)))
        
        if old_avg_seg != new_avg_seg:
            set_nested_val(profile_dict, "long_form.preferred_avg_segment_duration_s", new_avg_seg)
            applied_changes["long_form.preferred_avg_segment_duration_s"] = {
                "old": old_avg_seg,
                "new": new_avg_seg,
                "reason": f"Adapted pacing to manual edit keep ratio of {keep_ratio:.2f}."
            }

    if applied_changes:
        # Enforce limits and save
        if 'long_form' in profile_dict:
            profile_dict['long_form']['preserve_uncertain_content'] = True
            val = profile_dict['long_form'].get('importance_keep_threshold', 0.3)
            if val > 0.5:
                profile_dict['long_form']['importance_keep_threshold'] = 0.5

        # Log history
        history_entry = {
            "timestamp": datetime.datetime.now(timezone.utc).isoformat(),
            "trigger": "reference_comparison",
            "changes": applied_changes,
            "raw_duration": raw_duration,
            "edited_duration": edited_duration
        }
        
        if 'learning_history' not in profile_dict:
            profile_dict['learning_history'] = {"adjustments": []}
        profile_dict['learning_history']['adjustments'].append(history_entry)

        profile_dict['projects_processed'] = profile_dict.get('projects_processed', 0) + 1
        profile_dict['last_updated'] = datetime.datetime.now(timezone.utc).isoformat()

        # Save to both target locations
        db.collection('style_profile').document('current').set(profile_dict)
        db.collection('style_profiles').document('default').set(profile_dict)

        # Log to style_profile_history collection
        db.collection('style_profile_history').document().set(history_entry)
        
        logger.info(f"✅ Calibrated Style Profile: {applied_changes}")
    else:
        logger.info("No style profile parameter updates required.")

    return applied_changes

def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    
    parser = argparse.ArgumentParser(description="AI Editor V2 Reference Comparator & Training Workflow")
    parser.add_argument("--raw", help="Path to raw video recording file")
    parser.add_argument("--edited", help="Path to creator's manually edited final video file")
    parser.add_argument("--raw-json", help="Path to pre-extracted raw transcript JSON file")
    parser.add_argument("--edited-json", help="Path to pre-extracted edited transcript JSON file")
    parser.add_argument("--config", default="config.json", help="Path to pipeline config.json file")
    parser.add_argument("--service-account", help="Path to firebase-service-account.json")
    parser.add_argument("--creator-id", default="default_creator", help="Creator identifier for behavior logging")
    
    args = parser.parse_args()

    # Load configuration
    cfg = None
    if os.path.exists(args.config):
        cfg = load_config(args.config)
        logger.info("Pipeline config loaded successfully.")

    # Initialize Firestore
    db = initialize_firestore(args.service_account)
    behavior_db = BehaviorDatabase(db)

    # 1. Obtain Transcripts
    raw_transcript = []
    edited_transcript = []
    raw_duration = 0.0
    edited_duration = 0.0

    # Load Raw Transcript
    if args.raw_json and os.path.exists(args.raw_json):
        logger.info(f"Loading raw transcript from JSON: {args.raw_json}")
        with open(args.raw_json, "r") as f:
            data = json.load(f)
            raw_transcript = data.get("segments", [])
            raw_duration = data.get("total_duration", 0.0)
    elif args.raw and os.path.exists(args.raw):
        logger.info(f"Transcribing raw video: {args.raw}")
        raw_res = transcription("training_raw", args.raw, cfg, None)
        raw_transcript = raw_res.get("segments", [])
        raw_duration = raw_res.get("total_duration", 0.0)
    else:
        logger.error("Must provide either --raw or --raw-json pointing to a valid file.")
        return

    # Load Edited Transcript
    if args.edited_json and os.path.exists(args.edited_json):
        logger.info(f"Loading edited transcript from JSON: {args.edited_json}")
        with open(args.edited_json, "r") as f:
            data = json.load(f)
            edited_transcript = data.get("segments", [])
            edited_duration = data.get("total_duration", 0.0)
    elif args.edited and os.path.exists(args.edited):
        logger.info(f"Transcribing edited video: {args.edited}")
        edited_res = transcription("training_edited", args.edited, cfg, None)
        edited_transcript = edited_res.get("segments", [])
        edited_duration = edited_res.get("total_duration", 0.0)
    else:
        logger.error("Must provide either --edited or --edited-json pointing to a valid file.")
        return

    # If duration was not captured by transcript, compute from segments
    if raw_duration <= 0 and raw_transcript:
        raw_duration = max(s.get("end", 0.0) for s in raw_transcript)
    if edited_duration <= 0 and edited_transcript:
        edited_duration = max(s.get("end", 0.0) for s in edited_transcript)

    # 2. Run Comparison
    observed_behaviors = compare_raw_and_edited_video(
        raw_transcript=raw_transcript,
        edited_transcript=edited_transcript,
        raw_duration=raw_duration,
        edited_duration=edited_duration
    )

    # 3. Store Behaviors to Database
    logger.info(f"Storing {len(observed_behaviors)} discovered editing behaviors to database...")
    for behavior in observed_behaviors:
        behavior_db.record_behavior(
            situation=behavior["situation"],
            action=behavior["action"],
            context=behavior["context"],
            creator_id=args.creator_id
        )

    # 4. Calibrate Style Profile parameters
    calibrate_profile_from_comparison(db, raw_duration, edited_duration, observed_behaviors)
    logger.info("🎉 Automated Reference Training workflow complete!")

if __name__ == "__main__":
    main()
