# 17 — Metadata Generation System

**Document Type:** Metadata Generation System
**Version:** 1.0

---

## 1. Inputs

| Input | Source |
|-------|--------|
| Full transcript | Transcription stage output |
| Topic segments | Cut plan (topic transitions) |
| Importance scores | Importance detection output |
| Style profile (titles/descriptions/hashtags) | Firestore |
| Video duration (edited) | Calculated during rendering |

---

## 2. Titles Generation

**LLM generates 3 title options.** The creator selects one (or edits manually).

```python
TITLE_PROMPT = """
You are generating YouTube video titles for an educational coding/AI channel.
The creator is a CS student sharing learning journeys, project builds, and AI tool exploration.

Style profile:
{style_profile_summary}

Video transcript summary:
{transcript_summary}

Key topics covered: {topics}

Generate exactly 3 YouTube title options:
1. Direct/educational style ("How I built X using Y")
2. Curiosity style ("What I learned building X")
3. Project/journey style ("CS Student builds X in Y hours")

Rules:
- Max 70 characters each
- No clickbait or sensationalism
- No "SHOCKING", "INSANE", "You won't believe"
- Should accurately describe the video content
- Include the main technology/topic when relevant

Return JSON only: {"titles": ["title1", "title2", "title3"]}
"""
```

---

## 3. Description Generation

```python
DESCRIPTION_PROMPT = """
Generate a YouTube description for an educational screen-recording video.

Video details:
- Duration: {duration}
- Topics: {topics}
- Key moments: {key_moments}
- Chapters: {chapters}

Create a description with:
1. Hook paragraph (2-3 sentences, what the viewer will learn/see)
2. Content breakdown (bullet points of major topics)
3. Chapters section (auto-generated from chapter timestamps)
4. Call to action placeholder: "[SUBSCRIBE/LINKS PLACEHOLDER]"

Tone: conversational but educational. Written in first person.
Length: medium (200-350 words).

Return the description as plain text, ready to paste into YouTube.
"""
```

---

## 4. Hashtag Generation

```python
HASHTAG_PROMPT = """
Generate YouTube hashtags for this educational coding/AI video.

Topics covered: {topics}
Primary technology: {primary_tech}
Content type: {content_type}  (tutorial/project-build/exploration/explanation)

Generate {count} hashtags covering:
- Specific technology tags (#Python, #ClaudeAI, #VSCode)
- Topic tags (#MachineLearning, #WebDev, #OpenSource)
- Audience tags (#LearnToCode, #CodingTutorial, #CS)
- Format tags (#ScreenRecording, #Walkthrough)

Rules:
- Mix broad and niche tags
- All relevant, no spam tags
- Lowercase camelCase format (#learnPython not #LEARNPYTHON)

Return JSON only: {"hashtags": ["#tag1", "#tag2", ...]}
"""
```

---

## 5. Chapter Generation

Chapters are detected from the transcript by identifying topic transitions:

```python
def generate_chapters(
    transcript: List[Segment],
    importance_scores: List[dict],
    edited_cut_plan: List[dict]
) -> List[Chapter]:
    
    CHAPTER_PROMPT = """
    Analyze this transcript and identify major topic transitions.
    Each transition is a chapter boundary.
    
    Rules:
    - Minimum chapter length: 2 minutes
    - Maximum chapters: 15
    - First chapter always starts at 00:00 with "Introduction" or the actual topic
    - Chapter titles: 3-6 words, descriptive
    
    Transcript with timestamps:
    {transcript_with_times}
    
    Return JSON: [{"timestamp_seconds": 0, "title": "Introduction"}, ...]
    """
    
    chapters = call_llm_json(CHAPTER_PROMPT.format(
        transcript_with_times=format_transcript_for_chapters(transcript)
    ))
    
    # Convert seconds to HH:MM:SS format
    return [
        Chapter(
            timestamp=format_timestamp(c['timestamp_seconds']),
            title=c['title']
        )
        for c in chapters
    ]

def format_timestamp(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"
```

**Output format (YouTube-compatible):**
```
00:00 Introduction
02:14 Setting up the environment
08:30 Building the core logic
23:45 Testing and debugging
41:20 Final demo and results
```

---

## 6. Thumbnail Prompt Generation

```python
THUMBNAIL_PROMPT_TEMPLATE = """
# Thumbnail Composition Prompt

## Video Title
{title}

## Suggested Visual Composition

### Subject
{subject_description}
(Creator note: CS student, educational/technical vibe — use code or terminal as background element)

### Layout
{layout_description}

### Text Overlay
Main text: "{title_short}"
Font style: Bold, high contrast
Color: White on dark background or accent color

### Background
{background_description}
The recording is a dark-mode screen (VS Code / terminal).
Consider: actual screenshot of best moment at {best_moment_timestamp}

### Visual Style
- Clean, minimal, educational
- Dark theme consistent with the content
- No stock photos — use actual screenshot or simple graphic
- Contrast: high
- Emoji if appropriate: {suggested_emoji}

### Color Palette
Primary: Deep dark (#1a1a2e or terminal black)
Accent: Bright accent ({suggested_accent})
Text: White or near-white

## Screenshot Moment
The best moment for a background screenshot is at: {best_moment_timestamp}
Description: {best_moment_description}
"""
```

---

## 7. Output Files

```
metadata/
├── titles.txt          -- 3 numbered title options
├── description.txt     -- full YouTube description
├── hashtags.txt        -- one hashtag per line
├── chapters.txt        -- HH:MM:SS Title format, ready to paste
└── thumbnail_prompt.md -- composition brief for thumbnail creation
```

