# 06 — Low-Level Design (LLD)

**Document Type:** Low-Level Design
**Version:** 1.0

---

## 1. Colab Worker — Detailed Design

### 1.1 Startup Sequence (every session)

```python
# Cell 1: Installation
!pip install -q openai-whisper google-auth google-api-python-client \
    firebase-admin groq pydub opencv-python-headless ffmpeg-python

# Cell 2: Authentication
from google.colab import drive, auth
auth.authenticate_user()
drive.mount('/content/drive')

import firebase_admin
from firebase_admin import credentials, firestore
# Load credentials from Colab Secrets
cred = credentials.Certificate(json.loads(os.environ['FIREBASE_KEY']))
firebase_admin.initialize_app(cred)
db = firestore.client()

# Cell 3: Config
config = load_config('/content/drive/MyDrive/ai_editor/config.json')

# Cell 4: Resume or Poll
project = get_active_project(db)
if project:
    resume_pipeline(project, db, config)
else:
    start_polling_loop(db, config)
```

### 1.2 Project Data Model (Python)

```python
@dataclass
class Project:
    id: str
    status: str  # pending | processing | paused | completed | failed
    stage: str
    progress: float
    video_paths: List[str]  # Drive paths
    checkpoint_stages: List[str]  # completed stage names
    retry_counts: Dict[str, int]  # stage_name -> retry count
    created_at: datetime
    error: Optional[str]

@dataclass
class Segment:
    start: float  # seconds
    end: float
    text: str
    confidence: float
    importance_score: float
    action: str  # must_keep | should_keep | neutral | can_compress | can_remove
    reason: str

@dataclass
class EditDecision:
    start: float
    end: float
    operation: str  # keep | remove | speed_up | zoom
    params: dict  # {multiplier: 4.0} or {region: [x,y,w,h], zoom: 1.5}
    reason: str
```

---

## 2. Stage Implementations

### 2.1 Transcription Stage

```python
def run_transcription(project: Project, config: Config) -> dict:
    """
    Downloads all input videos, extracts audio, runs Whisper.
    Returns: {segments: List[Segment], duration_seconds: float}
    """
    model_size = "large-v3" if gpu_available() else "medium"
    model = whisper.load_model(model_size)
    
    all_segments = []
    total_offset = 0.0
    
    for video_path in project.video_paths:
        local_path = download_from_drive(video_path)
        audio_path = extract_audio(local_path)  # ffmpeg -i video -q:a 0 -map a audio.wav
        
        result = model.transcribe(
            audio_path,
            word_timestamps=True,
            language="en",
            verbose=False
        )
        
        # Normalize timestamps (offset for multi-video projects)
        for seg in result['segments']:
            all_segments.append(Segment(
                start=seg['start'] + total_offset,
                end=seg['end'] + total_offset,
                text=seg['text'],
                confidence=avg([w['probability'] for w in seg.get('words', [])]),
                importance_score=0.0,  # filled in next stage
                action='neutral',
                reason=''
            ))
        
        total_offset += get_video_duration(local_path)
    
    return {'segments': all_segments, 'total_duration': total_offset}
```

---

### 2.2 Activity Detection

```python
def run_activity_detection(video_path: str) -> List[ActivityWindow]:
    """
    Returns time windows with activity level (0.0-1.0).
    Combines audio energy and frame difference signals.
    """
    # Audio silence detection (PyDub)
    audio = AudioSegment.from_file(video_path)
    silent_ranges = detect_silence(
        audio,
        min_silence_len=500,  # 500ms minimum
        silence_thresh=audio.dBFS - 16
    )
    
    # Frame difference (OpenCV)
    cap = cv2.VideoCapture(video_path)
    frame_activity = []
    prev_frame = None
    fps = cap.get(cv2.CAP_PROP_FPS)
    sample_interval = int(fps)  # analyze 1 frame per second
    
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        if prev_frame is not None:
            diff = cv2.absdiff(prev_frame, frame)
            activity_score = diff.mean() / 255.0
            frame_activity.append(activity_score)
        prev_frame = frame
    
    # Combine signals into ActivityWindow list
    return build_activity_windows(silent_ranges, frame_activity, fps)
```

---

### 2.3 Importance Detection

```python
IMPORTANCE_SYSTEM_PROMPT = """
You are analyzing the transcript of an educational screen-recording video for a YouTube channel.
Your job is to assign an importance score (0.0 to 1.0) to each transcript segment.

Educational content = HIGH importance (0.7-1.0):
- Explaining a concept for the first time
- Demonstrating how something works
- Key insights, aha moments, mistakes with lessons
- Project updates with educational value
- "Important" language: "the key thing", "notice that", "this is why", "remember this"

Dead time = LOW importance (0.0-0.3):
- Silence only (no text)
- "Um", "uh", filler words only
- Off-topic tangents
- Repeated or already-explained content

When uncertain: return 0.5 (the system will default to KEEP for scores 0.3-0.7)

Return ONLY a JSON array: [{start, end, score, reason}]
Do not include any other text.
"""

def run_importance_detection(
    segments: List[Segment],
    activity_windows: List[ActivityWindow],
    style_profile: StyleProfile,
    config: Config
) -> List[Segment]:
    
    # Step 1: Fast heuristic pass (no API needed)
    for seg in segments:
        if seg.end - seg.start < 0.2:  # too short
            seg.importance_score = 0.1
        elif len(seg.text.strip()) == 0:  # no speech
            audio_activity = get_activity_at(activity_windows, seg.start, seg.end)
            visual_activity = get_visual_at(activity_windows, seg.start, seg.end)
            if audio_activity < 0.05 and visual_activity < 0.05:
                seg.importance_score = 0.05  # true silence+idle
            else:
                seg.importance_score = 0.4  # silent but active
        else:
            seg.importance_score = 0.5  # default to uncertain (will be LLM-scored)
    
    # Step 2: LLM pass (batch to minimize API calls)
    uncertain_segments = [s for s in segments if 0.3 <= s.importance_score <= 0.7]
    
    # Batch into groups of ~50 segments per API call
    batches = chunk_list(uncertain_segments, 50)
    for batch in batches:
        scores = call_llm_importance(batch, style_profile, config)
        for seg, score_data in zip(batch, scores):
            seg.importance_score = score_data['score']
            seg.reason = score_data['reason']
    
    # Step 3: Final classification
    for seg in segments:
        seg.action = classify_action(
            seg.importance_score,
            activity_windows,
            style_profile
        )
    
    return segments

def classify_action(score: float, activity, profile: StyleProfile) -> str:
    if score >= 0.7:
        return 'must_keep'
    elif score >= 0.5:
        return 'should_keep'
    elif score >= 0.3:
        return 'should_keep'  # ALWAYS KEEP WHEN UNCERTAIN
    elif score >= 0.15:
        return 'can_compress'
    else:
        return 'can_remove'
```

---

### 2.4 Cut Plan Generation

```python
def build_cut_plan(
    segments: List[Segment],
    activity_windows: List[ActivityWindow],
    style_profile: StyleProfile
) -> List[EditDecision]:
    
    decisions = []
    
    for seg in segments:
        if seg.action in ('must_keep', 'should_keep'):
            decisions.append(EditDecision(
                start=seg.start, end=seg.end,
                operation='keep',
                params={},
                reason=f"Kept: {seg.reason or 'educational content preserved'}"
            ))
        
        elif seg.action == 'can_compress':
            # Determine speed multiplier based on context
            activity = get_activity_at(activity_windows, seg.start, seg.end)
            if is_loading_screen(activity):
                multiplier = 6.0
                reason = "Sped up: loading/compilation screen"
            elif is_repetitive_action(seg, activity):
                multiplier = 3.0
                reason = "Sped up: repetitive action"
            else:
                multiplier = 2.0
                reason = "Sped up: low-importance segment"
            
            decisions.append(EditDecision(
                start=seg.start, end=seg.end,
                operation='speed_up',
                params={'multiplier': multiplier},
                reason=reason
            ))
        
        elif seg.action == 'can_remove':
            decisions.append(EditDecision(
                start=seg.start, end=seg.end,
                operation='remove',
                params={},
                reason=f"Removed: silence={not has_speech(seg)}, "
                       f"activity={get_activity_at(activity_windows, seg.start, seg.end):.2f}, "
                       f"score={seg.importance_score:.2f}"
            ))
    
    return merge_adjacent_decisions(decisions)
```

---

### 2.5 Zoom Plan Generation

```python
def build_zoom_plan(
    video_path: str,
    transcript: List[Segment],
    cut_plan: List[EditDecision]
) -> List[ZoomEvent]:
    
    zoom_events = []
    
    # Method 1: Transcript trigger phrases
    ZOOM_TRIGGERS = [
        "look at this", "notice that", "here", "right here",
        "this line", "this code", "this part", "focus on",
        "important", "key thing", "watch this"
    ]
    
    for seg in transcript:
        if any(trigger in seg.text.lower() for trigger in ZOOM_TRIGGERS):
            if seg.action in ('must_keep', 'should_keep'):
                cursor_pos = get_cursor_at(video_path, seg.start)
                region = cursor_to_zoom_region(cursor_pos)
                zoom_events.append(ZoomEvent(
                    start=seg.start,
                    end=seg.end,
                    region=region,
                    zoom_level=1.8,
                    reason=f"Transcript trigger: '{find_trigger(seg.text)}'"
                ))
    
    # Method 2: Frame activity cluster (new code appearing)
    activity_clusters = find_activity_clusters(video_path)
    for cluster in activity_clusters:
        if is_in_kept_segment(cluster.start, cut_plan):
            region = activity_to_region(cluster)
            zoom_events.append(ZoomEvent(
                start=cluster.start,
                end=cluster.end,
                region=region,
                zoom_level=1.5,
                reason="New code/content detected on screen"
            ))
    
    return deduplicate_zoom_events(zoom_events)
```

---

### 2.6 FFmpeg Render Pipeline

```python
def render_final_video(
    input_videos: List[str],
    cut_plan: List[EditDecision],
    zoom_plan: List[ZoomEvent],
    output_path: str,
    config: Config
) -> None:
    """
    Builds a complex FFmpeg filter graph from cut plan + zoom plan.
    Uses segment-by-segment approach for reliability.
    """
    segments_to_keep = []
    temp_files = []
    
    for i, decision in enumerate(cut_plan):
        if decision.operation == 'remove':
            continue
        
        temp_out = f"/tmp/seg_{i:04d}.mp4"
        
        if decision.operation == 'keep':
            # Direct copy with possible zoom filter
            zoom = find_zoom_for_segment(decision, zoom_plan)
            if zoom:
                apply_zoom_and_extract(
                    input_path, decision.start, decision.end,
                    zoom, temp_out
                )
            else:
                extract_segment(input_path, decision.start, decision.end, temp_out)
        
        elif decision.operation == 'speed_up':
            extract_and_speedup(
                input_path, decision.start, decision.end,
                decision.params['multiplier'], temp_out
            )
        
        temp_files.append(temp_out)
    
    # Concatenate all segments
    concat_videos(temp_files, output_path)
    cleanup_temp_files(temp_files)

def apply_zoom_and_extract(input, start, end, zoom: ZoomEvent, output):
    x, y, w, h = zoom.region
    scale = zoom.zoom_level
    
    # FFmpeg zoompan filter for smooth zoom animation
    ffmpeg_cmd = [
        'ffmpeg', '-ss', str(start), '-to', str(end),
        '-i', input,
        '-vf', f"zoompan=z={scale}:x={x}:y={y}:d={int((end-start)*25)}:s=1920x1050",
        '-c:v', 'libx264', '-preset', 'fast', output
    ]
    subprocess.run(ffmpeg_cmd, check=True)
```

---

## 3. Shorts Cropping — 9:16 from Landscape

This is the most complex rendering challenge. Source: 1920×1050. Target: 9:16 (1080×1920 at full quality, but source height is only 1050px so output is 591×1050 cropped, then scaled to 1080×1920).

```python
def determine_crop_region(
    video_path: str,
    start: float,
    end: float,
    transcript_segment: Segment
) -> CropRegion:
    """
    Determines the best vertical crop region for a Short.
    Strategy:
    1. Find the center of activity in this time window
    2. Center the 9:16 crop around that region
    3. Ensure crop stays within frame bounds
    """
    
    # Find activity centroid in this window
    activity_heatmap = compute_activity_heatmap(video_path, start, end)
    cx, cy = find_centroid(activity_heatmap)
    
    # For 9:16 from 1920×1050:
    # Crop width = 1050 * (9/16) ≈ 591px
    crop_w = int(1050 * 9 / 16)  # = 591
    crop_h = 1050
    
    # Center crop on activity centroid (clamp to bounds)
    crop_x = max(0, min(1920 - crop_w, cx - crop_w // 2))
    crop_y = 0  # Always take full height
    
    # Scale 591×1050 → 1080×1920 (upscale ~1.83x)
    return CropRegion(x=crop_x, y=crop_y, w=crop_w, h=crop_h,
                      output_w=1080, output_h=1920)

def render_short(input_path, short: ShortPlan, output_path: str):
    region = determine_crop_region(input_path, short.start, short.end, short.segment)
    
    cmd = [
        'ffmpeg', '-ss', str(short.start), '-to', str(short.end),
        '-i', input_path,
        '-vf', (
            f"crop={region.w}:{region.h}:{region.x}:{region.y},"
            f"scale={region.output_w}:{region.output_h}:flags=lanczos"
        ),
        '-c:v', 'libx264', '-preset', 'fast',
        '-c:a', 'aac', '-b:a', '128k',
        output_path
    ]
    subprocess.run(cmd, check=True)
```

**Known limitation:** Upscaling from 591×1050 to 1080×1920 introduces quality loss (~1.83x upscale). This is unavoidable when creating vertical Shorts from landscape screen recordings. The quality is acceptable for YouTube Shorts but not broadcast quality. Alternative: output at native 591×1050 with black bars — less quality loss but non-standard resolution.

---

## 4. Firestore Write Patterns

```python
def update_progress(db, project_id: str, stage: str, pct: float, message: str = ''):
    db.collection('projects').document(project_id).update({
        'stage': stage,
        'progress': pct,
        'last_updated': firestore.SERVER_TIMESTAMP,
        'status_message': message
    })

def mark_stage_complete(db, project_id: str, stage: str):
    db.collection('projects').document(project_id).update({
        firestore.ArrayUnion({'checkpoint_stages': stage}): True
        # Actually use:
        'checkpoint_stages': firestore.ArrayUnion([stage]),
        'progress': STAGE_PROGRESS_MAP[stage]
    })

STAGE_PROGRESS_MAP = {
    'validation': 5,
    'transcription': 20,
    'activity_detection': 30,
    'importance_detection': 45,
    'cut_planning': 55,
    'zoom_planning': 60,
    'shorts_detection': 70,
    'metadata_generation': 75,
    'rendering': 90,
    'packaging': 95,
    'complete': 100
}
```

---

## 5. Retry Logic

```python
def run_stage_with_retry(stage_fn, project, db, config, max_retries=3):
    for attempt in range(1, max_retries + 1):
        try:
            update_retry_count(db, project.id, attempt)
            result = stage_fn(project, config)
            return result
        except StageFailed as e:
            logger.error(f"Stage failed (attempt {attempt}): {e}")
            if attempt == max_retries:
                mark_project_failed(db, project.id, str(e))
                send_failure_email(project, str(e), config)
                raise
            time.sleep(30 * attempt)  # Exponential-ish backoff
```

---

*Document complete. See 07_user_flow.md for interaction design.*
