# 29 — Folder Structure

**Document Type:** Folder Structure
**Version:** 1.0

---

## 1. Git Repository

```
ai-editor/
│
├── README.md                        -- Setup guide (first thing to read)
├── SETUP.md                         -- Detailed step-by-step setup
├── config.example.json              -- Config template (copy to Drive as config.json)
├── requirements.txt                 -- Python dependencies for Colab
├── firestore.rules                  -- Firebase security rules
├── firebase.json                    -- Firebase project config
├── .gitignore
│
├── frontend/                        -- React web application
│   ├── index.html
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── package.json
│   ├── .env.example                 -- Template for .env.local (do not commit .env.local)
│   └── src/
│       ├── main.jsx                 -- Entry point
│       ├── App.jsx                  -- Router + Auth wrapper
│       ├── firebase.js              -- Firebase initialization
│       │
│       ├── components/
│       │   ├── Layout/
│       │   │   ├── Header.jsx
│       │   │   └── BottomNav.jsx
│       │   ├── Dashboard/
│       │   │   ├── Dashboard.jsx
│       │   │   ├── ProjectCard.jsx
│       │   │   └── StorageBar.jsx
│       │   ├── Processing/
│       │   │   ├── ProcessingStatus.jsx
│       │   │   ├── CheckpointList.jsx
│       │   │   └── ProgressBar.jsx
│       │   ├── Review/
│       │   │   ├── ReviewScreen.jsx
│       │   │   ├── VideoPreview.jsx
│       │   │   ├── ShortsTab.jsx
│       │   │   ├── MetadataTab.jsx
│       │   │   └── ReportTab.jsx
│       │   ├── Feedback/
│       │   │   └── FeedbackPanel.jsx
│       │   ├── StyleProfile/
│       │   │   └── StyleProfileViewer.jsx
│       │   └── common/
│       │       ├── Button.jsx
│       │       ├── LoadingSpinner.jsx
│       │       └── ErrorMessage.jsx
│       │
│       ├── hooks/
│       │   ├── useProject.js        -- Firestore project listener
│       │   ├── useStyleProfile.js   -- Style profile reader
│       │   ├── useAuth.js           -- Firebase auth
│       │   └── useStorage.js        -- Drive storage estimate
│       │
│       └── utils/
│           ├── formatters.js        -- Time, duration formatters
│           └── constants.js         -- Stage names, progress map
│
├── colab/
│   └── ai_editor_worker.ipynb       -- The Colab processing notebook
│       -- Cells:
│       -- [1] Install dependencies
│       -- [2] Authentication (Drive + Firebase + API keys)
│       -- [3] Config loader
│       -- [4] Startup: check Firestore, load checkpoint
│       -- [5] Stage: Validation
│       -- [6] Stage: Transcription
│       -- [7] Stage: Activity Detection
│       -- [8] Stage: Importance Detection
│       -- [9] Stage: Cut Planning
│       -- [10] Stage: Zoom Planning
│       -- [11] Stage: Shorts Detection
│       -- [12] Stage: Metadata Generation
│       -- [13] Stage: Rendering
│       -- [14] Stage: Packaging
│       -- [15] Notification + Cleanup
│       -- [16] Polling Loop (for idle state)
│
├── pipeline/                        -- Python modules (importable from Colab)
│   ├── __init__.py
│   ├── models.py                    -- Dataclasses: Project, Segment, EditDecision, etc.
│   ├── config.py                    -- Config loader
│   ├── drive.py                     -- Drive API wrapper
│   ├── firestore_client.py          -- Firestore wrapper
│   ├── email_sender.py              -- Gmail SMTP
│   │
│   ├── stages/
│   │   ├── __init__.py
│   │   ├── validation.py
│   │   ├── transcription.py
│   │   ├── activity_detection.py
│   │   ├── importance_detection.py
│   │   ├── cut_planning.py
│   │   ├── zoom_planning.py
│   │   ├── shorts_detection.py
│   │   ├── metadata_generation.py
│   │   ├── rendering.py
│   │   └── packaging.py
│   │
│   ├── learning/
│   │   ├── __init__.py
│   │   ├── feedback_processor.py    -- Text analysis + signal extraction
│   │   ├── profile_updater.py       -- Parameter adjustment
│   │   ├── pattern_detector.py      -- Repeated feedback detection
│   │   └── reference_learner.py    -- Reference video style extraction
│   │
│   └── utils/
│       ├── ffmpeg_helpers.py
│       ├── checkpoint_manager.py
│       ├── llm_client.py            -- Groq + Gemini with fallback
│       └── retry.py                 -- Retry decorator
│
└── tests/
    ├── unit/
    │   ├── test_importance_detection.py
    │   ├── test_cut_planning.py
    │   ├── test_checkpoint_manager.py
    │   ├── test_style_profile.py
    │   └── test_feedback_processor.py
    ├── integration/
    │   └── test_pipeline_integration.py
    └── fixtures/
        ├── test_transcript.json
        ├── test_activity_windows.json
        └── test_style_profile.json
```

---

## 2. Google Drive Structure

```
MyDrive/
└── ai_editor/
    ├── config.json                  -- system config (from config.example.json)
    ├── logs/
    │   └── project_{id}.log
    ├── input/
    │   └── project_{id}/
    │       └── recording_01.mp4
    ├── checkpoints/
    │   └── project_{id}/
    │       ├── transcript.json
    │       ├── activity_windows.json
    │       ├── importance_scores.json
    │       ├── cut_plan.json
    │       ├── zoom_plan.json
    │       ├── shorts_plan.json
    │       ├── metadata.json
    │       └── render_chunk_*.mp4
    ├── output/
    │   └── project_{id}/
    │       ├── project_{id}.zip
    │       └── preview_720p.mp4
    └── reference/
        └── ref_{title}.mp4
```

