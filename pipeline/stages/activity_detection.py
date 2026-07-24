import os
import cv2
import logging
import subprocess
from typing import Dict, Any, List
from pydub import AudioSegment
from pipeline.models import Project, ActivityWindow
from pipeline.firestore_client import update_progress
from pipeline.stages.transcription import extract_audio
from pipeline.utils.retry import StageFailed

logger = logging.getLogger("ai_editor")

def analyze_audio_activity(audio_path: str, chunk_duration_s: float = 0.5, silence_threshold_db: float = -40.0) -> List[bool]:
    """Analyzes audio dBFS in short chunks to determine if audio is active (speech/sound)."""
    logger.info(f"Analyzing audio activity from {audio_path}...")
    try:
        audio = AudioSegment.from_file(audio_path)
    except Exception as e:
        logger.error(f"Could not load audio file with PyDub: {e}")
        raise StageFailed(f"Audio loading failed in activity detection: {e}")
        
    chunk_ms = int(chunk_duration_s * 1000)
    audio_active_flags = []
    
    for start_ms in range(0, len(audio), chunk_ms):
        chunk = audio[start_ms:start_ms + chunk_ms]
        # Treat as active if dBFS is above threshold or if chunk is too short to measure
        is_active = (chunk.dBFS > silence_threshold_db) if chunk.dBFS != float('-inf') else False
        audio_active_flags.append(is_active)
        
    return audio_active_flags

def analyze_visual_activity(video_path: str, chunk_duration_s: float = 0.5) -> List[float]:
    """Measures visual motion activity by calculating frame differences at 0.5s intervals."""
    logger.info(f"Analyzing visual motion from {video_path}...")
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise StageFailed(f"Could not open video file {video_path} for visual analysis.")
        
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    if fps <= 0:
        fps = 30.0
        
    step = max(1, int(fps * chunk_duration_s))
    visual_scores = []
    
    prev_gray = None
    frame_idx = 0
    
    # Read frames continuously but process difference at step intervals to keep CPU load low
    while True:
        ret, frame = cap.read()
        if not ret:
            break
            
        if frame_idx % step == 0:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            # Downscale frame to speed up math significantly and save memory
            gray = cv2.resize(gray, (320, 180))
            
            if prev_gray is not None:
                diff = cv2.absdiff(prev_gray, gray)
                score = float(diff.mean() / 255.0)
                visual_scores.append(score)
            else:
                visual_scores.append(0.0)
            prev_gray = gray
            
        frame_idx += 1
        
    cap.release()
    return visual_scores

def activity_detection(project: Project, config: Any, validation_output: Dict[str, Any], db: Any) -> Dict[str, Any]:
    """Detects audio and visual activity in parallel or sequence, combining results into ActivityWindow list."""
    update_progress(db, project.id, 'activity_detection', 0.0, "Starting activity detection...")
    
    video_details = validation_output.get('video_details', [])
    if not video_details:
        raise StageFailed("No video details from validation stage.")
        
    chunk_dur = 0.5  # 0.5 second windows
    all_windows = []
    
    temp_dir = f"/tmp/ai_editor/{project.id}/activity"
    os.makedirs(temp_dir, exist_ok=True)
    
    total_videos = len(video_details)
    global_offset = 0.0
    
    for i, detail in enumerate(video_details):
        video_name = detail['name']
        local_video_path = detail['local_path']
        duration = detail['duration_seconds']
        
        update_progress(db, project.id, 'activity_detection', 10.0 + (i / total_videos) * 80.0, f"Analyzing activity in video {i+1} of {total_videos}: {video_name}...")
        
        # 1. Extract audio
        audio_path = os.path.join(temp_dir, f"audio_{i}.wav")
        extract_audio(local_video_path, audio_path)
        
        # 2. Analyze audio activity
        audio_flags = analyze_audio_activity(audio_path, chunk_duration_s=chunk_dur)
        
        # 3. Analyze visual activity
        visual_scores = analyze_visual_activity(local_video_path, chunk_duration_s=chunk_dur)
        
        # Cleanup audio
        if os.path.exists(audio_path):
            os.remove(audio_path)
            
        # Match length of visual and audio signals
        num_windows = min(len(audio_flags), len(visual_scores))
        
        for w in range(num_windows):
            w_start = global_offset + (w * chunk_dur)
            w_end = w_start + chunk_dur
            
            all_windows.append(ActivityWindow(
                start=w_start,
                end=w_end,
                audio_active=audio_flags[w],
                visual_score=visual_scores[w]
            ))
            
        # Add a placeholder window if duration is slightly longer than chunked signals
        global_offset += duration
        
    # Serialize to dictionary for checkpoint output
    windows_dict = [w.to_dict() for w in all_windows]
    output = {
        'windows': windows_dict
    }
    
    update_progress(db, project.id, 'activity_detection', 100.0, f"Activity detection complete. Created {len(all_windows)} activity windows.")
    return output
