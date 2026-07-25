"""
Stage 3: Audio Analysis Stage.
Extracts audio features across the timeline:
- RMS audio volume/energy per second
- Silence window detection
- Voice activity boundaries
"""

import os
import logging
import numpy as np
from typing import Dict, Any, List
from pydub import AudioSegment

logger = logging.getLogger(__name__)

def run_audio_analysis(project_id: str, audio_path: str, config: Any) -> Dict[str, Any]:
    """Analyzes audio waveform for voice energy and silence boundaries."""
    logger.info(f"[{project_id}] Running Stage 3: Audio Analysis on {audio_path}...")

    if not os.path.exists(audio_path):
        raise FileNotFoundError(f"Audio file not found for analysis: {audio_path}")

    audio = AudioSegment.from_file(audio_path)
    duration_sec = len(audio) / 1000.0

    # Sample 1-second chunks for RMS volume level
    chunk_ms = 1000
    timeline: List[Dict[str, Any]] = []
    silence_windows: List[Dict[str, float]] = []

    silence_thresh_db = -40.0  # dBFS silence threshold
    in_silence = False
    silence_start = 0.0

    for i in range(0, len(audio), chunk_ms):
        sec = round(i / 1000.0, 2)
        chunk = audio[i:i + chunk_ms]
        dbfs = chunk.dbfs

        is_silent = dbfs < silence_thresh_db or dbfs == float('-inf')
        
        timeline.append({
            "timestamp_sec": sec,
            "dbfs": round(dbfs, 2) if dbfs != float('-inf') else -90.0,
            "is_silent": is_silent,
            "speech_energy": round(max(0.0, 100.0 + (dbfs if dbfs != float('-inf') else -90.0)), 2)
        })

        if is_silent:
            if not in_silence:
                in_silence = True
                silence_start = sec
        else:
            if in_silence:
                in_silence = False
                silence_duration = sec - silence_start
                if silence_duration >= 1.0:
                    silence_windows.append({
                        "start_sec": silence_start,
                        "end_sec": sec,
                        "duration_sec": round(silence_duration, 2)
                    })

    if in_silence:
        silence_duration = duration_sec - silence_start
        if silence_duration >= 1.0:
            silence_windows.append({
                "start_sec": silence_start,
                "end_sec": round(duration_sec, 2),
                "duration_sec": round(silence_duration, 2)
            })

    logger.info(f"Audio analysis complete: {len(silence_windows)} silence windows detected.")

    return {
        "duration_seconds": round(duration_sec, 2),
        "silence_windows": silence_windows,
        "audio_timeline": timeline,
    }
