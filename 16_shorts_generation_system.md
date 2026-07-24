# 16 — Shorts Generation System

**Document Type:** Shorts Generation System
**Version:** 1.0

---

## 1. Overview

YouTube Shorts are vertical (9:16), under 3 minutes, and ideally self-contained. Generating them from horizontal 1920×1050 screen recordings presents unique challenges that this document addresses in full.

---

## 2. Shorts Detection

A Short candidate must satisfy all of:
- Duration: 15s–180s (3 minutes)
- Self-contained: understandable without prior context
- Importance: average segment importance score ≥ style_profile.shorts.quality_threshold
- Content type: matches preferred_content_types in style profile

### Candidate Scoring

```python
def score_short_candidate(
    window_start: float,
    window_end: float,
    transcript_segments: List[Segment],
    importance_scores: List[dict],
    style_profile: StyleProfile
) -> float:
    
    window_segments = [s for s in transcript_segments
                       if s.start >= window_start and s.end <= window_end]
    
    if not window_segments:
        return 0.0
    
    # 1. Average importance score of all segments in window
    avg_importance = sum(s.importance_score for s in window_segments) / len(window_segments)
    
    # 2. Self-containedness check via LLM
    self_contained_score = check_self_containedness(window_segments)
    
    # 3. Duration score (prefer 30–90s, penalize very short or long)
    duration = window_end - window_start
    if 30 <= duration <= 90:
        duration_score = 1.0
    elif duration < 30:
        duration_score = duration / 30.0
    else:
        duration_score = max(0.5, 1.0 - (duration - 90) / 90.0)
    
    # 4. Opening quality (does it start with something engaging?)
    opening_score = score_opening_strength(window_segments[0])
    
    composite = (
        avg_importance * 0.40 +
        self_contained_score * 0.30 +
        duration_score * 0.15 +
        opening_score * 0.15
    )
    
    return composite

def check_self_containedness(segments: List[Segment]) -> float:
    """
    Use LLM to check if this group of segments stands alone.
    Returns 0.0-1.0.
    """
    text = " ".join(s.text for s in segments)
    
    prompt = f"""
    Rate how self-contained this transcript excerpt is for a YouTube Short (0.0-1.0).
    A good Short can be understood without watching the rest of the video.
    
    0.0 = Completely depends on prior context ("as I mentioned before", "continuing from...")
    1.0 = Fully self-contained ("Today I'm going to show you X, here's how...")
    
    Transcript: {text[:1000]}
    
    Return only a number between 0.0 and 1.0.
    """
    score_str = call_llm_simple(prompt)
    return float(score_str.strip())
```

---

## 3. Vertical Crop (9:16) from Landscape (16:9)

This is the hardest technical problem in the Shorts pipeline.

### The Math

Source: 1920 × 1050 (≈16:9)
Target: 9:16 aspect ratio

For a 1080×1920 output (standard YouTube Shorts resolution):
- We need to fill 1080 wide × 1920 tall
- From a 1920 wide × 1050 tall source
- Crop a 1050 × 1050 square → upscale to 1080×1920? Too square.
- OR crop 591 wide × 1050 tall → upscale to 1080×1920 (1.83x upscale)

**Chosen approach:** Crop 591×1050 intelligently, then upscale to 1080×1920.

The 591px width is only ~30% of the 1920px source. Selection of WHICH 591px to capture is critical.

### Crop Region Selection Strategy

```python
def select_crop_region(
    video_path: str,
    start: float,
    end: float,
    transcript_segments: List[Segment]
) -> CropRegion:
    
    CROP_W = 591  # = 1050 * 9/16
    CROP_H = 1050
    
    # Strategy 1: Activity heatmap centroid
    heatmap = compute_activity_heatmap(video_path, start, end, grid_w=20, grid_h=10)
    cx = find_horizontal_centroid(heatmap)  # weighted center of activity
    
    # Strategy 2: Cursor position bias
    cursor_x = get_dominant_cursor_x(video_path, start, end)
    
    # Combine: 60% activity centroid, 40% cursor bias
    target_x = int(cx * 0.6 + cursor_x * 0.4)
    
    # Clamp to valid range
    crop_x = max(0, min(1920 - CROP_W, target_x - CROP_W // 2))
    
    return CropRegion(x=crop_x, y=0, w=CROP_W, h=CROP_H,
                      output_w=1080, output_h=1920)
```

### Common Screen Layouts and Crop Behavior

For 1920px-wide screen recordings:

| Layout | Primary Activity Zone | Optimal crop_x |
|--------|-----------------------|---------------|
| VS Code (editor + sidebar) | x=250 to x=1500 | ~570 (center of editor) |
| Terminal full screen | x=0 to x=1920 | ~660 (center) |
| Browser full screen | x=0 to x=1920 | ~660 (center) |
| Split: terminal + editor | x=960 to x=1920 | ~1035 (right half) |
| VS Code with file tree | x=200 to x=1700 | ~654 (center) |

**Limitation:** Some screen layouts (two equal-width panels) will always crop out one panel. This is unavoidable when creating vertical content from landscape screens. The activity heatmap minimizes information loss but cannot eliminate it.

---

## 4. Shorts Render Pipeline

```python
def render_short(
    source_video: str,
    short: ShortPlan,
    output_path: str
) -> None:
    
    region = select_crop_region(source_video, short.start, short.end, short.segments)
    
    # Build FFmpeg command
    crop_filter = f"crop={region.w}:{region.h}:{region.x}:{region.y}"
    scale_filter = f"scale={region.output_w}:{region.output_h}:flags=lanczos"
    
    # Add black bars if needed (for non-standard crop results)
    pad_filter = f"pad={region.output_w}:{region.output_h}:(ow-iw)/2:(oh-ih)/2:black"
    
    cmd = [
        'ffmpeg',
        '-ss', str(short.start),
        '-to', str(short.end),
        '-i', source_video,
        '-vf', f"{crop_filter},{scale_filter},{pad_filter}",
        '-c:v', 'libx264', '-preset', 'medium', '-crf', '22',
        '-c:a', 'aac', '-b:a', '128k',
        '-movflags', '+faststart',  # Web streaming optimization
        output_path, '-y'
    ]
    subprocess.run(cmd, check=True)
```

---

## 5. Short Title Generation

```python
SHORT_TITLE_PROMPT = """
Generate a YouTube Shorts title for this transcript excerpt.

Rules:
- Max 60 characters
- Educational, direct, not clickbait
- Start with an action or concept word
- No "You won't believe" type phrases
- Examples of good titles:
  "How Python handles memory allocation"
  "The one Claude prompt that changed my workflow"
  "Why your API calls keep failing"

Transcript: {transcript}

Return only the title text, nothing else.
"""
```

---

## 6. Shorts Package Output

Each Short produces:
```
shorts/
├── short_01.mp4          -- the vertical video
├── short_01_title.txt    -- suggested title
├── short_01_timestamp.txt -- source timestamp (e.g., "from 08:30 to 09:17")
└── ...
```

