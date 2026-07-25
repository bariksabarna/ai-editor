"""
Reference Comparator for AI Editor V2.
Compares a raw video against a final edited video to discover cut points, zooms, speedups, and pacing choices.
Converts observed differences into training behaviors for the Behavior Database.
"""

import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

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
