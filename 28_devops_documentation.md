# 28 — DevOps Documentation

**Document Type:** DevOps Documentation
**Version:** 1.0
**Note:** This is a single-developer personal project. DevOps is minimal by design. The goal is simplicity and reliability, not scale.

---

## 1. Repository Structure

```
ai-editor/
├── frontend/                  -- React web app
│   ├── src/
│   │   ├── components/
│   │   │   ├── Dashboard.jsx
│   │   │   ├── ProcessingStatus.jsx
│   │   │   ├── ReviewScreen.jsx
│   │   │   ├── FeedbackPanel.jsx
│   │   │   └── StyleProfile.jsx
│   │   ├── hooks/
│   │   │   ├── useProject.js
│   │   │   └── useStyleProfile.js
│   │   ├── firebase.js
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── .env.local             -- not committed
│   ├── .env.example           -- committed (no secrets)
│   ├── package.json
│   └── vite.config.js
│
├── colab/
│   └── ai_editor_worker.ipynb -- Colab processing notebook
│
├── firestore.rules            -- security rules
├── firebase.json
├── config.example.json        -- template (no secrets)
├── README.md                  -- setup instructions
└── docs/                      -- the 35 documents generated here
```

---

## 2. Environments

This project has only one environment: **production** (the creator's personal use).

There is no staging environment. Testing uses:
- Firebase Emulator for Firestore (local, no cost)
- A separate Google Drive `/ai_editor_test/` folder
- Short test videos that process in < 30 minutes

---

## 3. CI/CD

**Frontend:** Vercel provides automatic deployments on push to `main`.

**Backend (Colab Notebook):** No automated deployment. Manual process:
1. Edit notebook locally or in Colab
2. Download updated `.ipynb`
3. Commit to git
4. Re-upload to Drive when ready to use

**Firestore Rules:** Semi-automated via Firebase CLI:
```bash
firebase deploy --only firestore:rules
```

---

## 4. Dependency Management

### Frontend

```json
{
  "dependencies": {
    "react": "^18.0.0",
    "react-dom": "^18.0.0",
    "firebase": "^10.0.0",
    "react-router-dom": "^6.0.0"
  },
  "devDependencies": {
    "vite": "^5.0.0",
    "@vitejs/plugin-react": "^4.0.0",
    "tailwindcss": "^3.0.0"
  }
}
```

### Colab Notebook (installed at session start)

```bash
pip install -q \
  openai-whisper \
  google-auth \
  google-auth-httplib2 \
  google-api-python-client \
  firebase-admin \
  groq \
  google-generativeai \
  pydub \
  opencv-python-headless \
  ffmpeg-python \
  python-dotenv
```

Package versions pinned in a `requirements.txt` committed to the repo for reproducibility.

---

## 5. Health Checks

**Frontend:** Vercel provides automatic uptime monitoring.

**Colab Worker:** Monitored indirectly via Firestore `last_heartbeat`. Frontend shows staleness warning.

**Manual health check (run monthly):**
1. Open frontend — verify it loads
2. Sign in — verify auth works
3. Check Firestore console — verify no stuck `processing` jobs
4. Check Drive storage — verify no leftover input files from failed projects
5. Run test project — verify end-to-end still works

---

## 6. Backup Strategy

| Data | Backup Method | Frequency |
|------|---------------|-----------|
| Style profile | `style_profile_history` in Firestore (automatic) | On every change |
| Feedback history | Firestore (persistent) | N/A |
| Config | Git repository | On every change |
| Output ZIPs | Google Drive (retained until deleted) | N/A |
| Notebook | Git repository | On every change |

**Disaster recovery:** If Firebase project is deleted or Drive data is lost:
1. Create new Firebase project → re-deploy rules
2. Re-upload config to Drive
3. Style profile can be partially reconstructed from feedback history (export from Firestore)
4. Previously processed videos are unrecoverable — original recordings are the source of truth

---

## 7. Maintenance Tasks

| Task | Frequency | How |
|------|-----------|-----|
| Clear failed/stuck projects from Firestore | Monthly | Firestore console |
| Check Drive storage usage | Per project | Frontend dashboard |
| Update dependencies | Every 2 months | `npm update` + `pip install --upgrade` |
| Rotate Gmail App Password | Every 6 months | Google Account security |
| Review Groq/Gemini free tier limits | Quarterly | Check API dashboards |
| Archive old feedback records | When > 100 entries | Export to JSON, clear old records |

