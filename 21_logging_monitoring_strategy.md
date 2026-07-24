# 21 — Logging and Monitoring Strategy

**Document Type:** Logging and Monitoring Strategy
**Version:** 1.0

---

## 1. Logging Locations

| Location | What | Format | Retention |
|----------|------|--------|-----------|
| Colab cell output | Real-time processing logs | Console text | Session only |
| Google Drive `/ai_editor/logs/` | Persistent processing logs | JSON lines | Until manual deletion |
| Firestore `projects/{id}` | Stage progress and errors | Structured fields | Until project deletion |
| Edit decisions report | Per-cut/zoom reasons | Markdown | In output ZIP |

---

## 2. Log Levels

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.StreamHandler(),  # Colab cell output
        DriveFileHandler(f'/content/drive/MyDrive/ai_editor/logs/{project_id}.log')
    ]
)

# Usage
logger = logging.getLogger('ai_editor')
logger.info("Stage transcription started")
logger.warning("Whisper model downgraded to 'small' due to memory constraints")
logger.error("Groq API unavailable — falling back to Gemini")
logger.debug("Segment 42: score=0.73, action=should_keep, reason='explanation detected'")
```

---

## 3. Progress Monitoring (Firestore → Frontend)

The frontend provides real-time visibility via Firestore:

```
What creator sees:            What Firestore contains:
─────────────────────         ──────────────────────────
Current Stage: Rendering  ←── stage: "rendering"
Progress: 72%             ←── progress: 72.0
Est. remaining: 45 min    ←── (calculated from progress rate)
Retry count: 0            ←── retry_counts: {rendering: 0}
Last heartbeat: 2 min ago ←── last_heartbeat: timestamp
```

---

## 4. Heartbeat System

```python
def heartbeat_loop(db, project_id: str, interval: int = 600):
    """Runs in background thread. Writes to Firestore every 10 minutes."""
    while True:
        db.collection('projects').document(project_id).update({
            'last_heartbeat': firestore.SERVER_TIMESTAMP
        })
        time.sleep(interval)
```

Frontend logic:
- If `now - last_heartbeat > 15 minutes` → show "Processing appears paused — check Colab"
- If `now - last_heartbeat > 60 minutes` → show "Session likely disconnected — reopen Colab to resume"

---

## 5. Edit Decision Log (in ZIP)

`reports/edit_decisions.md` contains every editing decision:

```markdown
# Edit Decisions Report
Project: Building AI Chatbot
Generated: 2024-01-15 14:30 UTC
Source duration: 1h 22m 14s
Edited duration: 45m 17s (45.2% removed/compressed)

## Summary
- Segments removed: 127
- Segments sped up: 43
- Zoom events: 12
- Shorts identified: 4
- LLM model used: llama-3.1-70b-versatile (Groq)
- Importance threshold: 0.30

## Detailed Decisions

### [00:04:12 → 00:06:33] REMOVED
- Duration: 2m 21s
- Importance score: 0.04
- Reason: No speech detected. No visual activity. 
  Audio silence throughout segment.

### [00:08:45 → 00:09:10] SPED UP 6x
- Duration: 25s → 4s
- Reason: Loading/compilation screen detected.
  Frame activity: 0.02 (near-zero). No speech.

### [00:11:22 → 00:11:48] ZOOM (1.8x)
- Region: x=640, y=200, w=700, h=400
- Reason: Transcript trigger phrase "look at this".
  Cursor position: (890, 380) — code block area.
...
```

---

## 6. Style Profile Change Log

Every adjustment is logged:

```json
{
  "timestamp": "2024-01-15T18:05:00Z",
  "version": 8,
  "trigger": "feedback",
  "project_id": "proj_001",
  "rating": 6,
  "changes": {
    "long_form.min_silence_remove_seconds": {"old": 2.0, "new": 2.5},
    "long_form.importance_keep_threshold": {"old": 0.30, "new": 0.27}
  },
  "feedback_summary": "Too many cuts in explanations"
}
```

---

## 7. Error Alerting

All errors are surfaced in three ways:
1. Logged to Drive log file
2. Updated in Firestore `error_message` field
3. Sent via email if stage fails after 3 retries

There is no need for external monitoring services (Sentry, Datadog, etc.) for a single-user personal tool. The email notification is the alert system.

