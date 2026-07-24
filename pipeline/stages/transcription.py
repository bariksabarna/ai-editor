import os
import subprocess
import gc
import logging
from typing import Dict, Any, List
import torch
from pipeline.models import Project, Segment
from pipeline.firestore_client import update_progress
from pipeline.utils.retry import StageFailed

logger = logging.getLogger("ai_editor")

def extract_audio(video_path: str, audio_path: str) -> None:
    """Extracts audio from video to a 16kHz mono WAV file for Whisper processing."""
    logger.info(f"Extracting audio from {video_path} to {audio_path}")
    cmd = [
        'ffmpeg', '-y', '-i', video_path,
        '-vn', '-acodec', 'pcm_s16le',
        '-ar', '16000', '-ac', '1',
        audio_path
    ]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode != 0:
        error_msg = result.stderr.decode()
        logger.error(f"FFmpeg audio extraction failed: {error_msg}")
        raise StageFailed(f"Failed to extract audio from video: {error_msg}")

def load_whisper_model(model_name: str, device: str) -> Any:
    """Loads a whisper model, with OOM handling and fallback."""
    import whisper
    try:
        logger.info(f"Loading Whisper model '{model_name}' on {device}...")
        return whisper.load_model(model_name, device=device)
    except Exception as e:
        logger.warning(f"Failed to load Whisper model '{model_name}' on {device}: {e}")
        if device == 'cuda':
            logger.info("Clearing CUDA cache and attempting fallback to 'small' model...")
            torch.cuda.empty_cache()
            gc.collect()
            try:
                return whisper.load_model('small', device='cuda')
            except Exception as e_fallback:
                logger.error(f"Fallback model failed: {e_fallback}")
                raise StageFailed(f"Could not load fallback model: {e_fallback}")
        else:
            logger.info("Attempting fallback to 'base' model on CPU...")
            try:
                return whisper.load_model('base', device='cpu')
            except Exception as e_fallback:
                logger.error(f"CPU fallback model failed: {e_fallback}")
                raise StageFailed(f"Could not load fallback CPU model: {e_fallback}")

def transcription(project: Project, config: Any, validation_output: Dict[str, Any], db: Any) -> Dict[str, Any]:
    """Transcribes all input videos, handling multi-video offsets and model caching."""
    update_progress(db, project.id, 'transcription', 0.0, "Starting transcription...")
    
    video_details = validation_output.get('video_details', [])
    if not video_details:
        raise StageFailed("No video details from validation stage.")
        
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    model_name = getattr(config, 'whisper_model_gpu', 'large-v3') if device == 'cuda' else getattr(config, 'whisper_model_cpu', 'medium')
    
    # Load Whisper model
    model = load_whisper_model(model_name, device)
    
    all_segments = []
    current_offset = 0.0
    
    temp_dir = f"/tmp/ai_editor/{project.id}/audio"
    os.makedirs(temp_dir, exist_ok=True)
    
    for i, detail in enumerate(video_details):
        video_name = detail['name']
        local_video_path = detail['local_path']
        duration = detail['duration_seconds']
        
        update_progress(db, project.id, 'transcription', 10.0 + (i / len(video_details)) * 80.0, f"Transcribing video {i+1} of {len(video_details)}: {video_name}...")
        
        # Extract audio
        audio_path = os.path.join(temp_dir, f"audio_{i}.wav")
        extract_audio(local_video_path, audio_path)
        
        # Transcribe
        logger.info(f"Transcribing {audio_path}...")
        try:
            result = model.transcribe(audio_path)
        except Exception as e:
            # Handle possible PyTorch GPU OOM during transcription
            if device == 'cuda' and "out of memory" in str(e).lower():
                logger.warning("CUDA OOM during transcription. Retrying with small model on CPU...")
                torch.cuda.empty_cache()
                gc.collect()
                # load small model on cpu
                import whisper
                cpu_model = whisper.load_model('small', device='cpu')
                result = cpu_model.transcribe(audio_path)
            else:
                raise StageFailed(f"Whisper transcription failed: {e}")
                
        # Parse segments
        for seg in result.get('segments', []):
            confidence = 1.0 - seg.get('no_speech_prob', 0.0)
            text = seg.get('text', '').strip()
            
            # Map segment
            all_segments.append(Segment(
                start=seg['start'] + current_offset,
                end=seg['end'] + current_offset,
                text=text,
                confidence=confidence
            ))
            
        current_offset += duration
        # Cleanup audio temp file
        if os.path.exists(audio_path):
            os.remove(audio_path)
            
    # Serialize segments for checkpoint output
    segments_dict = [s.to_dict() for s in all_segments]
    output = {
        'segments': segments_dict,
        'total_duration': current_offset
    }
    
    update_progress(db, project.id, 'transcription', 100.0, f"Transcription complete. Transcribed {len(all_segments)} segments.")
    return output
