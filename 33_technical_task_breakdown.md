# 33 — Technical Task Breakdown

**Document Type:** Technical Task Breakdown
**Version:** 1.0

---

## Phase 1 — MVP

Tasks are ordered by dependency. Do not start a task until its dependencies are complete.

---

### Module 1: Infrastructure Setup

| Task ID | Task | Dependencies | Notes |
|---------|------|-------------|-------|
| T-INF-01 | Create Firebase project (Firestore + Auth) | None | One-time setup |
| T-INF-02 | Write and deploy Firestore security rules | T-INF-01 | Restrict to creator email |
| T-INF-03 | Create Google Drive folder structure + note folder IDs | None | One-time setup |
| T-INF-04 | Create config.example.json and config.json | T-INF-03 | Fill Drive folder IDs |
| T-INF-05 | Set up Colab Secrets (Groq, Gemini, Gmail, Firebase) | T-INF-01 | One-time per Colab account |
| T-INF-06 | Create Vercel project + connect GitHub repo | None | Frontend hosting |
| T-INF-07 | Set Vercel environment variables (Firebase config) | T-INF-01, T-INF-06 | |

---

### Module 2: Core Data Models

| Task ID | Task | Dependencies | Notes |
|---------|------|-------------|-------|
| T-MDL-01 | Implement `models.py` — all dataclasses | None | Project, Segment, EditDecision, etc. |
| T-MDL-02 | Implement `config.py` — config loader | T-MDL-01 | Read from Drive JSON |
| T-MDL-03 | Implement `drive.py` — Drive API wrapper | T-MDL-01 | upload, download, delete, list |
| T-MDL-04 | Implement `firestore_client.py` — Firestore wrapper | T-MDL-01, T-INF-01 | update_progress, mark_complete, etc. |
| T-MDL-05 | Implement `checkpoint_manager.py` | T-MDL-03, T-MDL-04 | save_checkpoint, load_checkpoint, validate |
| T-MDL-06 | Implement `retry.py` — retry decorator | None | Handles TransientError, ResourceError |
| T-MDL-07 | Implement `llm_client.py` — Groq + Gemini with fallback | T-MDL-02 | Single call interface, automatic fallback |
| T-MDL-08 | Implement `email_sender.py` — Gmail SMTP | T-MDL-02 | Success + failure templates |
| T-MDL-09 | Unit tests for all models + utilities | T-MDL-01 through T-MDL-08 | ~20 unit tests |

---

### Module 3: Processing Pipeline Stages

Each stage follows the same pattern:
1. Check if already checkpointed → load data → skip
2. Execute stage logic
3. Save checkpoint (Drive + Firestore)

| Task ID | Task | Dependencies | Est. Days |
|---------|------|-------------|-----------|
| T-STG-01 | `validation.py` — format check, duration check, storage check | T-MDL-03 | 1 |
| T-STG-02 | `transcription.py` — Whisper integration, multi-video, offset handling | T-MDL-05 | 2–3 |
| T-STG-03 | `activity_detection.py` — PyDub silence + OpenCV frame diff | T-MDL-05 | 2–3 |
| T-STG-04 | `importance_detection.py` — heuristics pass + LLM pass + composite score | T-STG-02, T-STG-03, T-MDL-07 | 3–4 |
| T-STG-05 | `cut_planning.py` — map importance + activity → edit decisions | T-STG-04 | 2 |
| T-STG-06 | `zoom_planning.py` — trigger phrases + cursor + frame activity | T-STG-02, T-STG-03 | 2 |
| T-STG-07 | `shorts_detection.py` — candidate scoring + self-containedness check | T-STG-04, T-MDL-07 | 2 |
| T-STG-08 | `metadata_generation.py` — titles, description, hashtags, chapters | T-STG-02, T-STG-05, T-MDL-07 | 2 |
| T-STG-09 | `rendering.py` — FFmpeg segment extraction + concat + Shorts + preview | T-STG-05, T-STG-06, T-STG-07 | 4–5 |
| T-STG-10 | `packaging.py` — ZIP build + Drive upload + input deletion | T-STG-08, T-STG-09 | 1 |
| T-STG-11 | Unit tests for stages 01–10 | All above | 2–3 |
| T-STG-12 | Integration test: full pipeline on 5-min test video | All above | 1–2 |

---

### Module 4: Colab Notebook Assembly

| Task ID | Task | Dependencies | Est. Days |
|---------|------|-------------|-----------|
| T-NB-01 | Cell 1: Installation + package pinning | None | 0.5 |
| T-NB-02 | Cell 2: Authentication (Drive + Firebase + APIs) | T-INF-05 | 0.5 |
| T-NB-03 | Cell 3: Config loader | T-MDL-02 | 0.5 |
| T-NB-04 | Cell 4: Startup logic — Firestore check + checkpoint load + resume/start | T-MDL-04, T-MDL-05 | 1 |
| T-NB-05 | Cells 5–14: One cell per stage (call stage module, handle errors, save checkpoint) | All T-STG tasks | 1 |
| T-NB-06 | Cell 15: Notification + cleanup | T-MDL-08 | 0.5 |
| T-NB-07 | Cell 16: Polling loop (idle state — wait for new jobs) | T-MDL-04 | 0.5 |
| T-NB-08 | Cell 17: Heartbeat thread | T-MDL-04 | 0.5 |
| T-NB-09 | Full notebook test: disconnect simulation + resume | All above | 1 |

---

### Module 5: Learning System (Basic)

| Task ID | Task | Dependencies | Est. Days |
|---------|------|-------------|-----------|
| T-LRN-01 | `feedback_processor.py` — LLM text parsing → structured signals | T-MDL-07 | 2 |
| T-LRN-02 | `profile_updater.py` — signal → parameter mapping + bounds enforcement | T-MDL-01 | 2 |
| T-LRN-03 | Firestore: feedback write + style profile read/write | T-MDL-04 | 1 |
| T-LRN-04 | Connect feedback submission → profile update (end-to-end) | T-LRN-01, T-LRN-02, T-LRN-03 | 1 |
| T-LRN-05 | Unit tests for feedback processor + profile updater | T-LRN-01, T-LRN-02 | 1 |

---

### Module 6: Frontend

| Task ID | Task | Dependencies | Est. Days |
|---------|------|-------------|-----------|
| T-FE-01 | Vite + React + Tailwind + Firebase SDK setup | T-INF-06 | 0.5 |
| T-FE-02 | Firebase Auth (Google sign-in + protected routes) | T-INF-01, T-FE-01 | 1 |
| T-FE-03 | `useProject.js` hook — Firestore onSnapshot listener | T-MDL-04, T-FE-01 | 1 |
| T-FE-04 | Dashboard screen — project state display, "New Project" button | T-FE-03 | 1–2 |
| T-FE-05 | Processing status screen — progress bar, checkpoint list, retry count | T-FE-03 | 1 |
| T-FE-06 | Project creation form — name input, Drive file picker integration | T-FE-03 | 1–2 |
| T-FE-07 | Review screen: video tab — 720p preview embed, download link | T-FE-03 | 1 |
| T-FE-08 | Review screen: Shorts tab — list + preview links | T-FE-03 | 1 |
| T-FE-09 | Review screen: metadata tab — titles, description, hashtags, chapters | T-FE-03 | 1 |
| T-FE-10 | Review screen: report tab — edit decisions display | T-FE-03 | 0.5 |
| T-FE-11 | Feedback panel — rating slider + text area + submit | T-LRN-03 | 1 |
| T-FE-12 | Storage usage indicator in UI | T-MDL-03 | 0.5 |
| T-FE-13 | Failure screen — error display + resume/delete actions | T-FE-03 | 0.5 |
| T-FE-14 | Mobile responsiveness audit + fixes | All FE tasks | 1 |
| T-FE-15 | Deploy to Vercel + verify on physical phone | T-INF-06 | 0.5 |

---

### Module 7: End-to-End Verification

| Task ID | Task | Dependencies | Est. Days |
|---------|------|-------------|-----------|
| T-E2E-01 | Run acceptance criteria AC-01 through AC-05 | All modules | 1 |
| T-E2E-02 | Run AC-06 through AC-12 | All modules | 1 |
| T-E2E-03 | Phone review flow test on real device | T-FE-14 | 0.5 |
| T-E2E-04 | Second end-to-end run on different recording | All | 1 |
| T-E2E-05 | Document any bugs found; fix P0 bugs | All | variable |

---

## Phase 2 — Learning Maturity

| Task ID | Task | Est. Days |
|---------|------|-----------|
| T-P2-01 | `reference_learner.py` — batch processing + style metric extraction | 5–7 |
| T-P2-02 | Reference learning UI flow in frontend | 2 |
| T-P2-03 | `pattern_detector.py` — feedback history analysis | 3 |
| T-P2-04 | Separate learning models (refactor profile into sections) | 3–4 |
| T-P2-05 | Style profile display screen in frontend | 2 |
| T-P2-06 | Thumbnail prompt generation in metadata stage | 1 |
| T-P2-07 | Audio normalization in rendering stage | 1 |

---

## Phase 3 — Quality Polish

| Task ID | Task | Est. Days |
|---------|------|-----------|
| T-P3-01 | Gemini Flash vision integration for zoom region detection | 5–7 |
| T-P3-02 | Render chunk resume within rendering stage | 4–5 |
| T-P3-03 | SRT subtitle generation from Whisper timestamps | 2 |
| T-P3-04 | Burnt-in subtitle option for Shorts | 2 |
| T-P3-05 | LLM-scored Shorts detection (replace heuristic scoring) | 3–4 |

---

## Dependency Graph (Phase 1 Critical Path)

```
T-INF-01 → T-INF-02 → T-INF-05 → T-NB-02
T-INF-03 → T-INF-04 → T-MDL-02 → T-NB-03
T-MDL-01 → T-MDL-03 → T-STG-01
         → T-MDL-04 → T-STG-stages
         → T-MDL-05 → T-STG-stages
T-STG-01 → T-STG-02 → T-STG-04 → T-STG-05 → T-STG-09 → T-STG-10
T-STG-02 → T-STG-06 → T-STG-09
T-STG-03 → T-STG-04
T-STG-04 → T-STG-07 → T-STG-09
T-STG-08 → T-STG-10
All STG → T-NB-01..09 → T-E2E-01..05
```

---

*Document complete. See 34_estimation_and_complexity.md for time estimates.*
