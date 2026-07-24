# 31 — MVP Definition

**Document Type:** MVP Definition
**Version:** 1.0

---

## 1. What MVP Means For This Project

MVP is not "minimum lovable product." It is the smallest working version that:

1. Processes a real recording end-to-end without manual editing intervention
2. Produces a usable edited video, metadata, and at least basic Shorts
3. Survives a Colab disconnect and resumes correctly
4. Notifies the creator by email when done
5. Can be reviewed and downloaded from a phone

Everything else is Phase 2 or later.

---

## 2. MVP Scope — What Is IN

### Core Pipeline (non-negotiable)

| Feature | Why In MVP |
|---------|-----------|
| Whisper transcription | Without this, nothing works |
| Heuristic silence detection | The simplest editing operation — foundational |
| LLM importance detection (Groq/Gemini) | The most important capability in the whole system |
| "Keep when uncertain" rule | Safety net — protects educational content |
| Basic cut plan generation | Core editing output |
| Speed-up for loading/idle sections | High-value, low-complexity |
| Basic zoom (trigger phrase + cursor) | Visible editing quality improvement |
| Checkpoint system (all stages) | Required for Colab reliability |
| Failure handling + 3x retry | Required for reliability |
| Gmail SMTP email notification | Required for async workflow |
| Firestore progress tracking | Required for frontend UX |
| Shorts extraction (9:16 crop, activity heatmap) | Stated as MVP requirement by creator |
| LLM metadata (titles, description, hashtags, chapters) | Stated as MVP requirement by creator |
| Explainability report (edit_decisions.md) | Required for trust and feedback loop |
| ZIP packaging | Required for delivery |
| Frontend: progress screen | Required UX |
| Frontend: review screen (preview + metadata) | Required UX |
| Frontend: feedback submission (rating + text) | Required for learning system entry |
| Frontend: project delete | Required for storage management |
| Basic feedback → style profile update | Learning system entry point |
| Storage validation before processing | Required for reliability |

---

## 3. MVP Scope — What Is OUT

These are deliberately excluded from MVP. Each is documented with the reason and target phase.

| Feature | Reason Excluded | Target Phase |
|---------|----------------|-------------|
| Reference video learning | Complex; high storage cost; feedback loop is more valuable | Phase 2 |
| Separate learning models per output type | One model is sufficient initially | Phase 2 |
| Style profile display in UI | Nice-to-have; not needed for the pipeline | Phase 2 |
| Thumbnail prompt generation | Low complexity but not blocking anything | Phase 2 |
| Pattern amplification (5x feedback rule) | Requires feedback history; needs Phase 1 data first | Phase 2 |
| Feedback weight display in UI | Transparency feature; not blocking | Phase 2 |
| Advanced zoom (vision AI crop region) | Complex; heuristic zoom is acceptable for MVP | Phase 3 |
| Subtitle/caption generation | Explicitly low priority | Phase 3 |
| Direct YouTube integration | Out of scope | Future |
| Multi-video batch queuing | One project at a time is the design | N/A |
| Audio normalization / noise reduction | Nice-to-have; adds complexity | Phase 2 |
| Render chunk resume (within-stage) | Simple restart of render is acceptable for MVP | Phase 2 |

---

## 4. MVP Success Definition

The MVP is complete when this scenario works reliably, at least twice, on real recordings:

```
1. Creator uploads 1–2 screen recordings to Drive
2. Creator creates project in web app
3. Creator opens Colab notebook → Run All → leaves
   (optionally: Colab disconnects once; creator reopens → resumes)
4. Creator receives email: "Your video is ready"
5. Creator opens web app on phone
6. Creator watches 720p preview
7. Creator views at least 1 Short
8. Creator reads generated titles, description, hashtags, chapters
9. Creator reads the edit decisions report
10. Creator submits a 1–10 rating + feedback text
11. Creator downloads ZIP
12. Creator deletes project
13. Style profile shows an update from the feedback
14. Drive is clean — no leftover files
15. Total cost: ₹0
```

---

## 5. MVP Non-Goals (Explicit Statements)

- **The MVP does not need to be perfect.** Initial importance detection will miss some edge cases. This is expected. Feedback calibrates it.
- **The MVP does not need to be fast.** 8 hours of processing for a 2-hour video is acceptable.
- **The MVP does not need beautiful UI.** Functional and phone-readable is sufficient.
- **The MVP does not need reference learning.** The default style profile hardcoded values are the starting point.
- **The MVP's Shorts crop quality does not need to be perfect.** Activity-heatmap-based cropping is a known imperfect solution. Document the limitation.

---

## 6. MVP Architecture (Simplified)

For MVP, the architecture is:

```
Frontend (Vercel) → Firestore ← Colab Worker → Drive
                                    ↓
                                  Groq API (importance + metadata)
                                    ↓
                                  Whisper (transcription)
                                    ↓
                                  FFmpeg (editing + rendering)
                                    ↓
                                  Gmail SMTP (notification)
```

No reference learning pipeline. No advanced zoom. No pattern amplification. Just the core loop.

---

## 7. MVP Feature Flags

Design the system with feature flags from day one, even for MVP. This allows turning off partially-built features without breaking the pipeline.

```json
// In config.json
"feature_flags": {
  "zoom_enabled": true,
  "shorts_enabled": true,
  "llm_importance_enabled": true,
  "metadata_enabled": true,
  "reference_learning_enabled": false,
  "pattern_amplification_enabled": false,
  "audio_normalization_enabled": false,
  "subtitle_generation_enabled": false
}
```

When a flag is false, the stage runs in a simplified fallback mode and the output reflects the limited behavior.

---

## 8. Definition of Phase Boundaries

### Phase 1 = MVP

Working pipeline from upload to ZIP, with all items in §2 IN.

**Exit criterion:** 2 successful end-to-end runs on real recordings.

### Phase 2 = Learning Maturity

Add: reference learning, pattern amplification, style profile display, separate learning models, thumbnail prompt, audio normalization.

**Entry criterion:** At least 5 projects processed through Phase 1 pipeline with feedback submitted.

### Phase 3 = Quality Polish

Add: advanced zoom, subtitle generation, direct YouTube chapter injection, render chunk resume.

**Entry criterion:** Creator is consistently rating outputs ≥ 7/10 from Phase 2.

---

*Document complete. See 32_future_roadmap.md for post-MVP planning.*
