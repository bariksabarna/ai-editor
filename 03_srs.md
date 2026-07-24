# 03 — Software Requirements Specification (SRS)

**Document Type:** SRS
**Standard:** IEEE 830 Inspired
**Version:** 1.0
**Status:** Approved

---

## 1. Introduction

### 1.1 Purpose
This document specifies the functional and non-functional requirements for the Personal AI Editing Assistant. It serves as the authoritative technical reference for system design, implementation, testing, and validation.

### 1.2 Scope
The system encompasses: a web-based frontend, a cloud-based processing pipeline, an AI-driven editing engine, a preference learning system, a feedback loop, a checkpoint/recovery mechanism, and an output delivery system. All components operate within a ₹0 cost constraint using free-tier infrastructure.

### 1.3 Definitions

| Term | Definition |
|------|-----------|
| Project | A single editing job: one set of input videos through to one output ZIP |
| Segment | A contiguous slice of video identified by start and end timestamp |
| Checkpoint | Persisted state snapshot allowing pipeline resume after interruption |
| Style Profile | Structured JSON representing learned editing preferences |
| Importance Score | A 0.0–1.0 value representing the estimated educational value of a transcript segment |
| Colab Worker | The Google Colab notebook instance that executes the processing pipeline |
| Job | A pending or active processing request stored in Firestore |

### 1.4 Overview
Section 2 covers the overall system description. Section 3 covers functional requirements. Section 4 covers non-functional requirements. Section 5 covers constraints. Section 6 covers external interface requirements.

---

## 2. Overall Description

### 2.1 Product Perspective
This is a standalone personal productivity tool. It is not a module within a larger system. It interfaces with Google Drive, Google Firebase, Google Colab, Groq/Gemini APIs, and Gmail SMTP as external services.

### 2.2 Product Functions (Summary)
- Upload and store raw video recordings
- Execute a multi-stage processing pipeline asynchronously
- Detect and preserve educationally important content
- Remove or compress unimportant segments
- Generate vertical Shorts from identified moments
- Generate YouTube metadata
- Produce explainability reports
- Deliver outputs via email and web review
- Learn from creator feedback to improve future processing

### 2.3 User Classes
One user class: Creator. Full administrative and operational access.

### 2.4 Operating Environment
- Frontend: Modern mobile browsers (Chrome/Safari/Brave on iOS and Android) and desktop browsers
- Backend: Google Colab Python runtime (Linux, Python 3.10+)
- Storage: Google Drive via API
- State: Firebase Firestore
- Processing OS: Linux (Colab runtime)
- Input video format: MP4/MKV/WebM (Linux screen recordings)

### 2.5 Design and Implementation Constraints
- Cost constraint: ₹0 (see §5)
- Storage constraint: 15GB Google Drive
- Compute constraint: Google Colab free tier session limits
- LLM constraint: Only free API tiers or open-source models

### 2.6 Assumptions and Dependencies
- Creator has a Google account with Drive access
- Creator has a Firebase project (free Spark plan)
- Creator has a Groq API key (free tier)
- Creator has Gmail access for SMTP
- Colab free tier provides at least occasional T4 GPU access for Whisper acceleration
- All external free tiers remain free for the foreseeable future

---

## 3. Functional Requirements

### 3.1 Project Management

**FR-PM-01:** The system shall allow the creator to initiate a new project by providing one or more video file references on Google Drive.

**FR-PM-02:** The system shall enforce a single-active-project constraint. Attempting to start a new project while one is active shall be blocked with a clear error message.

**FR-PM-03:** The system shall allow the creator to delete a completed project, removing all associated files from Drive and all records from Firestore.

**FR-PM-04:** The system shall persist project records in Firestore with the following states: `pending`, `processing`, `paused`, `completed`, `failed`.

**FR-PM-05:** The system shall display the current project state, active stage name, progress percentage, elapsed time, estimated remaining time, checkpoint status, and retry count on the frontend.

---

### 3.2 Video Upload

**FR-UPL-01:** The creator shall upload raw video files directly to a designated folder in Google Drive (not through the web interface — the web interface points to a Drive upload link).

**FR-UPL-02:** The system shall validate uploaded files are in a supported format (MP4, MKV, WebM) before starting processing.

**FR-UPL-03:** The system shall reject files that exceed a configurable maximum duration (default: 5 hours).

---

### 3.3 Transcription

**FR-TRN-01:** The system shall transcribe all audio from all input videos using OpenAI Whisper.

**FR-TRN-02:** The transcription shall produce word-level timestamps for every spoken word.

**FR-TRN-03:** The Whisper model size shall be selectable from a configuration file. Default: `medium` for balance of speed and accuracy on Colab.

**FR-TRN-04:** Transcription output shall be saved as a checkpoint before proceeding. If the pipeline resumes, transcription shall not be repeated.

**FR-TRN-05:** The system shall handle audio-only segments (no screen activity) without failure.

**FR-TRN-06:** The system shall handle segments with no speech (silence) by producing an empty transcript segment for that time range.

---

### 3.4 Importance Detection

**FR-IMP-01:** The system shall analyze the full transcript using an LLM (Groq API primary, Gemini Flash fallback) to assign an importance score (0.0–1.0) to each transcript segment.

**FR-IMP-02:** Importance scoring shall consider: educational density, explanation clarity, concept introduction, practical demonstrations, storytelling value, and lesson-delivery moments.

**FR-IMP-03:** The system shall classify each segment into one of: `must_keep`, `should_keep`, `neutral`, `can_compress`, `can_remove`.

**FR-IMP-04:** When the LLM is uncertain about a segment (score between 0.3 and 0.7), the default classification shall be `should_keep`.

**FR-IMP-05:** The importance detection system shall also analyze: silence duration (from audio), typing/visual activity (from frame analysis), and cursor movement, combining these signals with the transcript score into a final composite score.

**FR-IMP-06:** A segment shall only be classified `can_remove` if ALL of the following are true:
- Transcript score < 0.3
- No speech detected for the full segment duration
- No significant visual activity detected

**FR-IMP-07:** Importance detection output shall be saved as a checkpoint.

---

### 3.5 Cut Planning

**FR-CUT-01:** The system shall generate a cut plan — a time-ordered list of edit decisions — based on importance scores and the style profile.

**FR-CUT-02:** The cut plan shall support the following operations: `keep`, `remove`, `speed_up(multiplier)`, `zoom(region, duration)`.

**FR-CUT-03:** Cut decisions shall be accompanied by a human-readable reason string for every segment in the plan.

**FR-CUT-04:** The cut plan shall be saved as a checkpoint.

**FR-CUT-05:** The system shall apply the current style profile parameters when making cut decisions (e.g., minimum silence threshold, preferred segment pacing).

**FR-CUT-06:** Speed multipliers shall be determined dynamically based on content type:
- Loading/compilation: 4x–8x
- Repetitive actions (scrolling, searching): 2x–4x
- Thinking pauses (brief silence mid-explanation): no speed-up (preserve natural pacing)

---

### 3.6 Zoom Planning

**FR-ZOM-01:** The system shall generate a zoom plan identifying timestamps and screen regions to zoom into.

**FR-ZOM-02:** Zoom targets shall be identified using a combination of:
- Cursor position at the time of zoom
- Frame activity analysis (where is the screen changing?)
- Transcript context (phrases like "look at this", "here", "notice that" trigger zoom consideration)
- Code block detection (significant new code appearing)

**FR-ZOM-03:** Each zoom event shall have a target region (x, y, width, height in pixels), a zoom level (1.0–2.5x), and a duration.

**FR-ZOM-04:** Zoom decisions shall be accompanied by a human-readable reason string.

**FR-ZOM-05:** The zoom plan shall be saved as a checkpoint.

**FR-ZOM-06:** Zoom shall be implemented as a smooth animated crop-and-scale using FFmpeg's zoompan filter.

---

### 3.7 Shorts Detection

**FR-SHT-01:** The system shall identify candidate Short moments from the processed video by analyzing: importance scores, engagement signals (explanation completeness, self-contained concepts), and duration suitability.

**FR-SHT-02:** Each Short candidate shall be a self-contained educational or engaging moment that makes sense without prior context.

**FR-SHT-03:** The system shall apply platform best-practice duration targeting: primarily 30–90 seconds, with up to 3 minutes for content-dense Shorts.

**FR-SHT-04:** Shorts shall be cropped to 9:16 vertical aspect ratio from the 1920×1050 horizontal source using intelligent region selection (see `16_shorts_generation_system.md`).

**FR-SHT-05:** The system shall generate as many high-quality Shorts as the content supports; quantity is not capped but quality threshold must be met.

**FR-SHT-06:** Each Short shall have a suggested title generated by the LLM.

**FR-SHT-07:** Shorts detection output shall be saved as a checkpoint.

---

### 3.8 Metadata Generation

**FR-MET-01:** The system shall generate 3 title options for the main video.

**FR-MET-02:** The system shall generate a full YouTube description including: hook paragraph, content summary, key topics covered, and call-to-action placeholder.

**FR-MET-03:** The system shall generate 15–25 relevant hashtags/tags.

**FR-MET-04:** The system shall generate chapter markers as a list of `[HH:MM:SS] Title` entries based on detected topic transitions.

**FR-MET-05:** The system shall generate a `thumbnail_prompt.md` file describing composition, subject, visual structure, and style for the thumbnail — not an actual image.

**FR-MET-06:** All metadata shall be generated using the LLM with transcript and style profile as context.

**FR-MET-07:** Metadata generation output shall be saved as a checkpoint.

---

### 3.9 Rendering

**FR-RND-01:** The system shall render the final edited video by applying the cut plan and zoom plan to the original video using FFmpeg.

**FR-RND-02:** The rendered video shall maintain the original resolution (1920×1050) unless the style profile specifies otherwise.

**FR-RND-03:** The rendering pipeline shall use hardware acceleration (VAAPI or NVENC) if available on the Colab instance; otherwise fall back to software H.264 encoding.

**FR-RND-04:** Shorts shall be rendered as separate MP4 files in 9:16 aspect ratio at 1080×1920 resolution (upscaling the cropped region as needed).

**FR-RND-05:** A compressed 720p preview version shall be rendered alongside the full-quality output for web streaming during review.

**FR-RND-06:** Rendering progress shall be reported as a percentage to Firestore during execution.

---

### 3.10 Output Packaging

**FR-PKG-01:** The system shall create a ZIP archive with the following structure:
```
project_{id}.zip
├── edited_video.mp4
├── preview_720p.mp4
├── shorts/
│   ├── short_01.mp4
│   ├── short_01_title.txt
│   └── ...
├── metadata/
│   ├── titles.txt
│   ├── description.txt
│   ├── hashtags.txt
│   ├── chapters.txt
│   └── thumbnail_prompt.md
├── reports/
│   ├── edit_decisions.md
│   ├── importance_scores.json
│   └── style_profile_snapshot.json
└── feedback/
    └── feedback_form.json
```

**FR-PKG-02:** The ZIP shall be uploaded to the creator's Google Drive output folder.

**FR-PKG-03:** Raw input videos shall be deleted from Drive after successful packaging and email delivery, unless the creator has configured retention.

---

### 3.11 Checkpoint and Recovery System

**FR-CHK-01:** Each processing stage shall write a checkpoint to Firestore (stage completion flag) and to Google Drive (stage output data file) upon successful completion.

**FR-CHK-02:** On startup, the Colab worker shall check Firestore for the current project state and the last completed stage.

**FR-CHK-03:** If a checkpoint exists, the worker shall resume from the stage immediately after the last completed stage, loading output data from the Drive checkpoint files.

**FR-CHK-04:** Checkpoint files shall be versioned. If a checkpoint file is corrupt or missing, the system shall retry the stage from the beginning rather than failing the entire pipeline.

**FR-CHK-05:** The checkpoint system shall support resuming within stages where possible (e.g., Whisper partial transcription progress).

---

### 3.12 Failure Handling

**FR-FAL-01:** Each stage shall be retried up to 3 times before being marked as failed.

**FR-FAL-02:** On stage failure after 3 retries, the system shall send an email to the creator with: error description, stage name, retry count, and last successful checkpoint.

**FR-FAL-03:** After failure notification, the system shall set the project state to `failed` in Firestore and halt processing.

**FR-FAL-04:** The creator shall be able to manually trigger a pipeline resume from the last checkpoint via the frontend, after addressing the failure cause.

---

### 3.13 Notification System

**FR-NOT-01:** The system shall send an email upon successful pipeline completion including: project name, total processing time, number of Shorts generated, and a link to the review page.

**FR-NOT-02:** The system shall send an email upon failure including: stage name, error summary, and recovery instructions.

**FR-NOT-03:** Emails shall be sent via Gmail SMTP using the creator's configured Gmail account.

**FR-NOT-04:** Email delivery failure shall not cause the pipeline to fail — it shall be logged and retried once.

---

### 3.14 Feedback and Learning

**FR-FBK-01:** After reviewing outputs, the creator shall be able to submit: a numeric rating (1–10) and optional free-text feedback.

**FR-FBK-02:** Feedback shall be stored in Firestore associated with the project ID.

**FR-FBK-03:** The learning engine shall analyze feedback after submission and update the style profile accordingly (see `15_feedback_learning_system.md`).

**FR-FBK-04:** Small isolated feedback changes shall cause small adjustments. Repeated feedback patterns (≥5 occurrences) shall cause significant parameter adjustments.

**FR-FBK-05:** Separate style profile dimensions shall be maintained for: long-form editing, Shorts selection, titles, descriptions, and hashtags.

**FR-FBK-06:** The creator shall be able to view the current style profile via the frontend.

---

### 3.15 Reference Learning

**FR-REF-01:** The creator shall be able to upload reference YouTube videos (via Drive) and trigger a reference learning job.

**FR-REF-02:** The reference learning system shall extract: average segment duration, cut frequency, zoom frequency, hook patterns, topic transition patterns, and educational density from the reference videos' transcripts and video structure.

**FR-REF-03:** Reference learning results shall be merged into the style profile as the baseline calibration.

**FR-REF-04:** Reference videos shall be deleted from Drive after learning is complete. Only the style profile update is retained.

**FR-REF-05:** Creator feedback shall accumulate a weight that progressively overrides reference learning parameters (see `12_style_profile_design.md`).

---

## 4. Non-Functional Requirements

### 4.1 Performance

**NFR-PERF-01:** The system shall process a 1-hour recording to final output within 8 hours on Google Colab free tier (CPU-only fallback). With T4 GPU, within 3 hours.

**NFR-PERF-02:** Checkpoint saves shall complete within 30 seconds per stage.

**NFR-PERF-03:** Frontend shall load within 3 seconds on a 4G mobile connection.

**NFR-PERF-04:** Progress updates shall be reflected in the frontend within 60 seconds of the Colab worker writing to Firestore.

### 4.2 Reliability

**NFR-REL-01:** The pipeline shall be resumable from checkpoint after any form of interruption (Colab disconnect, network failure, quota exhaustion).

**NFR-REL-02:** No video content shall be permanently lost due to processing failure. Input videos shall be retained in Drive until the creator manually deletes the project.

**NFR-REL-03:** Firestore writes shall use transactions where possible to prevent partial state corruption.

### 4.3 Accuracy

**NFR-ACC-01:** Importance detection false negative rate (important content classified as removable) shall trend toward 0% as the feedback system calibrates. Initial rate may be higher.

**NFR-ACC-02:** Transcription word error rate (WER) shall not exceed 15% on clear screen-recording audio using Whisper `medium`. This is acceptable for importance detection purposes.

**NFR-ACC-03:** When uncertain (importance score 0.3–0.7), the system shall default to keeping content 100% of the time.

### 4.4 Usability

**NFR-USE-01:** The frontend shall be fully functional on a mobile phone screen without horizontal scrolling.

**NFR-USE-02:** All creator interactions for review and feedback shall require no more than 15 minutes.

**NFR-USE-03:** Error messages shall be human-readable and include suggested recovery steps.

### 4.5 Maintainability

**NFR-MNT-01:** All configuration values (model size, retry counts, Firestore paths, Drive folder IDs) shall be stored in a single configuration file, not hardcoded.

**NFR-MNT-02:** The Colab notebook shall be structured as clearly labelled cells, one per processing stage, so individual stages can be re-run independently during debugging.

**NFR-MNT-03:** All style profile changes shall be logged with a timestamp and trigger reason.

### 4.6 Security

**NFR-SEC-01:** Firebase Firestore security rules shall restrict all reads and writes to the authenticated creator's Google account.

**NFR-SEC-02:** The Groq API key and Gmail credentials shall be stored as Colab secrets or environment variables, never hardcoded in the notebook.

**NFR-SEC-03:** No video content shall be transmitted to any third-party service except as described (Groq for transcript text only, never video frames).

---

## 5. Constraints

| ID | Constraint |
|----|-----------|
| CON-01 | Total infrastructure cost: ₹0 |
| CON-02 | Storage ceiling: 15GB Google Drive |
| CON-03 | Compute: Google Colab free tier (primary) |
| CON-04 | LLM: Free API tiers only (Groq, Gemini Flash) |
| CON-05 | Single user only |
| CON-06 | Output video format must be YouTube-compatible (MP4, H.264) |
| CON-07 | Input resolution: 1920×1050 (non-standard; must be handled without downscaling unless explicitly configured) |

---

## 6. External Interface Requirements

### 6.1 User Interfaces
Defined in `08_wireframes.md`. Mobile-first React frontend.

### 6.2 Hardware Interfaces
None (cloud-based processing). Local machine: any device with a modern web browser.

### 6.3 Software Interfaces

| Interface | Purpose | Protocol |
|-----------|---------|----------|
| Google Drive API v3 | File read/write | REST / OAuth 2.0 |
| Firebase Firestore | State management | Firebase SDK |
| Groq API | LLM inference | REST / API Key |
| Gemini API | LLM fallback | REST / API Key |
| Gmail SMTP | Email notifications | SMTP / App Password |
| Whisper | Transcription | Local Python library |
| FFmpeg | Video processing | CLI subprocess |

### 6.4 Communication Interfaces
All external communication over HTTPS. Firestore uses Firebase SDK with persistent connection. SMTP over port 587 (TLS).

---

*Document complete. See 04_system_architecture.md for architecture design.*
