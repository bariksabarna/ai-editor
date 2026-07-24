# 30 — Configuration Management

**Document Type:** Configuration Management
**Version:** 1.0

---

## 1. Configuration Layers

| Layer | Location | Who Sets It | Persistence |
|-------|----------|-------------|------------|
| Infrastructure config | Drive `config.json` | Creator (one-time setup) | Permanent |
| Style profile | Firestore `style_profile/current` | System (auto-updated) | Permanent |
| API secrets | Colab Secrets | Creator (one-time setup) | Colab user-level |
| Frontend env | Vercel env vars | Creator (one-time setup) | Permanent |

---

## 2. config.json Full Reference

```json
{
  "_comment": "AI Editor Configuration — copy from config.example.json and fill in your values",
  "version": "1.0",

  "drive_folders": {
    "input":       "DRIVE_FOLDER_ID_FOR_INPUT",
    "checkpoints": "DRIVE_FOLDER_ID_FOR_CHECKPOINTS",
    "output":      "DRIVE_FOLDER_ID_FOR_OUTPUT",
    "reference":   "DRIVE_FOLDER_ID_FOR_REFERENCE",
    "logs":        "DRIVE_FOLDER_ID_FOR_LOGS"
  },

  "firebase": {
    "project_id":     "your-firebase-project-id",
    "creator_email":  "your-google-email@gmail.com"
  },

  "gmail": {
    "address":   "your-gmail@gmail.com",
    "recipient": "your-gmail@gmail.com"
  },

  "frontend_url": "https://your-vercel-deployment.vercel.app",

  "processing": {
    "whisper_model_cpu":             "medium",
    "whisper_model_gpu":             "large-v3",
    "max_retries_per_stage":         3,
    "render_chunk_minutes":          15,
    "heartbeat_interval_seconds":    600,
    "colab_poll_interval_seconds":   30,
    "max_video_duration_hours":      5,
    "storage_safety_margin_gb":      2.0,
    "storage_warning_threshold_gb":  12.0,
    "storage_block_threshold_gb":    13.5
  },

  "llm": {
    "primary":         "groq",
    "primary_model":   "llama-3.1-70b-versatile",
    "fallback":        "gemini",
    "fallback_model":  "gemini-1.5-flash",
    "temperature":     0.1,
    "max_tokens":      4096,
    "batch_size":      50
  },

  "defaults": {
    "silence_remove_seconds":        2.0,
    "idle_remove_seconds":           3.0,
    "importance_keep_threshold":     0.3,
    "zoom_trigger_phrases": [
      "look at this", "notice that", "here", "right here",
      "focus on", "this line", "this code", "watch this",
      "important", "key thing", "pay attention"
    ],
    "speed_loading_multiplier":      6.0,
    "speed_repetitive_multiplier":   3.0,
    "speed_idle_multiplier":         4.0,
    "shorts_min_seconds":            30,
    "shorts_max_seconds":            90,
    "shorts_quality_threshold":      0.65,
    "metadata_title_count":          3,
    "metadata_hashtag_count":        20
  }
}
```

---

## 3. Colab Secrets Reference

Set these in Colab via the 🔑 sidebar:

| Secret Name | Value |
|-------------|-------|
| `GROQ_API_KEY` | From console.groq.com → API Keys |
| `GEMINI_API_KEY` | From aistudio.google.com → API key |
| `GMAIL_APP_PASSWORD` | Google Account → Security → App Passwords → Mail |
| `FIREBASE_KEY` | Firebase Console → Project Settings → Service Accounts → Generate key → paste JSON as single-line string |

---

## 4. Version Control for Config

- `config.example.json` is committed to git (no secrets, placeholder values)
- `config.json` on Drive is never committed (contains Drive folder IDs which are sensitive enough not to share)
- If the creator ever re-shares the Colab notebook: secrets are safe (stored in Colab user data, not notebook)

---

## 5. Configuration Change Process

When changing a config value:
1. Edit `config.json` on Drive
2. Change takes effect on next Colab session start (or next polling cycle)
3. No restart required for most settings (loaded at stage start)
4. Exception: if changing Drive folder IDs, existing checkpoints may not be found (migrate checkpoint files first)

