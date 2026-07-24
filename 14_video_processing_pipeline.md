# 14 — Video Processing Pipeline

**Document Type:** Video Processing Pipeline
**Version:** 1.0

---

## 1. Pipeline Overview

```
Input Videos (Drive)
       │
       ▼
┌─────────────────────────────────────────────────────────────────┐
│                    STAGE 1: Validation                           │
│  Check format · Check duration · Check Drive storage budget      │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    STAGE 2: Transcription                        │
│  Extract audio (FFmpeg) → Whisper → word-level timestamps        │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                 STAGE 3: Activity Detection                       │
│  PyDub (audio silence) + OpenCV (frame diff) → activity map      │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│               STAGE 4: Importance Detection                       │
│  Heuristics → LLM scoring → Composite score → Classification      │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                   STAGE 5: Cut Planning                           │
│  Map importance + activity → edit decisions (keep/remove/speed)   │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                   STAGE 6: Zoom Planning                          │
│  Transcript triggers + cursor + frame activity → zoom events      │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                STAGE 7: Shorts Detection                          │
│  Score importance windows for Short-worthiness → shorts plan      │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│               STAGE 8: Metadata Generation                        │
│  LLM → titles, description, hashtags, chapters, thumbnail prompt  │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    STAGE 9: Rendering                             │
│  FFmpeg → apply cuts, speed, zoom → edited_video.mp4             │
│  FFmpeg → render each Short → short_01.mp4, short_02.mp4 ...     │
│  FFmpeg → compressed preview → preview_720p.mp4                  │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                   STAGE 10: Packaging                             │
│  Build ZIP → Upload to Drive → Delete inputs → Send email         │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
                        COMPLETE
```

---

## 2. Stage 1 — Validation

**Duration estimate:** < 1 minute

```python
def run_validation(project: Project, config: Config) -> dict:
    SUPPORTED_FORMATS = ['.mp4', '.mkv', '.webm', '.avi', '.mov']
    MAX_DURATION_HOURS = 5
    
    total_duration = 0
    
    for path in project.video_drive_paths:
        # Download first 1MB header only to check format
        local_path = download_sample(path, bytes=1_000_000)
        
        ext = Path(local_path).suffix.lower()
        if ext not in SUPPORTED_FORMATS:
            raise ValidationError(f"Unsupported format: {ext}")
        
        duration = get_video_duration(local_path)
        if duration > MAX_DURATION_HOURS * 3600:
            raise ValidationError(f"Video too long: {duration/3600:.1f}h (max {MAX_DURATION_HOURS}h)")
        
        total_duration += duration
    
    # Check Drive storage budget
    available_gb = get_drive_free_space_gb()
    estimated_need_gb = (total_duration / 3600) * 4.0  # ~4GB/hour estimate
    
    if available_gb < estimated_need_gb + 2.0:  # 2GB safety margin
        raise ValidationError(
            f"Insufficient Drive storage. "
            f"Need ~{estimated_need_gb:.1f}GB, have {available_gb:.1f}GB free."
        )
    
    return {'total_duration_seconds': total_duration, 'video_count': len(project.video_drive_paths)}
```

---

## 3. Stage 2 — Transcription

**Duration estimate:** 30min–4h depending on video length and GPU availability

```python
def run_transcription(project: Project, config: Config) -> dict:
    # Select model based on available hardware
    if gpu_available():
        model_size = config.get('whisper_model_gpu', 'large-v3')
        logger.info(f"GPU detected — using Whisper {model_size}")
    else:
        model_size = config.get('whisper_model_cpu', 'medium')
        logger.info(f"CPU only — using Whisper {model_size}")
    
    model = whisper.load_model(model_size)
    all_segments = []
    time_offset = 0.0
    
    for video_path in project.video_drive_paths:
        local_video = download_from_drive(video_path)
        
        # Extract audio (mono, 16kHz — Whisper's preferred input)
        audio_path = f"/tmp/audio_{uuid4().hex}.wav"
        subprocess.run([
            'ffmpeg', '-i', local_video,
            '-ar', '16000', '-ac', '1',
            '-f', 'wav', audio_path, '-y'
        ], check=True, capture_output=True)
        
        result = model.transcribe(
            audio_path,
            word_timestamps=True,
            language='en',
            initial_prompt="Educational coding tutorial screen recording. Technical content.",
            verbose=False
        )
        
        for seg in result['segments']:
            words = seg.get('words', [])
            avg_confidence = sum(w.get('probability', 0.8) for w in words) / max(len(words), 1)
            
            all_segments.append({
                'start': round(seg['start'] + time_offset, 3),
                'end': round(seg['end'] + time_offset, 3),
                'text': seg['text'].strip(),
                'confidence': round(avg_confidence, 3),
                'words': [
                    {'word': w['word'], 'start': w['start'] + time_offset, 'end': w['end'] + time_offset}
                    for w in words
                ]
            })
        
        duration = get_video_duration(local_video)
        time_offset += duration
        
        # Cleanup local files
        os.remove(local_video)
        os.remove(audio_path)
    
    return {'segments': all_segments, 'total_duration': time_offset}
```

---

## 4. Stage 3 — Activity Detection

**Duration estimate:** 15–90 minutes (CPU bound, processes every Nth frame)

```python
def run_activity_detection(project: Project, transcript: dict, config: Config) -> dict:
    windows = []
    
    # Analyze each input video
    for video_path in project.video_drive_paths:
        local_video = download_from_drive(video_path)
        
        # Audio analysis — PyDub silence detection
        audio = AudioSegment.from_file(local_video)
        silence_ranges = detect_silence(
            audio,
            min_silence_len=300,          # 300ms minimum
            silence_thresh=audio.dBFS - 14  # adaptive threshold
        )
        speech_ranges = silence_to_speech_ranges(silence_ranges, len(audio))
        
        # Visual analysis — frame sampling (1 fps to reduce compute)
        cap = cv2.VideoCapture(local_video)
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_diffs = []
        cursor_positions = []
        prev_frame_gray = None
        frame_idx = 0
        sample_every_n = max(1, int(fps))  # 1 sample per second
        
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            
            if frame_idx % sample_every_n == 0:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                
                if prev_frame_gray is not None:
                    diff = cv2.absdiff(prev_frame_gray, gray)
                    score = float(diff.mean()) / 255.0
                    frame_diffs.append({
                        'timestamp': frame_idx / fps,
                        'score': score
                    })
                
                prev_frame_gray = gray
            
            frame_idx += 1
        
        cap.release()
        
        # Build activity windows (1-second buckets)
        duration = frame_idx / fps
        for t in range(int(duration)):
            audio_active = is_speech_at(speech_ranges, t, t + 1.0)
            visual_score = get_frame_diff_at(frame_diffs, t)
            
            windows.append({
                'start': t,
                'end': t + 1.0,
                'audio_active': audio_active,
                'visual_score': visual_score,
                'activity_level': compute_composite_activity(audio_active, visual_score)
            })
        
        os.remove(local_video)
    
    return {'windows': windows}
```

---

## 5. Stage 9 — Rendering Detail

**Duration estimate:** 2–8 hours (CPU) or 30–90 minutes (GPU)

The render stage is implemented as a two-pass process:

**Pass 1 — Segment Extraction**
Each kept segment is extracted as a separate temp file, with zoom applied if needed.

**Pass 2 — Concatenation**
All temp files are concatenated into the final video.

```python
# FFmpeg complex filter for a segment with zoom
def build_zoom_filter(zoom: ZoomEvent, segment_duration: float, fps: float) -> str:
    x, y, w, h = zoom.region
    z = zoom.zoom_level
    frames = int(segment_duration * fps)
    
    # Static zoom (no animation) — simpler and faster
    return (
        f"crop={w}:{h}:{x}:{y},"
        f"scale=1920:1050:flags=lanczos,"
        f"pad=1920:1050:(ow-iw)/2:(oh-ih)/2"
    )

# FFmpeg speed filter
def build_speed_filter(multiplier: float) -> str:
    # Video PTS scaling + audio tempo
    pts = 1.0 / multiplier
    return f"setpts={pts:.4f}*PTS", f"atempo={min(multiplier, 2.0):.2f}"
    # Note: atempo max is 2.0; for 4x use atempo=2.0,atempo=2.0
```

**Preview Render (720p)**
```bash
ffmpeg -i edited_video.mp4 \
  -vf "scale=1280:720:flags=lanczos" \
  -c:v libx264 -preset fast -crf 28 \
  -c:a aac -b:a 96k \
  preview_720p.mp4
```

---

## 6. Processing Time Estimates

| Video Duration | CPU (Colab, no GPU) | GPU (Colab T4) |
|---------------|---------------------|----------------|
| 30 minutes | 3–5 hours | 45–90 min |
| 1 hour | 5–8 hours | 1.5–3 hours |
| 2 hours | 8–14 hours | 3–5 hours |
| 5 hours | 20–36 hours* | 7–12 hours |

*5-hour videos on CPU-only Colab will require multiple Colab sessions due to the 12-hour session limit. The checkpoint system handles this, but the creator must re-open Colab after each session ends.

**Recommendation for long videos:** Batch into shorter recordings when possible (2-hour segments). This also makes individual video editing sessions more focused.

---

## 7. FFmpeg Command Library

Commonly used FFmpeg commands in the pipeline:

```bash
# Extract audio only
ffmpeg -i input.mp4 -ar 16000 -ac 1 -f wav audio.wav

# Extract segment
ffmpeg -ss 10.5 -to 25.3 -i input.mp4 -c copy segment.mp4

# Speed up video 4x
ffmpeg -i input.mp4 -filter_complex "[0:v]setpts=0.25*PTS[v];[0:a]atempo=2.0,atempo=2.0[a]" -map "[v]" -map "[a]" output.mp4

# Crop and scale (for Shorts)
ffmpeg -i input.mp4 -vf "crop=591:1050:664:0,scale=1080:1920:flags=lanczos" short.mp4

# Zoom (crop + scale back to original size)
ffmpeg -i input.mp4 -vf "crop=960:525:480:262,scale=1920:1050:flags=lanczos" zoomed.mp4

# Concatenate segments (from file list)
ffmpeg -f concat -safe 0 -i segments.txt -c copy output.mp4

# Compress to 720p preview
ffmpeg -i input.mp4 -vf "scale=1280:720" -c:v libx264 -crf 28 -preset fast preview.mp4
```

---

*Document complete. See 16_shorts_generation_system.md for Shorts-specific pipeline design.*
