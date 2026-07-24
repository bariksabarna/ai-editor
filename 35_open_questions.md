# 35 — Open Questions

**Document Type:** Open Questions
**Version:** 1.0
**Status:** Living document — update as questions are resolved

---

## 1. Purpose

This document tracks questions that arose during requirements and design work that have not been fully resolved, or that will require a decision during implementation. It is a living document — each item should be resolved, documented, and closed as the project progresses.

---

## 2. Open Questions

### OQ-01: Colab Notebook Triggering

**Question:** How does the Colab worker pick up a new job without the creator having to click "Run All" manually?

**Context:** Currently the design requires the creator to manually open Colab and click "Run All" after uploading a new project. This is ~30 seconds of work — acceptable — but ideally more automated.

**Options considered:**
1. Manual open + run (current design) — 30 seconds work, no cost
2. GitHub Actions scheduled trigger → but triggering Colab programmatically is against ToS
3. Persistent polling agent on Render/Railway free tier — wakes up, triggers Colab — complex, fragile

**Recommendation:** Accept option 1 for MVP. Document clearly in the README. Revisit in Phase 4 if it becomes a real friction point.

**Status:** 🟡 Open — decision needed before Phase 4

---

### OQ-02: Drive File Picker in the Frontend

**Question:** How does the creator select uploaded Drive files in the web app when starting a new project?

**Context:** The "New Project" form needs to let the creator select which Drive files to process. Options:

1. **Google Picker API** — embedded Drive file browser in the frontend. Requires JavaScript SDK and OAuth. Works but complex.
2. **Manual file ID entry** — creator pastes Drive file IDs. Simple but bad UX.
3. **Convention-based** — system automatically processes all files in a designated `/input/pending/` folder. Creator just uploads to that folder, no selection needed.

**Recommendation:** Option 3 (convention-based) for MVP. The folder approach eliminates the entire picker complexity. Creator uploads to `/input/pending/`, then clicks "Start" — the system processes everything in that folder.

**Status:** 🟡 Recommend option 3 — confirm before building frontend

---

### OQ-03: Shorts Crop Quality Acceptance

**Question:** Is the quality loss from upscaling a 591×1050 crop to 1080×1920 acceptable? Or should the output be native 591×1050 with black bars?

**Context:** The upscaled version fills the full 9:16 frame but has visible quality reduction (~1.83x upscale). The black-bar version maintains original quality but has significant empty space on the sides.

**Testing required:** Generate both versions from a sample recording. Creator reviews and decides.

**Status:** 🔴 Open — needs creator decision after seeing both options

---

### OQ-04: LLM Prompt Tuning for Educational Content

**Question:** What specific prompt structure produces the most accurate importance scores for this creator's content type (coding + AI tools + CS education)?

**Context:** The importance detection system's quality depends heavily on the prompt. A generic prompt will miss nuances of technical educational content. Domain-specific prompting significantly improves accuracy.

**Action needed:** Test the importance detection on 3–5 real recordings. Measure false negative rate (important segments scored below 0.3). Iterate on the prompt until the false negative rate is below 5%.

**Starting prompt is defined in `06_lld.md`. Refinement is an ongoing process.**

**Status:** 🔴 Open — must be resolved empirically during development

---

### OQ-05: Minimum Silence Threshold Default

**Question:** What is the right default for `min_silence_remove_seconds`?

**Context:** The default is 2.0 seconds (remove silence longer than 2 seconds). This was not specified by the creator — it is an assumption. Too aggressive (0.5s) removes natural pauses between sentences. Too conservative (5.0s) leaves too much dead air.

**Action needed:** Process a sample recording with 3 different thresholds (1.0s, 2.0s, 3.0s). Show creator all three. Choose the best default. The feedback learning system will calibrate from there.

**Status:** 🟡 Open — empirical decision needed

---

### OQ-06: Zoom Duration and Smoothness

**Question:** Should zooms be instantaneous (hard cut) or animated (smooth zoom-in)?

**Context:** FFmpeg's `zoompan` filter provides smooth animated zooms but is computationally expensive. Hard crop zooms are fast and clean.

**Analysis:**
- For screen recordings: hard zoom-to-region is often better (content doesn't move; animation is distracting)
- For talking-head content: smooth zoom feels more natural
- Given screen-only content: hard zoom is likely the better choice

**Recommendation:** Implement hard zoom for MVP (simpler, faster). Add smooth zoom as an option in Phase 3.

**Status:** 🟡 Open — recommend hard zoom for MVP

---

### OQ-07: Multi-Video Project Handling — Single Edit or Individual Edits?

**Question:** When 3 videos are uploaded for one project, should the output be:
- One combined edited video (all three concatenated + edited)
- Three separate edited videos
- One combined + option to download individually

**Context:** The creator uploads 1–4 videos per project. If they are parts of one session, combining makes sense. If they are separate topics, individual edits may be better.

**Recommendation:** For MVP: one combined edited video. The creator can always split recordings into separate projects if needed.

**Status:** 🟡 Open — recommend combined for MVP

---

### OQ-08: Chapter Detection Granularity

**Question:** How granular should chapter detection be? Should the LLM detect every topic shift, or only major ones?

**Context:** A 45-minute video might have:
- 3–5 major topic shifts (coarse chapters — viewer navigation)
- 15–20 minor topic shifts (too granular — cluttered)

**Recommendation:** Enforce minimum chapter length of 3 minutes. LLM instructed to group related sub-topics into major chapters.

**Status:** 🟡 Open — test with real transcript to find right granularity

---

### OQ-09: Output Video — Same Resolution or Standard?

**Question:** Should the output video maintain the input resolution (1920×1050) or conform to standard YouTube resolution (1920×1080)?

**Context:** 1920×1050 is not a standard YouTube resolution. YouTube will add black bars or stretch. 1920×1080 (1080p) is the YouTube standard.

**Options:**
1. Keep 1920×1050 — no quality loss but slightly non-standard
2. Pad to 1920×1080 with black bars at top/bottom (15px each)
3. Scale to 1920×1080 — slight quality reduction

**Recommendation:** Pad to 1920×1080 with black bars. YouTube handles this cleanly, and 15px bars are imperceptible. No quality loss, standard format.

**Status:** 🟡 Open — recommend padding to 1080p

---

### OQ-10: What Happens to Style Profile if Groq Model is Deprecated?

**Question:** The style profile stores preference parameters derived partly from LLM-interpreted feedback. If Groq changes models or the free tier is discontinued, the profile itself remains valid — but future feedback parsing may change behavior.

**Action needed:** Design the LLM client to be model-agnostic. The model string should be in `config.json` and swappable in 30 seconds. Test: change model string from `llama-3.1-70b` to another available model and verify feedback parsing still works correctly.

**Status:** 🟡 Open — addressed architecturally, but model compatibility needs ongoing monitoring

---

### OQ-11: Firestore Data Export / Backup

**Question:** If the Firebase project is deleted or the creator loses access, how is the style profile recovered?

**Context:** The style profile represents months of learning. Losing it would reset the system to defaults.

**Action needed:** Build a simple export function: `export_style_profile()` → downloads current profile + full history as JSON to Drive. Run this monthly or after significant calibration sessions.

**Status:** 🟡 Open — implement as a utility in Phase 1 or early Phase 2

---

## 3. Resolved Questions (Archive)

| Question | Resolution | Date |
|----------|-----------|------|
| Where does processing run? | Google Colab free tier (primary), local fallback | [Requirements phase] |
| What LLM for importance detection? | Groq API free tier (Llama 3 70B), Gemini Flash fallback | [Requirements phase] |
| What email system? | Gmail SMTP | [Requirements phase] |
| Shorts format (horizontal or vertical)? | Vertical 9:16 | [Requirements phase] |
| When uncertain: keep or cut? | Always KEEP | [Requirements phase] |
| Frontend technology? | React + Vite + Tailwind, hosted on Vercel | [Design phase] |
| State management? | Firebase Firestore as shared state | [Design phase] |
| Is reference learning in MVP? | No — Phase 2 | [MVP scoping] |
| What Whisper model? | medium (CPU), large-v3 (GPU) | [Design phase] |

---

## 4. Open Question Review Process

During development, review this document:
- **Weekly:** Mark any questions resolved
- **When implementing a module:** Resolve any OQs related to that module before coding
- **Before each phase:** All OQs for that phase must be resolved

Any new question discovered during development should be added here immediately rather than ignored or decided ad-hoc.

---

*This is the final document in the 35-document set. All major architectural decisions are recorded. Questions marked 🔴 must be resolved before beginning the affected implementation.*
