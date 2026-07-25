# 🛠️ AI Editor V2 — Setup & Deployment Guide

Welcome to **AI Editor V2**. This guide details how to set up, host, and run the entire video editing platform **100% free** using Google Cloud ecosystem services (Google Colab T4 GPU, Firebase, and Google Drive).

---

## 💻 Hardware Requirements & Safety Advice

### Can I test/run this on my laptop?
> **Laptop Specs:** Intel Core i3 (8th Gen), 8 GB RAM, 256 GB SSD, Integrated Graphics (No dedicated GPU).

**Recommendation:** **DO NOT run model inference or video rendering locally on your laptop.**
* **Local LLM (Qwen 2.5 7B):** Requires ~14 GB of VRAM. Loading this on an integrated GPU/CPU with 8 GB RAM will crash your system due to Out-Of-Memory (OOM).
* **Video Rendering (FFmpeg 1080p):** Heavy CPU rendering will cause high thermal throttling and slow processing.

**Safe Workflow for your Laptop:**
1. **Frontend Web Dashboard:** Safe to run locally (`npm run dev`) or host free on Vercel/Netlify. It consumes < 100 MB RAM.
2. **AI Reasoning & Video Worker:** **Host on Google Colab T4 GPU (Free tier).** Colab provides 15 GB VRAM and multi-core CPUs for zero cost.

---

## ☁️ 100% Free Hosting Architecture Stack

| Component | Service | Free Tier Allocation | Purpose |
| :--- | :--- | :--- | :--- |
| **GPU Inference Worker** | Google Colab | 15 GB VRAM (T4 GPU) free | Runs PyTorch, Qwen 2.5 7B LLM, Whisper, and FFmpeg |
| **Model Weight Cache** | Google Drive | 15 GB Storage | Stores cached model weights (`Qwen2.5-7B-Instruct`) to avoid re-downloads |
| **Database & Status** | Firebase Firestore | 1 GiB storage, 50k reads/day | Real-time project status, checkpoints, style profile |
| **File Storage & Output** | Google Drive | Included in 15 GB | Holds raw video uploads, edit outputs, and ZIP packages |
| **Notifications** | Gmail SMTP | 500 emails/day | Sends completion & diagnostic error notifications |
| **Web Dashboard UI** | Vercel / Netlify | Unlimited free bandwidth | Mobile & desktop Web UI for video uploading and reviewing |

---

## 🔑 Step-by-Step Setup Process

### Step 1: Firebase Project Initialisation
1. Go to the [Firebase Console](https://console.firebase.google.com/) and click **Add Project**. Name it `ai-editor-v2`.
2. Enable **Firestore Database** in test/production mode.
3. Go to **Project Settings → Service Accounts** and click **Generate New Private Key**.
4. Save the downloaded JSON file as `firebase-service-account.json`.

### Step 2: Google Drive Folder Structure
Create a dedicated folder in your Google Drive named `ai_editor` with the following structure:
```text
MyDrive/
└── ai_editor/
    ├── input/                      <-- Upload your raw videos here
    ├── output/                     <-- Completed edit ZIP packages are saved here
    ├── checkpoints/                <-- Automatic stage state checkpoints
    ├── models/                     <-- Local Qwen LLM weights cached here
    ├── config.json                 <-- Main system configuration
    └── firebase-service-account.json
```

### Step 3: System Configuration (`config.json`)
Create `config.json` inside `MyDrive/ai_editor/`:
```json
{
  "firebase_project_id": "ai-editor-v2",
  "drive_input_folder_id": "YOUR_INPUT_FOLDER_ID",
  "drive_output_folder_id": "YOUR_OUTPUT_FOLDER_ID",
  "gmail_recipient": "your.email@gmail.com",
  "storage_safety_margin_gb": 2.0,
  "colab_poll_interval_seconds": 30
}
```

### Step 4: Launching the Worker Notebook on Google Colab
1. Upload `colab/ai_editor_worker.ipynb` to Google Drive or open it directly in Google Colab.
2. In Colab, go to **Runtime → Change runtime type** and select **T4 GPU**.
3. In the left sidebar, add your Gmail App Password to **Secrets** as `GMAIL_APP_PASSWORD`.
4. Click **Runtime → Run All**.

---

## 🛡️ Fault Tolerance & Safety Verification

* **Persistent Checkpoints:** Every completed stage writes state to Drive (`checkpoints/{project_id}/{stage}.json`).
* **Zero API Cost Guarantee:** No external paid API keys (Groq/Gemini/OpenAI) are required. All inference runs locally via PyTorch on the Colab GPU.
* **Failure Alerts:** If an edit fails, the system halts execution without producing corrupted videos and sends diagnostic logs via email.
