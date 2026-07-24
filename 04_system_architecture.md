# 04 — System Architecture

**Document Type:** System Architecture
**Version:** 1.0
**Status:** Approved

---

## 1. Architecture Philosophy

The fundamental challenge of this project is building a reliable, long-running, AI-powered processing pipeline at ₹0. This forces an architecture where:

1. There is no persistent server (servers cost money)
2. Compute is borrowed from Google Colab (free, ephemeral, interruptible)
3. State is shared through a persistent data store (Firebase Firestore — free tier)
4. Files are stored on Google Drive (free, slow, reliable enough)
5. The frontend is static and hosted for free (Vercel)

The key insight that makes this work:

> **Google Drive + Firebase Firestore act as the nervous system. The Colab worker is a stateless compute agent that polls for work and writes progress back. The frontend is a read-only observer of Firestore state.**

This means the system survives Colab disconnects gracefully. When Colab restarts, it reads Firestore, finds the last checkpoint, and continues. The frontend always shows accurate state because it watches Firestore in real time.

---

## 2. High-Level System Diagram

```mermaid
graph TB
    subgraph Creator["Creator's Devices"]
        Phone["📱 Phone\n(Review / Rate / Download)"]
        Laptop["💻 Laptop\n(Upload / Start Colab)"]
    end

    subgraph Frontend["Frontend — Vercel (Free Hosting)"]
        WebApp["React Web App\nPhone-first UI"]
    end

    subgraph StateLayer["State Layer — Firebase (Free Tier)"]
        Firestore["Firestore\nJob State · Progress\nCheckpoints · Profile\nFeedback"]
    end

    subgraph Storage["Storage — Google Drive (15GB Free)"]
        DriveInput["📁 /input\nRaw Videos"]
        DriveOutput["📁 /output\nZIP · Previews"]
        DriveCheck["📁 /checkpoints\nStage Data Files"]
        DriveRef["📁 /reference\nTemp Reference Videos"]
    end

    subgraph Compute["Compute — Google Colab (Free Tier)"]
        ColabWorker["🔁 Colab Worker\nPolling Loop\n(runs as Colab notebook)"]
        
        subgraph Pipeline["Processing Pipeline"]
            Whisper["🎙️ Whisper\nTranscription"]
            LLM["🧠 Groq / Gemini\nImportance Detection\nMetadata Generation"]
            FFmpeg["🎬 FFmpeg\nCut · Zoom · Speed\nRender · Shorts"]
            Activity["👁️ Activity Detector\nFrame Diff · Audio Analysis"]
        end
    end

    subgraph Email["Notifications"]
        SMTP["📧 Gmail SMTP\nSuccess / Failure Emails"]
    end

    Phone --> WebApp
    Laptop --> WebApp
    Laptop --> DriveInput

    WebApp <--> Firestore
    WebApp --> DriveOutput

    ColabWorker --> Firestore
    ColabWorker --> DriveInput
    ColabWorker --> DriveOutput
    ColabWorker --> DriveCheck
    ColabWorker --> DriveRef
    ColabWorker --> SMTP

    Whisper --> ColabWorker
    LLM --> ColabWorker
    FFmpeg --> ColabWorker
    Activity --> ColabWorker
```

---

## 3. Component Architecture

### 3.1 Frontend (React, Vercel)

**Responsibilities:**
- Display current project state from Firestore (real-time listener)
- Show processing stage, progress %, estimated time, retry count
- Display video preview (720p from Drive) and metadata for review
- Accept feedback rating and text
- Trigger project start (writes to Firestore)
- Trigger project delete (calls Firebase Function or direct Firestore write)
- Display current style profile

**Key Design Decisions:**
- No backend API calls — frontend reads Firestore directly using Firebase SDK
- Drive video previews served via Drive's direct link (720p preview file)
- Static SPA deployed to Vercel — zero server cost
- Firebase Authentication (Google OAuth) to protect the creator's data

---

### 3.2 Firebase Firestore (State Layer)

**Responsibilities:**
- Persisting project state and all metadata
- Real-time progress updates (Colab writes, frontend listens)
- Style profile storage
- Feedback history
- Checkpoint metadata (which stages are complete)

**Key Design Decisions:**
- Used as the communication channel between frontend and Colab worker
- Colab polls Firestore every 30 seconds for new jobs when idle
- Colab writes progress every stage and periodically within long stages
- Free tier: 50K reads/day, 20K writes/day — sufficient for one user

---

### 3.3 Google Drive (File Storage)

**Responsibilities:**
- Storing raw input video files (temporary, deleted after processing)
- Storing checkpoint data files (stage outputs as pickle/JSON)
- Storing output ZIP and preview files
- Temporarily storing reference videos during learning

**Key Design Decisions:**
- Drive is the only storage that can hold GB-scale files at zero cost
- All large binary data (videos, audio, checkpoint blobs) lives in Drive
- Firestore holds only metadata and small structured data (< 1MB per document)
- Drive folder structure is fixed (defined in `18_storage_strategy.md`)

---

### 3.4 Colab Worker (Processing Engine)

**Responsibilities:**
- Polling Firestore for pending jobs
- Executing the multi-stage processing pipeline
- Writing checkpoints to Firestore (stage flags) and Drive (stage data)
- Calling Whisper, LLM APIs, FFmpeg, and activity detection
- Updating progress in Firestore
- Sending email notifications on completion/failure
- Running the reference learning pipeline when triggered

**Key Design Decisions:**
- Implemented as a Jupyter notebook with clear cell-per-stage structure
- On startup: checks Firestore for current project, loads last checkpoint, resumes
- Poll interval: 30 seconds when idle, 0 seconds when actively processing
- Sessions may disconnect — resumability is the primary reliability mechanism
- GPU used for Whisper when available; CPU fallback for all operations
- LLM calls go to Groq API (transcript text only — no video/audio sent externally)

---

### 3.5 AI Model Stack

```
Transcription:     OpenAI Whisper (open source, runs on Colab)
                   Model: medium (default), large-v3 (if T4 GPU available)

Importance:        Groq API → llama-3.1-70b-versatile (primary)
                   Gemini Flash API (fallback if Groq quota exhausted)
                   Heuristics layer (tertiary, always runs first)

Metadata:          Same LLM stack as importance detection

Zoom Detection:    Heuristics + cursor tracking + frame analysis (no external AI)

Activity:          PyDub (audio silence detection)
                   OpenCV (frame difference analysis)
                   No external service
```

---

## 4. Data Flow Diagram

```mermaid
sequenceDiagram
    participant C as Creator (Phone/Laptop)
    participant FE as Frontend (Vercel)
    participant FS as Firestore
    participant CL as Colab Worker
    participant DR as Google Drive
    participant LLM as Groq/Gemini API
    participant EM as Gmail SMTP

    Note over C,EM: Project Initiation
    C->>DR: Upload raw videos to /input folder
    C->>FE: Click "Start Processing"
    FE->>FS: Write job document {status: pending, videos: [...]}

    Note over CL,FS: Worker Pickup
    CL->>FS: Poll (every 30s): any pending jobs?
    FS-->>CL: Yes — job {id, videos, last_checkpoint: null}
    CL->>FS: Update {status: processing, stage: transcription}

    Note over CL,DR: Stage 1 — Transcription
    CL->>DR: Download input videos
    CL->>CL: Run Whisper locally
    CL->>DR: Save transcript.json to /checkpoints
    CL->>FS: Mark transcription complete, progress: 15%

    Note over CL,LLM: Stage 2 — Importance Detection
    CL->>LLM: Send transcript segments + system prompt
    LLM-->>CL: Importance scores per segment
    CL->>DR: Save importance_scores.json to /checkpoints
    CL->>FS: Mark importance complete, progress: 30%

    Note over CL,DR: Stage 3 — Cut/Zoom Planning
    CL->>CL: Run activity detection (PyDub + OpenCV)
    CL->>CL: Generate cut plan + zoom plan
    CL->>DR: Save cut_plan.json, zoom_plan.json
    CL->>FS: Mark planning complete, progress: 45%

    Note over CL,LLM: Stage 4 — Shorts + Metadata
    CL->>LLM: Shorts detection + metadata generation
    LLM-->>CL: Shorts timestamps, titles, descriptions, tags
    CL->>DR: Save shorts_plan.json, metadata.json
    CL->>FS: Mark metadata complete, progress: 60%

    Note over CL,DR: Stage 5 — Rendering
    CL->>CL: FFmpeg render (edited video + shorts + preview)
    CL->>FS: Progress updates during render (60% → 90%)
    CL->>DR: Upload edited_video.mp4, shorts/, preview_720p.mp4

    Note over CL,DR: Stage 6 — Packaging
    CL->>CL: Build ZIP archive
    CL->>DR: Upload project.zip to /output
    CL->>DR: Delete raw input videos
    CL->>FS: Update {status: completed, progress: 100%}

    Note over CL,EM: Notification
    CL->>EM: Send "Project Ready" email with Drive link
    EM-->>C: Email delivered

    Note over C,FE: Review and Download
    C->>FE: Open review page
    FE->>FS: Read project metadata
    FE->>DR: Stream preview_720p.mp4
    C->>FE: Rate output + feedback text
    FE->>FS: Save feedback document
    C->>DR: Download project.zip
    C->>FE: Click Delete
    FE->>FS: Delete project documents
    FE->>DR: Delete output files
```

---

## 5. Checkpoint Recovery Flow

```mermaid
flowchart TD
    Start([Colab Worker Starts]) --> PollFS{Check Firestore\nfor active job}
    PollFS -- No job --> Wait[Wait 30s] --> PollFS
    PollFS -- Job found --> ReadCP{Read last\ncompleted checkpoint}

    ReadCP -- No checkpoint --> Stage1[Stage 1: Transcription]
    ReadCP -- Transcription done --> Stage2[Stage 2: Importance Detection]
    ReadCP -- Importance done --> Stage3[Stage 3: Cut/Zoom Planning]
    ReadCP -- Planning done --> Stage4[Stage 4: Shorts + Metadata]
    ReadCP -- Metadata done --> Stage5[Stage 5: Rendering]
    ReadCP -- Rendering done --> Stage6[Stage 6: Packaging]
    ReadCP -- Packaging done --> Complete[Already Complete]

    Stage1 --> S1OK{Success?}
    S1OK -- Yes --> SaveCP1[Save Checkpoint] --> Stage2
    S1OK -- No --> Retry1{Retry < 3?}
    Retry1 -- Yes --> Stage1
    Retry1 -- No --> Fail[Send Failure Email\nSet status: failed\nHalt]

    Stage2 --> S2OK{Success?}
    S2OK -- Yes --> SaveCP2[Save Checkpoint] --> Stage3
    S2OK -- No --> Retry2{Retry < 3?}
    Retry2 -- Yes --> Stage2
    Retry2 -- No --> Fail

    Stage3 --> SaveCP3[Save Checkpoint] --> Stage4
    Stage4 --> SaveCP4[Save Checkpoint] --> Stage5
    Stage5 --> SaveCP5[Save Checkpoint] --> Stage6
    Stage6 --> SendEmail[Send Success Email] --> SetComplete[Set status: completed]
```

---

## 6. Technology Stack Summary

| Layer | Technology | Hosting | Cost |
|-------|-----------|---------|------|
| Frontend | React + Vite + TailwindCSS | Vercel | Free |
| State / Realtime | Firebase Firestore | Google Firebase (Spark) | Free |
| Auth | Firebase Auth (Google) | Google Firebase | Free |
| File Storage | Google Drive API v3 | Google | Free (15GB) |
| Compute | Google Colab (Jupyter Notebook) | Google | Free |
| Transcription | OpenAI Whisper (open source) | Runs on Colab | Free |
| LLM (Primary) | Groq API — llama-3.1-70b | Groq | Free tier |
| LLM (Fallback) | Gemini 1.5 Flash API | Google | Free tier |
| Video Processing | FFmpeg | Runs on Colab | Free |
| Audio Analysis | PyDub | Runs on Colab | Free |
| Activity Detection | OpenCV | Runs on Colab | Free |
| Email | Gmail SMTP | Google | Free |

---

## 7. Colab Session Management Strategy

The biggest architectural challenge is Colab's session limits. The strategy:

**On every session start:**
1. Install dependencies (cached in Drive to speed up)
2. Mount Google Drive
3. Authenticate with Firebase and Groq
4. Check Firestore for active job
5. Load last checkpoint
6. Resume processing

**During processing:**
- Write Firestore checkpoint every stage completion
- Write Drive checkpoint files every stage
- Within long stages (rendering): write periodic progress to Firestore so frontend shows live progress

**On disconnect:**
- Creator opens notebook
- Clicks "Run All"
- System auto-resumes from checkpoint within ~5 minutes

**Colab keep-alive:**
- The notebook includes a lightweight heartbeat cell that writes a timestamp to Firestore every 10 minutes
- This prevents Colab from timing out due to perceived inactivity during long CPU-only stages

---

## 8. Storage Budget Estimate

| Item | Estimated Size | Duration |
|------|---------------|---------|
| Raw input (2-hour, 1920×1050) | 3–8 GB | Deleted after processing |
| Checkpoint files | 50–200 MB | Deleted after project complete |
| Edited video (full quality) | 1–4 GB | Until creator deletes |
| Preview 720p | 200–500 MB | Until creator deletes |
| Shorts (5–10 clips) | 200–800 MB | Until creator deletes |
| ZIP archive | 1.5–5 GB | Until creator deletes |
| Style profile | < 1 MB | Persistent |

**Critical constraint:** During active processing, raw input + checkpoint + output may simultaneously occupy 5–14 GB. This fits within 15GB only if no other large files exist in Drive. Storage management is a first-class concern.

---

*Document complete. See 05_hld.md for component-level design.*
