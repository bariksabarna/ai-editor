# AI Editor — Personal AI Editing Assistant

> **Automatically edits your coding tutorial videos overnight.**  
> You upload raw recordings. It transcribes, scores importance, cuts dead time, speeds up slow parts, generates Shorts, writes YouTube metadata, and emails you when it's done.

---

## How It Works

```
Raw recording → Colab Worker → Edited video + Shorts + Metadata + ZIP → Email notification
```

1. Upload raw `.mp4` files to Google Drive
2. Create a project in the web app
3. Open the Colab notebook and click **Run All**
4. Walk away — Colab processes in the background
5. Get an email when your video is ready
6. Review, rate, and download from the web app

---

## Quick Start

### Prerequisites

| Requirement | Notes |
|---|---|
| Google Account | With Google Drive storage |
| Firebase Project | Free Spark plan is sufficient |
| Groq API Key | Free tier: [console.groq.com](https://console.groq.com) |
| Gemini API Key | Free tier: [aistudio.google.com](https://aistudio.google.com) |
| Gmail App Password | For email notifications |

### 1 — Firebase Setup

```bash
npm install -g firebase-tools
firebase login
firebase projects:create YOUR_PROJECT_ID
firebase init firestore   # select your project
firebase deploy --only firestore:rules
```

Download `firebase-service-account.json` from Firebase Console → Project Settings → Service Accounts.

### 2 — Configure

```bash
cp config.example.json config.json
# Edit config.json with your Drive folder IDs, Firebase project ID, Gmail address
```

Upload `config.json` and `firebase-service-account.json` to **Google Drive** at:
```
MyDrive/ai_editor/config.json
MyDrive/ai_editor/firebase-service-account.json
```

### 3 — Google Drive Folder Structure

Create these folders in Drive and copy their IDs into `config.json`:

```
MyDrive/ai_editor/
├── input/          ← upload raw .mp4 files here
├── checkpoints/    ← auto-managed by worker
├── output/         ← edited ZIPs appear here
├── logs/           ← auto-managed
└── reference/      ← optional reference videos for style learning
```

### 4 — Deploy Web App

```bash
cd frontend
cp .env.example .env.local
# Fill in your Firebase config values
npm install
npm run dev           # local development
npm run build         # production build
```

### 5 — Open the Colab Notebook

1. Upload `colab/ai_editor_worker.ipynb` to [Google Colab](https://colab.research.google.com)
2. Enable GPU: **Runtime → Change runtime type → T4 GPU**
3. Add Colab Secrets (🔑 sidebar icon):
   - `GROQ_API_KEY`
   - `GEMINI_API_KEY`
   - `GMAIL_APP_PASSWORD`
4. Update `REPO_URL` in Cell 3 to your GitHub repo URL
5. Click **Runtime → Run All**

---

## Architecture

```
Web App (React + Firebase) ←──────────────────────────┐
     │                                                 │
     │ Creates project in Firestore                    │
     ▼                                                 │
Firestore (state, progress, style profile)             │ Real-time updates
     │                                                 │
     │ Worker polls for pending projects               │
     ▼                                                 │
Colab Worker (Python) ─── runs pipeline ─────────────►│
     │                                                 │
     ▼                                                 │
Google Drive (videos, checkpoints, output ZIP)         │
```

### Pipeline Stages

| Stage | What It Does |
|---|---|
| Validation | Verifies files exist on Drive, checks storage, downloads videos |
| Transcription | Whisper large-v3 (GPU) or medium (CPU), multi-file offset alignment |
| Activity Detection | Audio RMS + frame-diff visual scoring in 0.5s windows |
| Importance Detection | Heuristic pre-pass + LLM batch scoring (Groq → Gemini fallback) |
| Cut Planning | Maps importance scores to keep/speed/remove decisions, enforces silence threshold |
| Zoom Planning | Trigger-phrase detection + motion centroid for camera zoom |
| Shorts Detection | Greedy non-overlapping 30–90s interval selection + 9:16 crop |
| Metadata Generation | LLM-generated titles (3 options), description, 15–20 hashtags, chapters |
| Rendering | FFmpeg segment rendering with speed-up, zoom, 1080p padding |
| Packaging | ZIP creation, Drive upload, edit report markdown |

### Key Invariants (Never Violated)

- **Segments with importance score 0.3–0.7 are ALWAYS kept** (`should_keep`)
- `importance_keep_threshold` can never be raised above 0.5 by learning
- `preserve_uncertain_content` is permanently `true`

---

## Style Learning

The system learns your editing preferences from your ratings:

- Rate output 1–10 after each video
- Add specific feedback: *"The explanation at 8:30 was cut too aggressively"*
- The system adjusts silence thresholds, speed multipliers, and zoom frequency
- All adjustments are clamped to safe parameter bounds (see `12_style_profile_design.md`)

---

## Repository Structure

```
├── colab/                    # Colab processing notebook
├── pipeline/                 # Python pipeline modules
│   ├── stages/               # Individual processing stages
│   ├── learning/             # Style profile learning engine
│   └── utils/                # Shared utilities
├── frontend/                 # React web application
├── tests/                    # Unit tests + fixtures
├── config.example.json       # Configuration template
├── firestore.rules           # Firebase security rules
└── requirements.txt          # Python dependencies
```

---

## Documentation Index

| Doc | Description |
|---|---|
| `06_lld.md` | Low-level design: all algorithms |
| `09_database_schema.md` | Firestore collection schemas |
| `12_style_profile_design.md` | Style profile parameters and bounds |
| `13_checkpoint_recovery_system.md` | Checkpoint/recovery strategy |
| `19_failure_handling_strategy.md` | Error handling and retry logic |
| `22_testing_strategy.md` | Testing strategy and regression suite |
| `SETUP.md` | Detailed step-by-step setup guide |
