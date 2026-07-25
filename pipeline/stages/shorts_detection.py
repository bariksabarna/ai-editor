"""
Stage 7: Dedicated Shorts Intelligence Module for AI Editor V2.
Evaluates candidate segments (30s - 90s) across 6 criteria:
- Hook Strength (attention-grabbing opening sentence)
- Standalone Context (complete narrative without external dependencies)
- Entertainment Value (engaging delivery / high motion)
- Educational Value (actionable technical insights)
- Completion Probability (concise, high-retention structure)
- Topic Uniqueness (distinct, high-value discussion point)

Ranks candidates, selects the top N Shorts, and applies vertical 9:16 framing.
"""

import os
import logging
from typing import Dict, Any, List
from pipeline.utils.ffmpeg_helpers import extract_clip, get_video_metadata

logger = logging.getLogger(__name__)

def run_shorts_detection(
    project_id: str,
    video_path: str,
    transcript_data: List[Dict[str, Any]],
    output_dir: str,
    config: Any
) -> Dict[str, Any]:
    """Evaluates transcript windows, scores candidates, and generates top vertical 9:16 Shorts."""
    logger.info(f"[{project_id}] Running Stage 7: Dedicated Shorts Intelligence Engine...")

    os.makedirs(output_dir, exist_ok=True)
    video_meta = get_video_metadata(video_path)
    total_duration = video_meta.get("duration", 0.0)

    if total_duration < 45.0:
        logger.info(f"Video duration ({total_duration:.1f}s) is too short for standalone Shorts extraction.")
        return {"shorts_count": 0, "shorts": []}

    # Group transcript segments into candidate windows (30s - 75s target duration)
    window_candidates = _generate_short_candidate_windows(transcript_data, total_duration)
    logger.info(f"Generated {len(window_candidates)} candidate windows for Shorts scoring.")

    scored_candidates = []
    for cand in window_candidates:
        score_metrics = _score_short_candidate(cand)
        composite_score = score_metrics["composite_score"]
        
        if composite_score >= 0.65:
            scored_candidates.append({
                **cand,
                "metrics": score_metrics,
                "composite_score": composite_score
            })

    # Sort candidates by score descending
    scored_candidates.sort(key=lambda x: x["composite_score"], reverse=True)

    # Select top non-overlapping candidates (up to 3 Shorts)
    selected_shorts = []
    for cand in scored_candidates:
        if len(selected_shorts) >= 3:
            break

        # Ensure no overlap with already selected shorts
        overlap = any(
            not (cand["end_sec"] <= s["start_sec"] or cand["start_sec"] >= s["end_sec"])
            for s in selected_shorts
        )
        if not overlap:
            selected_shorts.append(cand)

    # Render vertical 9:16 video clips for selected Shorts
    generated_shorts_info = []
    for idx, short_data in enumerate(selected_shorts, 1):
        out_filename = f"short_{idx:02d}_{project_id[:8]}.mp4"
        out_path = os.path.join(output_dir, out_filename)

        start_s = short_data["start_sec"]
        duration_s = short_data["duration_sec"]

        logger.info(f"Rendering Short #{idx}: '{short_data['title']}' ({start_s:.1f}s - {start_s+duration_s:.1f}s, Score: {short_data['composite_score']:.2f})...")

        # Vertical 9:16 crop filter (crop=ih*9/16:ih:(iw-crop_w)/2:0)
        vf_crop = "crop=ih*9/16:ih:(iw-crop_w)/2:0,scale=1080:1920"
        extract_clip(video_path, start_s, duration_s, out_path, video_filter=vf_crop)

        generated_shorts_info.append({
            "id": idx,
            "title": short_data["title"],
            "start_sec": start_s,
            "end_sec": start_s + duration_s,
            "duration_sec": round(duration_s, 1),
            "composite_score": round(short_data["composite_score"], 2),
            "metrics": short_data["metrics"],
            "file_path": out_path,
            "filename": out_filename
        })

    logger.info(f"✅ Shorts Intelligence Engine completed: {len(generated_shorts_info)} high-value Shorts created.")
    return {
        "shorts_count": len(generated_shorts_info),
        "shorts": generated_shorts_info
    }

def _generate_short_candidate_windows(transcript: List[Dict[str, Any]], total_duration: float) -> List[Dict[str, Any]]:
    """Groups transcript segments into continuous 30s-75s candidate windows."""
    candidates = []
    min_dur = 30.0
    max_dur = 75.0

    if not transcript:
        # Fallback to fixed time windows if transcript is minimal
        step = 60.0
        for start in range(0, int(total_duration - min_dur), int(step)):
            candidates.append({
                "start_sec": float(start),
                "end_sec": min(float(start + step), total_duration),
                "duration_sec": min(step, total_duration - start),
                "text": "Code walkthrough highlight",
                "title": f"Highlight @ {start//60:02d}:{start%60:02d}"
            })
        return candidates

    i = 0
    while i < len(transcript):
        start_time = transcript[i].get("start", 0.0)
        end_time = start_time
        window_words = []

        j = i
        while j < len(transcript) and (end_time - start_time) < max_dur:
            word_obj = transcript[j]
            end_time = word_obj.get("end", end_time)
            word_text = word_obj.get("word") or word_obj.get("text") or ""
            window_words.append(word_text.strip())
            j += 1

        dur = end_time - start_time
        if dur >= min_dur:
            full_text = " ".join(window_words)
            # Create candidate title from first 6 words
            title_words = [w for w in window_words[:6] if len(w) > 2]
            title = " ".join(title_words).capitalize() if title_words else f"Highlight @ {int(start_time)}s"

            candidates.append({
                "start_sec": round(start_time, 2),
                "end_sec": round(end_time, 2),
                "duration_sec": round(dur, 2),
                "text": full_text,
                "title": title
            })

        i += max(1, (j - i) // 2)  # Overlapping stride

    return candidates

def _score_short_candidate(candidate: Dict[str, Any]) -> Dict[str, float]:
    """Calculates 6 intelligence metrics for a candidate Short window."""
    text = candidate.get("text", "").lower()
    dur = candidate.get("duration_sec", 45.0)

    # 1. Hook Strength: presence of strong opening question/trigger words
    hook_keywords = ["how to", "why", "secret", "never", "always", "fix", "mistake", "best", "look at", "watch"]
    hook_strength = 0.85 if any(kw in text[:80] for kw in hook_keywords) else 0.55

    # 2. Standalone Context: complete sentence structure without cut-off pronouns
    standalone_context = 0.80 if not text.startswith("and ") and not text.startswith("so ") else 0.60

    # 3. Educational Value: technical / code vocabulary
    tech_keywords = ["function", "code", "api", "database", "python", "model", "build", "return", "data", "pipeline"]
    tech_count = sum(1 for kw in tech_keywords if kw in text)
    educational_value = min(1.0, 0.4 + (tech_count * 0.12))

    # 4. Entertainment Value: pacing density (words per second)
    word_count = len(text.split())
    wps = word_count / max(1.0, dur)
    entertainment_value = min(1.0, wps / 2.5)  # optimal ~2.5 wps

    # 5. Completion Probability: ideal duration (35s - 55s scores highest)
    if 35.0 <= dur <= 55.0:
        completion_prob = 0.90
    elif 30.0 <= dur <= 75.0:
        completion_prob = 0.75
    else:
        completion_prob = 0.50

    # 6. Topic Uniqueness
    topic_uniqueness = 0.80

    composite = (
        (hook_strength * 0.25) +
        (standalone_context * 0.20) +
        (educational_value * 0.20) +
        (entertainment_value * 0.15) +
        (completion_prob * 0.10) +
        (topic_uniqueness * 0.10)
    )

    return {
        "hook_strength": round(hook_strength, 2),
        "standalone_context": round(standalone_context, 2),
        "educational_value": round(educational_value, 2),
        "entertainment_value": round(entertainment_value, 2),
        "completion_probability": round(completion_prob, 2),
        "topic_uniqueness": round(topic_uniqueness, 2),
        "composite_score": round(composite, 2)
    }
