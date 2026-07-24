# 27 — Deployment Strategy

**Document Type:** Deployment Strategy
**Version:** 1.0

---

## 1. Deployment Components

| Component | Platform | Deployment Method |
|-----------|----------|------------------|
| Frontend | Vercel | Git push to main → auto-deploy |
| Colab Worker | Google Colab | Manual: open notebook, run all cells |
| Firestore | Firebase | Console + security rules deploy via CLI |
| Config | Google Drive | Manual: upload config.json |
| Style Profile | Firestore | Auto-created on first run |

---

## 2. One-Time Setup Procedure

### Step 1: Firebase Setup (~20 minutes)

```bash
# Install Firebase CLI
npm install -g firebase-tools

# Login
firebase login

# Initialize project
firebase init firestore
firebase init hosting  # if using Firebase Hosting instead of Vercel

# Deploy security rules
firebase deploy --only firestore:rules
```

Create Firebase project at console.firebase.google.com:
- Enable Firestore in Native mode
- Enable Authentication → Google provider
- Note the project ID and API keys

### Step 2: Frontend Setup (~15 minutes)

```bash
# Clone/create the frontend repo
git clone {repo_url}
cd frontend

# Install dependencies
npm install

# Configure environment variables (.env.local)
VITE_FIREBASE_API_KEY=...
VITE_FIREBASE_AUTH_DOMAIN=...
VITE_FIREBASE_PROJECT_ID=...
VITE_FIREBASE_STORAGE_BUCKET=...

# Deploy to Vercel
npx vercel --prod
```

### Step 3: Google Drive Setup (~10 minutes)

Create the following folder structure in Google Drive:
```
MyDrive/ai_editor/
├── config.json      <- upload from repo
├── input/
├── checkpoints/
├── output/
└── reference/
```

Note the Drive folder IDs for each folder — add to `config.json`.

### Step 4: Colab Setup (~10 minutes)

1. Upload the `colab_worker.ipynb` notebook to Google Drive
2. Open in Colab
3. Add secrets via Colab's Secret Manager (🔑 icon in sidebar):
   - `GROQ_API_KEY` — from console.groq.com
   - `GEMINI_API_KEY` — from aistudio.google.com
   - `GMAIL_APP_PASSWORD` — from Google Account → Security → App Passwords
   - `FIREBASE_KEY` — Firebase service account JSON (as string)
4. Run Cell 1 (installation) once to verify all packages install

### Step 5: First Run Verification (~10 minutes)

1. Upload a 5-minute test video to Drive `/ai_editor/input/test/`
2. Open the frontend — sign in with Google
3. Create a new project pointing to the test video
4. Open Colab notebook → Run All
5. Verify progress updates appear in frontend
6. Verify email arrives on completion

---

## 3. Ongoing Deployment

### Frontend Updates
```bash
# Make changes
git add .
git commit -m "Update UI"
git push origin main
# Vercel auto-deploys
```

### Colab Worker Updates
- Download updated notebook from repo
- Re-upload to Drive (overwrite existing)
- Re-open in Colab (re-add secrets if new session)

### Config Updates
- Edit `/ai_editor/config.json` in Drive
- Changes take effect on next Colab session start

### Firestore Rules Updates
```bash
firebase deploy --only firestore:rules
```

---

## 4. config.json Structure

```json
{
  "version": "1.0",
  "drive_folders": {
    "input": "1abc...folderId",
    "checkpoints": "1def...folderId",
    "output": "1ghi...folderId",
    "reference": "1jkl...folderId",
    "logs": "1mno...folderId"
  },
  "firebase": {
    "project_id": "ai-editor-personal",
    "creator_email": "creator@gmail.com"
  },
  "gmail": {
    "address": "creator@gmail.com",
    "recipient": "creator@gmail.com"
  },
  "frontend_url": "https://ai-editor-xxxx.vercel.app",
  "processing": {
    "whisper_model_cpu": "medium",
    "whisper_model_gpu": "large-v3",
    "max_retries": 3,
    "render_chunk_minutes": 15,
    "storage_warning_threshold_gb": 12.0,
    "storage_block_threshold_gb": 13.5
  },
  "llm": {
    "primary": "groq",
    "primary_model": "llama-3.1-70b-versatile",
    "fallback": "gemini",
    "fallback_model": "gemini-1.5-flash"
  }
}
```

---

## 5. Rollback Procedure

If a new version breaks something:

| Component | Rollback Method |
|-----------|----------------|
| Frontend | Vercel Dashboard → Deployments → Redeploy previous |
| Colab Worker | Re-upload previous notebook version from git history |
| Style Profile | Restore from `style_profile_history` in Firestore |
| Config | Restore from git history |
| Firestore Rules | `firebase deploy` with previous rules file |

