# 07 — User Flow

**Document Type:** User Flow
**Version:** 1.0

---

## 1. Primary Flow — Process a New Video

```
START
  │
  ▼
[1] Creator uploads raw video files to Google Drive
    /ai_editor/input/ folder
    (from laptop or desktop — large files, not from phone)
  │
  ▼
[2] Creator opens the web app (phone or desktop)
    App shows: "No active project" state
  │
  ▼
[3] Creator clicks "New Project"
    → Enters project name
    → Selects uploaded files from Drive (via picker)
    → App writes job document to Firestore (status: pending)
  │
  ▼
[4] Creator clicks "Open Colab Notebook"
    → Direct link opens the processing notebook
    → Creator clicks "Run All"
    → Colab starts, finds pending job in Firestore
  │
  ▼
[5] Creator leaves
    (closes laptop, goes about their day)
  │
  ▼
[6] Colab Worker processes in background
    → Transcription
    → Importance detection
    → Cut/Zoom planning
    → Shorts detection
    → Metadata generation
    → Rendering
    → Packaging
    → Upload ZIP to Drive
  │
  ▼
[7] Creator receives email: "Your video is ready"
    Includes: project name, total time, shorts count, review link
  │
  ▼
[8] Creator opens web app on phone
    → Review screen shows:
       - Video preview (720p, streamable)
       - Shorts list (tap to preview)
       - Title options
       - Description
       - Hashtags
       - Chapter markers
       - Edit decisions report
  │
  ▼
[9] Creator rates the output (1-10) + optional feedback text
    → Submits rating
    → System saves feedback, queues style profile update
  │
  ▼
[10] Creator downloads ZIP
     → Single tap → Drive download link
  │
  ▼
[11] Creator clicks "Delete Project"
     → Confirms deletion
     → All Drive files deleted, Firestore records cleared
     → Returns to "No active project" state
  │
  ▼
END
```

---

## 2. Colab Disconnect Recovery Flow

```
[Processing in progress]
  │
  ▼
[Colab disconnects — session timeout, network issue, etc.]
  │
  ▼
[Creator is notified via Firestore state — frontend shows "Paused at [stage]"]
  │
  ▼
[Creator reopens Colab notebook]
  │
  ▼
[Clicks "Run All"]
  │
  ▼
[Worker startup: reads Firestore → finds project in 'processing' state]
  │
  ▼
[Loads checkpoint: last completed stage = e.g., 'importance_detection']
  │
  ▼
[Resumes from 'cut_planning' stage]
  │
  ▼
[Processing continues normally]
```

---

## 3. Failure Recovery Flow

```
[Stage fails 3 times]
  │
  ▼
[System sends failure email with: stage name, error, last checkpoint]
  │
  ▼
[Project status set to 'failed' in Firestore]
  │
  ▼
[Frontend shows failure state with error description]
  │
  ▼
[Creator reads error — diagnoses issue]
  │
  ├──► [Fix is in config] → Edit config.json in Drive → Click "Resume" in app
  │
  ├──► [Colab quota exhausted] → Wait until next day → Click "Resume" in app
  │
  └──► [Unfixable error] → Click "Delete Project" → Start fresh
```

---

## 4. Reference Learning Flow (Phase 2)

```
[Creator identifies ~10 reference YouTube videos]
  │
  ▼
[Downloads videos to Drive /reference/ folder]
  │
  ▼
[Opens app → navigates to "Style Settings" → "Reference Learning"]
  │
  ▼
[Selects reference videos from Drive picker]
  │
  ▼
[Clicks "Start Reference Learning"]
  │
  ▼
[Colab runs reference learning pipeline]
  │
  ▼
[Style profile updated with baseline parameters]
  │
  ▼
[Reference videos deleted from Drive]
  │
  ▼
[App shows: "Style profile updated — reference learning complete"]
```

---

## 5. Feedback Submission Flow

```
[Review screen visible]
  │
  ▼
[Creator rates output: 1–10]
  │
  ▼
[Optional: types specific feedback]
  Examples:
  - "Too many cuts in the explanation part"
  - "Short #2 was great, make more like that"
  - "Titles feel too clickbaity"
  │
  ▼
[Submits feedback]
  │
  ▼
[Firestore: saves feedback record]
[Learning engine: analyzes feedback, updates style profile]
[Firestore: logs style profile change]
  │
  ▼
[App confirms: "Feedback saved. Style profile updated."]
```

---

## 6. State Transition Diagram

```
         New Project
              │
              ▼
         [PENDING] ──────────────► [FAILED]
              │                        ▲
         Colab picks up                │ 3x retry
              │                        │
              ▼                        │
        [PROCESSING] ─── stage fail ───┘
              │
         All stages complete
              │
              ▼
        [COMPLETED]
              │
         Creator deletes
              │
              ▼
         [DELETED]
```

