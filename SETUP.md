# 🛠️ SETUP.md — Complete 100% Free Hosting & Deployment Guide

This document explains **what to set up**, **where to host each component for $0/month**, and how to configure your environment.

---

## 💰 The 100% Free Technology Stack

You do **NOT** need to pay for any cloud servers, GPU instances, or database subscriptions. Everything runs on free-tier services:

| Component | Hosted On | Cost | Specifications / Free Limits |
|---|---|---|---|
| **AI Video Processing Engine** | Google Colab | **$0 / free** | NVIDIA T4 GPU (15GB VRAM), 12GB System RAM |
| **Database & Project State** | Firebase Firestore (Spark Plan) | **$0 / free** | 1GB storage, 50,000 reads/day, 20,000 writes/day |
| **Primary LLM (Editing Decisions)** | Groq API | **$0 / free** | Llama 3.1 70B (30 RPM, 14,400 requests/day) |
| **Fallback LLM & SEO Metadata** | Gemini API (Google AI Studio) | **$0 / free** | Gemini 1.5 Flash (15 RPM, 1,000,000 TPM) |
| **Video Storage & Checkpoints** | Google Drive | **$0 / free** | 15GB free Google account storage |
| **Web Dashboard UI** | Local Laptop OR Firebase Hosting / Vercel | **$0 / free** | High-performance React + Vite web app |
| **Email Notifications** | Gmail SMTP (App Password) | **$0 / free** | Free automated email dispatch |

---

## 💻 Hardware Recommendation: Local vs Hosted Testing

> **User Question:** *"Is it safe to test on my laptop (Intel Core i3 8th Gen, 8GB RAM, 256GB SSD, no graphics card)?"*

### Recommendation: **Hybrid Approach (Local Web UI + Colab Cloud Worker)**

1. **DO NOT run the Python video processing worker directly on your i3 laptop.**
   - *Why?* Running Whisper audio transcription, OpenCV visual frame analysis, and FFmpeg 1080p video rendering on an i3 CPU with 8GB RAM will max out CPU usage at 100%, take hours per video, and consume your limited 256GB SSD storage with temporary render files.
2. **DO run the Web Dashboard UI locally on your laptop.**
   - *Why?* The Vite React web app is lightweight, uses almost 0 CPU/RAM, and connects instantly to your online Firebase database.
3. **DO run the heavy AI worker on Google Colab (Free T4 GPU).**
   - *Why?* Google Colab provides dedicated NVIDIA T4 GPUs for free. It processes 1-hour recordings in minutes, downloads directly from Google Drive at gigabit speeds, and frees your laptop completely.

---

## 📝 Step-by-Step Setup Instructions

### Step 1 — Firebase Setup (Database & Project State)

1. Go to [console.firebase.google.com](https://console.firebase.google.com) and log in with your Google account.
2. Click **Add project** → enter a name (e.g. `ai-editor-app`) → click **Continue**.
3. Disable Google Analytics (not required) → click **Create project**.
4. In the Firebase left sidebar, click **Build → Firestore Database**:
   - Click **Create database**.
   - Select **Start in production mode**.
   - Choose your location region → click **Enable**.
5. Deploy Firestore Security Rules:
   - Install Firebase CLI on your terminal: `npm install -g firebase-tools`
   - Log in: `firebase login`
   - In your project root, run:
     ```bash
     firebase use YOUR_FIREBASE_PROJECT_ID
     firebase deploy --only firestore:rules
     ```
6. Download Service Account Credentials:
   - Firebase Console → **Project Settings** (gear icon) → **Service Accounts** tab.
   - Click **Generate new private key** → download the JSON file.
   - Rename the file to `firebase-service-account.json`.

---

### Step 2 — Google Drive Directory Setup

In your Google Drive ([drive.google.com](https://drive.google.com)), create the following folder structure under `MyDrive`:

```
MyDrive/
└── ai_editor/
    ├── input/          ← Upload raw recording .mp4 files here
    ├── checkpoints/    ← Auto-created JSON stage checkpoints
    ├── output/         ← Auto-created final ZIP packages & rendered videos
    ├── logs/           ← Auto-created system execution logs
    └── reference/      ← Optional reference videos for style learning
```

#### Upload Secrets to Drive:
Upload these two files to `MyDrive/ai_editor/`:
1. `config.json` (Copied from `config.example.json` and updated with your Firebase project ID and creator email).
2. `firebase-service-account.json`

---

### Step 3 — Get Free API Keys

1. **Groq API Key (Primary Fast LLM)**:
   - Visit [console.groq.com](https://console.groq.com) → Sign up / Log in.
   - Click **API Keys → Create API Key** → Copy the key (starts with `gsk_`).
2. **Gemini API Key (Fallback LLM)**:
   - Visit [aistudio.google.com/apikey](https://aistudio.google.com/apikey).
   - Click **Create API Key** → Copy the key (starts with `AIzaSy`).
3. **Gmail App Password (Email Notifications)**:
   - Visit [myaccount.google.com/security](https://myaccount.google.com/security).
   - Enable **2-Step Verification**.
   - Search for **App Passwords** → Select App: **Mail**, Device: **Other** → Generate.
   - Copy the 16-character password (e.g. `abcd efgh ijkl mnop`).

---

### Step 4 — Colab Worker Setup

1. Open [colab.research.google.com](https://colab.research.google.com).
2. Click **File → Upload notebook** → upload `colab/ai_editor_worker.ipynb` from this repo.
3. Enable Free GPU Hardware Accelerator:
   - Go to **Runtime → Change runtime type**.
   - Select **T4 GPU** under Hardware Accelerator → click **Save**.
4. Configure Colab Secrets:
   - Click the 🔑 (Secrets) icon on the left sidebar.
   - Add three secrets:
     - Name: `GROQ_API_KEY` | Value: `gsk_...`
     - Name: `GEMINI_API_KEY` | Value: `AIzaSy...`
     - Name: `GMAIL_APP_PASSWORD` | Value: `16-character app password`
   - Toggle **Notebook access** ON for all three secrets.
5. Set Repository URL:
   - In Cell 3 of the notebook, set `REPO_URL` to your GitHub repository URL:
     ```python
     REPO_URL = 'https://github.com/YOUR_USERNAME/ai-editor.git'
     ```

---

### Step 5 — Web Dashboard Setup (Local or Free Hosting)

#### Option A: Running Locally on your Laptop (Recommended for testing)
```bash
cd frontend
cp .env.example .env.local
# Fill in your Firebase web app config values in .env.local
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

#### Option B: Deploying Web UI for Free (Firebase Hosting)
```bash
cd frontend
npm run build
firebase init hosting   # Set public directory to "dist", single-page app: Yes
firebase deploy --only hosting
```
Firebase will provide a free HTTPS URL (e.g. `https://your-app.web.app`) to access your dashboard from anywhere.

---

## 🎯 Verification Checklist

- [x] Firestore Database created and security rules deployed.
- [x] `config.json` and `firebase-service-account.json` uploaded to `MyDrive/ai_editor/`.
- [x] API keys (Groq, Gemini, Gmail) added to Colab Secrets.
- [x] Colab runtime configured with **T4 GPU**.
- [x] Web dashboard displaying on `http://localhost:5173` or Firebase Hosting.
