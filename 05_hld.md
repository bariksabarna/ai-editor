# 05 — High-Level Design (HLD)

**Document Type:** High-Level Design
**Version:** 1.0

---

## 1. Component Overview

The system has six major components. Each is independently designed, independently testable, and connected through well-defined interfaces.

```
┌─────────────────────────────────────────────────────────────────┐
│                        SYSTEM COMPONENTS                         │
├──────────────┬───────────────┬──────────────┬───────────────────┤
│   Frontend   │  State Layer  │   Storage    │  Compute Worker   │
│   (React)    │  (Firestore)  │   (Drive)    │    (Colab)        │
├──────────────┴───────────────┴──────────────┴───────────────────┤
│              AI Sub-Systems (inside Compute Worker)              │
│   Transcription │ Importance │ Cut Plan │ Zoom │ Metadata │ Shorts│
└─────────────────────────────────────────────────────────────────┘
```

---

## 2. Frontend Component

### Purpose
Single-page web application. Phone-first. Provides project monitoring, review interface, feedback submission, and style profile visualization.

### Modules

**ProjectDashboard**
- Shows active project stage, progress %, estimated time, retry count
- Real-time listener on Firestore `projects/{id}` document
- Shows "Open Colab" button with direct link to the worker notebook

**ReviewScreen**
- Embeds 720p preview video (Drive direct link)
- Shows shorts previews (clickable list)
- Displays generated titles, description, hashtags, chapters
- Shows edit_decisions.md report
- Download ZIP button (Drive direct link)

**FeedbackPanel**
- Star/number rating (1–10)
- Text area for specific feedback
- Submit button writes to Firestore `feedback/{projectId}`

**StyleProfileViewer**
- Displays current learned preferences in readable form
- Shows feedback history count and adjustment history

**ProjectManager**
- Delete project button
- Storage usage indicator

### State Management
- React Context for user session
- Firestore onSnapshot() for real-time project state
- No Redux needed for single-user app

---

## 3. State Layer (Firestore) Schema Overview

```
projects/
  {projectId}/
    status: string
    stage: string
    progress: number
    created_at: timestamp
    completed_at: timestamp
    video_paths: string[]
    checkpoint_stages: string[]
    error: string | null
    retry_count: number

feedback/
  {projectId}/
    rating: number
    text: string
    submitted_at: timestamp
    adjustments_applied: boolean

style_profile/
  current/
    version: number
    long_form: {...}
    shorts: {...}
    titles: {...}
    descriptions: {...}
    hashtags: {...}
    feedback_weight: number
    reference_weight: number

job_queue/
  current/
    project_id: string
    status: pending | processing | done
    last_heartbeat: timestamp
```

Full schema in `09_database_schema.md`.

---

## 4. Processing Pipeline Component

### Stage Sequence

```
Input Validation
      ↓
Transcription (Whisper)
      ↓
Activity Detection (PyDub + OpenCV)
      ↓
Importance Scoring (Heuristics → LLM)
      ↓
Cut Plan Generation
      ↓
Zoom Plan Generation
      ↓
Shorts Detection (LLM-assisted)
      ↓
Metadata Generation (LLM)
      ↓
Rendering (FFmpeg)
      ↓
Packaging (ZIP)
      ↓
Upload + Notify
```

Each stage is a Python module with a standard interface:
```python
def run_stage(project: Project, config: Config, checkpoint_data: dict) -> dict:
    # Returns updated checkpoint_data
    # Writes own checkpoint to Drive + Firestore on success
    # Raises StageFailed on unrecoverable error
```

---

## 5. AI Sub-System Architecture

### 5.1 Transcription Sub-System
**Input:** Audio file (extracted from video via FFmpeg)
**Process:** Whisper inference → word-level timestamped output
**Output:** `transcript.json` — list of segments with start, end, text, confidence
**Model:** `whisper-medium` (default), `whisper-large-v3` (if GPU available)

### 5.2 Importance Detection Sub-System
**Input:** Transcript segments + style profile + activity data
**Process:**
1. Heuristics pass (fast, local): silence check, activity check, keyword detection
2. LLM pass (slow, API): semantic importance scoring of each segment
3. Composite score calculation: weighted average of heuristics + LLM + activity
4. Classification: map composite score → action class

**Output:** `importance_scores.json` — segment list with scores and action classes

### 5.3 Cut/Zoom Planning Sub-System
**Input:** Importance scores + activity data + style profile
**Process:** Rule engine + style profile parameters → ordered edit decisions
**Output:** `cut_plan.json`, `zoom_plan.json`

### 5.4 Shorts Sub-System
**Input:** Transcript + importance scores + style profile
**Process:** Identify self-contained educational moments; score for engagement; validate duration
**Output:** `shorts_plan.json` — list of {start, end, region, title}

### 5.5 Metadata Sub-System
**Input:** Full transcript + cut plan + topic transitions
**Process:** LLM-generated titles, description, hashtags, chapters, thumbnail prompt
**Output:** metadata files in `/output/metadata/`

---

## 6. Learning Engine Component

### Phase 1 — Reference Learning (offline, one-time)
1. Download reference videos (batched to stay within Drive limit)
2. Transcribe each
3. Extract style metrics
4. Build baseline style profile
5. Delete reference videos

### Phase 2 — Feedback Learning (continuous)
1. Creator submits rating + text after each project
2. Sentiment/keyword analysis of text feedback
3. Map feedback to specific style profile parameters
4. Apply weighted adjustment
5. Log change with timestamp and trigger

Full design in `15_feedback_learning_system.md`.

---

## 7. Notification Component

**Trigger:** Pipeline final stage completes or fails
**Method:** Python `smtplib` via Gmail SMTP
**Template engine:** Simple Python f-string templates
**Retry:** 1 retry on failure; failure is logged but does not block pipeline completion

---

## 8. Component Communication Summary

| From | To | Method | Data |
|------|----|--------|------|
| Frontend | Firestore | Firebase SDK | Project start command |
| Frontend | Firestore | onSnapshot | Real-time state updates |
| Frontend | Drive | Direct URL | Preview stream, ZIP download |
| Colab Worker | Firestore | Firebase Admin SDK | Progress, checkpoint flags, status |
| Colab Worker | Drive | Google Drive API | Read inputs, write outputs, checkpoints |
| Colab Worker | Groq/Gemini | REST | Transcript text, importance prompts |
| Colab Worker | Gmail SMTP | smtplib | Notification emails |

---

*Document complete. See 06_lld.md for detailed implementation design.*
