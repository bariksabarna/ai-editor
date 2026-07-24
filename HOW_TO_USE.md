# 📖 HOW_TO_USE.md — User Guide & AI Training Workflow

This guide details the complete end-to-end operational workflow for editing coding videos and training your personalized AI editing style profile.

---

## 🔄 End-to-End Workflow Overview

```
┌─────────────────┐       ┌─────────────────┐       ┌─────────────────┐
│  1. Upload Raw  │ ────► │ 2. Create Proj  │ ────► │ 3. Run Worker   │
│   Video to Drive│       │   in Web Dashboard│     │   on Google Colab│
└─────────────────┘       └─────────────────┘       └─────────────────┘
                                                             │
                                                             ▼
┌─────────────────┐       ┌─────────────────┐       ┌─────────────────┐
│ 6. AI Learns &  │ ◄──── │ 5. Submit 1-10  │ ◄──── │ 4. Review Video │
│  Updates Style  │       │   Rating & Notes│       │  Shorts & Meta  │
└─────────────────┘       └─────────────────┘       └─────────────────┘
```

---

## 🎬 Step-by-step Guide

### Step 1: Upload Raw Recording to Google Drive
1. Record your unedited screen / webcam tutorial (e.g. OBS, ScreenFlow, QuickTime).
2. Upload the raw `.mp4` video file into your Google Drive folder:
   `MyDrive/ai_editor/input/recording_01.mp4`
3. *Note*: You can upload multiple input files if your tutorial spans multiple recordings.

---

### Step 2: Create a Project in the Web Dashboard
1. Open your Web Dashboard (`http://localhost:5173` or your hosted web app URL).
2. Click **+ New Project**.
3. Enter your Project Name (e.g. `Building FastAPI Chatbot`).
4. (Optional) Enter the specific filename in your input folder (`recording_01.mp4`). If left empty, the pipeline automatically processes all `.mp4` files in `MyDrive/ai_editor/input/`.
5. Click **🚀 Start Pipeline**.
   - A new project document is created in Firestore with status `pending`.

---

### Step 3: Start the Autonomous Cloud Worker (Google Colab)
1. Open your `ai_editor_worker.ipynb` in [Google Colab](https://colab.research.google.com).
2. Ensure GPU runtime is active (**Runtime → Change runtime type → T4 GPU**).
3. Click **Runtime → Run All**.
4. The worker executes:
   - Cell 1: Installs dependencies and FFmpeg.
   - Cell 2: Authenticates Drive & Firestore, loads Colab Secrets into environment.
   - Cell 3: Syncs repository code and `config.json`.
   - Cell 4–5: Finds your `pending` project and executes the 10 processing stages.
   - Cell 6: Enters continuous polling mode, checking Firestore every 30 seconds for new projects.

> 💡 **Tip:** Once Cell 6 is running, you can close your browser tab or laptop lid. Google Colab will continue running autonomously in the cloud for up to 8–12 hours.

---

### Step 4: Monitor Stage Progress & Handle Failures

#### Real-time Progress Tracking:
On your web dashboard, click on your project to open the **Processing View**:
- **Progress Bar**: Displays total percent completion (0% to 100%).
- **Stage Checklist**: Real-time indicators for all 10 stages:
  - `✓` **Validation**: Verifies video files, checks Drive storage margins.
  - `✓` **Transcription**: Speech-to-text with word timings using OpenAI Whisper GPU.
  - `✓` **Activity Detection**: Audio RMS volume & OpenCV visual screen motion.
  - `✓` **Importance Detection**: LLM relevance scoring (Groq Llama 3.1 70B / Gemini).
  - `✓` **Cut Planning**: Maps scores to keep/speed/remove edit decisions.
  - `✓` **Zoom Planning**: Detects trigger phrases ("look at this") + cursor centroids.
  - `✓` **Shorts Detection**: Extracts 30–90s high-value vertical highlights.
  - `✓` **Metadata Generation**: Generates SEO titles, description, hashtags, and chapters.
  - `✓` **Rendering**: FFmpeg re-encoding with speed-ups, zooms, and 1080p padding.
  - `✓` **Packaging**: Creates output ZIP package and uploads to Google Drive.

#### Automatic Stage Checkpoints & Recovery:
If processing halts due to an external network glitch or Colab disconnection:
1. Every completed stage saves a JSON checkpoint to `MyDrive/ai_editor/checkpoints/`.
2. Re-open the web app and click **↩ Resume from Checkpoint** (or re-run Colab).
3. The pipeline will automatically resume from the exact last saved stage without re-transcribing or re-analyzing earlier work.

#### Email Notification:
When rendering completes, you will receive an automated email:
> **Subject**: `[AI Editor] Project Completed: Building FastAPI Chatbot`  
> **Body**: Detailed summary with direct links to your edited video, Shorts, and ZIP bundle on Google Drive.

---

### Step 5: Review Rendered Assets

Open the **Review View** in your Web Dashboard:

1. **🎥 Video Tab**:
   - Stream pre-edited video directly from Google Drive.
   - View cut efficiency metrics: e.g. *Original: 1h 22m → Edited: 45m 17s (45% cut)*.
   - Click **📥 Download Full Quality Package (.zip)**.
2. **📱 Shorts Tab**:
   - Preview extracted vertical (9:16) short clips (30–90s).
   - View auto-generated titles for each Short.
   - Download individual Shorts for YouTube Shorts, TikTok, or Instagram Reels.
3. **📝 Metadata Tab**:
   - Copy high-converting YouTube Title options (Educational/Direct).
   - Copy optimized Description, Chapter Timestamps, and 15–20 Hashtags.
4. **📊 Edit Report Tab**:
   - Inspect specific timestamps where silence was cut, code typing was sped up (e.g. 3x–6x), or zoom-ins occurred.

---

### Step 6: Train Your AI Style Profile (Feedback Loop)

The system includes a self-tuning **AI Learning Engine** that learns your personal editing preferences over time.

#### How to Submit Feedback:
1. In the Review View, click **★ Rate & Feedback**.
2. Select a Quality Rating from **1 to 10**.
3. (Optional) Enter specific observations:
   - *Example:* `"Cut silence at 08:30 was a bit too aggressive. Short #2 was perfect. Keep code typing at 2x instead of 4x."`
4. Click **✨ Submit Feedback & Calibrate AI**.

#### How the AI Learning Engine Works:
- **Parameter Bounds & Clamping**: Feedback updates your style parameters stored in Firestore (`style_profile/current`).
- **Adjustments Made**:
  - If rating < 6 due to over-editing → `importance_keep_threshold` lowers (keeps more content).
  - If rating < 6 due to slow pacing → `min_silence_remove_seconds` decreases (cuts shorter silences).
  - Speed-up multipliers adjust incrementally based on feedback.
- **Immutable Safety Invariants (Never Violated)**:
  - Importance scores between `0.3` and `0.7` are **permanently protected** as `should_keep`.
  - `importance_keep_threshold` is capped at a maximum of `0.5` to prevent aggressive cuts.
  - `preserve_uncertain_content` remains permanently `true`.

View your updated AI profile anytime by navigating to the **Style Profile** tab in the web dashboard navigation bar.
