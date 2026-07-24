# 11 — AI Learning Engine Design

**Document Type:** AI Learning Engine Design
**Version:** 1.0

---

## 1. Overview

The learning engine is the soul of this system. Everything else — transcription, rendering, metadata — is infrastructure. The learning engine is what transforms a generic auto-editor into a personal editor that understands this creator's preferences.

The engine has two phases:
- **Phase 1: Reference Learning** — Establish a baseline from other creators' edited content
- **Phase 2: Feedback Learning** — Continuously refine based on the creator's own project ratings and text feedback

Over time, the feedback weight grows until it dominates the reference baseline entirely.

---

## 2. What "Learning" Means Computationally

There is no model fine-tuning. No neural network weights are updated. The "learning" is a structured parameter update system:

The **Style Profile** (see `12_style_profile_design.md`) is a JSON document containing ~30 tunable parameters. The learning engine reads feedback, maps it to parameters, adjusts those parameters by a calibrated amount, and saves the new profile.

This is intentional. Fine-tuning a model requires GPU, storage, and expertise. Parameter adjustment is lightweight, transparent, versioned, and runs in seconds.

The LLM is used for inference (understanding content), not for training. The learning happens at the parameter layer, not the model layer.

---

## 3. Phase 1 — Reference Learning Engine

### 3.1 Purpose

Establish baseline editing style parameters before the creator has any processed projects. Without reference learning, the system uses hardcoded defaults which may not match the creator's preferences at all.

### 3.2 What Can Be Learned From Final Reference Videos

Because reference videos are final edited outputs (not raw+edited pairs), the following metrics CAN be extracted:

| Learnable Metric | Method |
|-----------------|--------|
| Average segment duration | Detect cuts via frame difference spikes |
| Cuts per minute | Count frame discontinuities per minute |
| Hook structure | Analyze first 60s transcript for patterns |
| Topic transition style | LLM analysis: how do topics shift? |
| Educational density | Average words per minute, concept introduction rate |
| Audio pacing | Silence frequency and duration in final output |
| Zoom frequency (approximate) | Detect rapid scale changes in video |
| Chapter structure | Identify topic shifts from transcript |

| NOT Learnable | Why |
|--------------|-----|
| What was removed | We only see the final output |
| Why cuts were made | Editorial judgment is not visible |
| Raw vs. edited ratio | No raw footage available |

### 3.3 Reference Learning Pipeline

```python
def run_reference_learning(reference_video_paths: List[str], config: Config) -> dict:
    all_metrics = []
    
    for path in reference_video_paths:
        video = download_from_drive(path)
        
        # Transcribe
        transcript = whisper.transcribe(video, model='medium')
        
        # Extract edit metrics from video
        edit_metrics = extract_edit_metrics(video)  # frame diff analysis
        
        # Analyze transcript with LLM
        style_metrics = analyze_style_with_llm(transcript, edit_metrics)
        
        all_metrics.append({**edit_metrics, **style_metrics})
        
        # Delete reference video to free storage
        delete_from_drive(path)
    
    # Aggregate across all references
    baseline = aggregate_metrics(all_metrics)
    return baseline

def extract_edit_metrics(video_path: str) -> dict:
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    prev_frame = None
    cut_times = []
    
    frame_idx = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        if prev_frame is not None:
            diff = cv2.absdiff(prev_frame, frame).mean()
            if diff > CUT_DETECTION_THRESHOLD:
                cut_times.append(frame_idx / fps)
        prev_frame = frame
        frame_idx += 1
    
    segments = []
    for i in range(len(cut_times) - 1):
        segments.append(cut_times[i+1] - cut_times[i])
    
    return {
        'cuts_per_minute': len(cut_times) / (frame_idx / fps / 60),
        'avg_segment_duration_s': sum(segments) / len(segments) if segments else 30,
        'median_segment_duration_s': sorted(segments)[len(segments)//2] if segments else 30,
        'segment_duration_variance': variance(segments) if segments else 0
    }
```

### 3.4 Baseline Profile Initialization

```python
def initialize_profile_from_reference(metrics: dict) -> StyleProfile:
    baseline = default_style_profile()
    
    baseline.long_form.preferred_avg_segment_duration_s = metrics['avg_segment_duration_s']
    baseline.long_form.min_silence_remove_seconds = estimate_silence_threshold(metrics)
    baseline.long_form.zoom_frequency_target = classify_zoom_frequency(metrics)
    
    baseline.reference_weight = 1.0
    baseline.feedback_weight = 0.0
    baseline.projects_processed = 0
    
    return baseline
```

---

## 4. Phase 2 — Feedback Learning Engine

### 4.1 Feedback Input Processing

When the creator submits feedback, the engine performs two operations:
1. **Numeric signal processing** — rating indicates overall satisfaction level
2. **Text signal processing** — LLM extracts specific complaints, compliments, and instructions

```python
def process_feedback(rating: int, text: str, project: Project, profile: StyleProfile) -> StyleProfile:
    # Step 1: Extract structured signals from text
    feedback_signals = extract_feedback_signals(text)
    
    # Step 2: Compute adjustment magnitude
    # Low rating = stronger correction signal
    # High rating = small positive reinforcement
    base_magnitude = compute_adjustment_magnitude(rating, profile.projects_processed)
    
    # Step 3: Apply adjustments
    new_profile = apply_feedback_adjustments(profile, feedback_signals, base_magnitude)
    
    # Step 4: Update learning weights
    new_profile.feedback_weight = min(0.95, profile.feedback_weight + 0.05)
    new_profile.reference_weight = 1.0 - new_profile.feedback_weight
    new_profile.projects_processed += 1
    
    return new_profile
```

### 4.2 Feedback Signal Extraction

The LLM is used to parse free-text feedback into structured signals:

```python
FEEDBACK_EXTRACTION_PROMPT = """
Analyze this feedback from a YouTube content creator about their AI-edited video.
Extract specific actionable signals.

Return JSON only:
{
  "signals": [
    {
      "target": "cuts | speed | zoom | shorts | titles | descriptions | hashtags",
      "direction": "increase | decrease | keep_same",
      "strength": "slight | moderate | significant",
      "context": "brief description of what specifically"
    }
  ],
  "overall_sentiment": "positive | neutral | negative",
  "specific_timestamp_feedback": [
    {"timestamp_context": "...", "issue": "..."}
  ]
}
"""

def extract_feedback_signals(text: str) -> List[FeedbackSignal]:
    if not text or len(text.strip()) < 10:
        return []  # No text, use rating only
    
    response = groq_client.chat.completions.create(
        model="llama-3.1-70b-versatile",
        messages=[
            {"role": "system", "content": FEEDBACK_EXTRACTION_PROMPT},
            {"role": "user", "content": text}
        ],
        temperature=0.1
    )
    return parse_feedback_response(response)
```

### 4.3 Adjustment Magnitude Calculation

```python
def compute_adjustment_magnitude(rating: int, projects_processed: int) -> float:
    """
    Rating 1-4:  strong correction (0.15-0.25)
    Rating 5-6:  moderate correction (0.08-0.12)
    Rating 7:    slight correction (0.04-0.06)
    Rating 8-9:  mild reinforcement (0.02-0.03)
    Rating 10:   strong reinforcement (0.05)
    
    Magnitude decreases as the system converges (more projects = smaller changes)
    """
    if rating <= 4:
        base = 0.20
    elif rating <= 6:
        base = 0.10
    elif rating == 7:
        base = 0.05
    elif rating <= 9:
        base = 0.02
    else:
        base = 0.05  # Strong positive reinforcement
    
    # Convergence dampening: reduce adjustment magnitude over time
    convergence_factor = max(0.3, 1.0 - (projects_processed * 0.03))
    return base * convergence_factor
```

### 4.4 Pattern Detection (Repeated Feedback)

```python
def detect_feedback_patterns(feedback_history: List[FeedbackRecord]) -> List[PatternAdjustment]:
    """
    If the same signal appears 3+ times: moderate adjustment
    If the same signal appears 5+ times: significant adjustment
    """
    signal_counts = Counter()
    
    for record in feedback_history[-20:]:  # Last 20 feedback entries
        for signal in record.signals:
            key = f"{signal.target}:{signal.direction}"
            signal_counts[key] += 1
    
    patterns = []
    for signal_key, count in signal_counts.items():
        if count >= 5:
            patterns.append(PatternAdjustment(signal_key, magnitude='significant'))
        elif count >= 3:
            patterns.append(PatternAdjustment(signal_key, magnitude='moderate'))
    
    return patterns
```

### 4.5 Parameter Mapping

Each feedback signal maps to specific style profile parameters:

| Signal | Parameter Affected | Change |
|--------|--------------------|--------|
| "too many cuts" | `long_form.min_silence_remove_seconds` | Increase (less aggressive) |
| "cuts missed important explanation" | `long_form.importance_keep_threshold` | Decrease (keep more) |
| "speed up more" | `long_form.speed_multipliers.*` | Increase multipliers |
| "too fast" | `long_form.speed_multipliers.*` | Decrease multipliers |
| "more zoom" | `long_form.zoom_frequency_target` | Shift to 'high' |
| "less zoom" | `long_form.zoom_frequency_target` | Shift to 'low' |
| "shorts too long" | `shorts.max_duration_seconds` | Decrease |
| "shorts too short" | `shorts.min_duration_seconds` | Increase |
| "titles too clickbaity" | `titles.avoid_clickbait` | Set true, style='direct' |
| "more educational focus" | `titles.style` | Set 'educational' |
| "wrong things in shorts" | `shorts.prefer_content_types` | Adjust preferences |

---

## 5. Learning Weight Evolution

```
Project 1:   reference_weight=1.00, feedback_weight=0.00
Project 2:   reference_weight=0.95, feedback_weight=0.05
Project 5:   reference_weight=0.80, feedback_weight=0.20
Project 10:  reference_weight=0.55, feedback_weight=0.45
Project 15:  reference_weight=0.30, feedback_weight=0.70
Project 20+: reference_weight=0.10, feedback_weight=0.90 (soft cap)
```

After ~20 projects, the creator's feedback is the dominant learning signal. Reference learning becomes a historical baseline that barely influences current behavior.

---

## 6. Important Design Constraint: When Uncertain, Keep

This is embedded at the classification layer, not the learning layer. Regardless of style profile settings, the following hard rule cannot be overridden by learning:

```python
if 0.3 <= importance_score <= 0.7:
    action = 'should_keep'  # ALWAYS. Not adjustable.
```

The learning system can raise or lower the general cut threshold, but it can never instruct the system to cut uncertain content. This preserves the educational guarantee.

---

## 7. Style Profile Version Control

Every profile change creates a `style_profile_history` record. This enables:
- Debugging unexpected behavior changes
- Rolling back to a previous version if feedback was misinterpreted
- Auditing the learning trajectory over time

Future feature: "Undo last calibration" button in the Style Profile screen.

---

*Document complete. See 12_style_profile_design.md for full profile schema.*
