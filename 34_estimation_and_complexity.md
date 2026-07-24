# 34 — Estimation and Complexity

**Document Type:** Estimation and Complexity
**Version:** 1.0

---

## 1. Estimation Methodology

These estimates assume:
- **Developer:** CS student, intermediate Python, learning as they build
- **Daily availability:** 1–3 hours on weekdays, 3–6 hours on weekends
- **Weekly capacity:** ~15–20 hours/week realistic maximum (studies take priority)
- **Ramp-up:** Each new technology (Firebase, Drive API, FFmpeg, Groq) requires learning time
- **Buffer:** +40% added to raw estimate for debugging, unexpected complexity, re-work

---

## 2. Complexity Classification

| Level | Definition | Example |
|-------|-----------|---------|
| 🟢 Low | Well-documented, straightforward API call or data transformation | Gmail SMTP, storage check |
| 🟡 Medium | Requires careful design, moderate debugging, some unknowns | Activity detection, cut planning |
| 🔴 High | Multiple interacting systems, significant unknowns, hard to test | Importance detection, rendering pipeline |
| 🔴🔴 Very High | Research-level difficulty, fragile, high rework risk | Reference video learning, vision AI zoom |

---

## 3. Phase 1 (MVP) Estimation

### By Module

| Module | Raw Days | With Buffer (+40%) | Complexity |
|--------|---------|-------------------|------------|
| Infrastructure Setup (Module 1) | 2 | 3 days | 🟢 Low |
| Core Data Models (Module 2) | 4 | 6 days | 🟡 Medium |
| Processing Pipeline Stages (Module 3) | 18–23 | 25–32 days | 🔴 High |
| Colab Notebook Assembly (Module 4) | 4–5 | 6–7 days | 🟡 Medium |
| Learning System Basic (Module 5) | 6–7 | 8–10 days | 🔴 High |
| Frontend (Module 6) | 12–14 | 17–20 days | 🟡 Medium |
| End-to-End Verification (Module 7) | 4–5 | 6–7 days | 🟡 Medium |
| **TOTAL** | **50–60 days** | **71–85 development days** | |

### In Calendar Time

At 15–20 hours/week ≈ 2–2.5 working days/week:

```
71–85 development days ÷ 2.25 working days/week = 31–38 weeks
```

**Honest estimate: 7–9 months of calendar time at student pace.**

This assumes no major breaks, consistent motivation, and no fundamental design changes mid-build.

**This is long. Here's why:**
- Whisper integration with word timestamps is non-trivial
- FFmpeg filter graphs for zoom + speed + concat are complex
- Activity detection (audio + visual) requires tuning
- LLM integration requires prompt engineering + failure handling
- Checkpoint system must be bulletproof — any bug means lost work
- Frontend requires mobile testing and polish

**Mitigation strategies:**
1. Build and use each stage as you complete it — don't wait for the whole system
2. Start with the simplest useful version (silence removal only → ship it → add features)
3. Treat the first 3–4 processing stages as the first deliverable

---

## 4. Per-Stage Complexity Analysis

### Transcription Stage — 🟡 Medium

Whisper is well-documented. The complexity comes from:
- Multi-video handling with timestamp offset
- Audio extraction via FFmpeg subprocess
- CPU vs. GPU model selection
- Memory management for large files on Colab

**Risk:** Whisper on large files may OOM on Colab. Mitigation: chunked audio processing.

---

### Importance Detection — 🔴 High

This is the hardest stage to get right:
- Prompt engineering for the LLM is iterative (needs testing on real content)
- Combining LLM score + heuristics + activity into a fair composite is tricky
- The "keep when uncertain" rule is easy to implement but hard to tune (what is "uncertain"?)
- LLM responses are non-deterministic — same input may give slightly different scores

**Risk:** Initial importance detection quality will be poor. Plan for 3–5 iterations of prompt tuning before it feels right.

**Mitigation:** Start with a conservative default (keep everything scoring > 0.2) and raise the threshold as trust increases.

---

### Rendering — 🔴 High

The most technically demanding stage:
- FFmpeg filter graphs become complex with zoom + speed + multiple input segments
- Concatenation of many small segments introduces encoding artifacts if not done correctly
- Shorts crop requires understanding FFmpeg crop + scale pipeline
- Preview render must be fast without significant quality loss

**Common pitfalls:**
- Audio/video sync drift after speed-up operations (requires pts fixup)
- Missing frames at cut points (requires careful -ss/-to positioning)
- Upscaling artifacts in Shorts (lanczos filter minimizes but doesn't eliminate)

**Risk:** First working render may take 2–3 weeks of debugging alone.

---

### Frontend — 🟡 Medium

The frontend is not technically complex, but:
- Google Drive file picker integration requires the Google Picker API (JavaScript)
- Firebase Auth + Firestore real-time listener setup has a learning curve
- Mobile responsiveness for large data tables and video embeds requires effort
- The 720p video preview from Drive requires finding the correct direct-link format

**Approach:** Use the simplest possible UI. Tailwind CSS utility classes. No component library overhead.

---

### Feedback Learning — 🔴 High

The conceptual difficulty is translating natural language feedback into precise parameter changes:
- LLM feedback parsing prompt requires iteration
- Mapping "too many cuts" → specific parameter is straightforward
- Edge cases (ambiguous feedback, contradictory signals) require careful design
- The parameter bounds system must prevent any feedback from breaking the pipeline

**Risk:** Feedback parsing accuracy varies by LLM quality. Groq's LLaMA 3 70B is capable enough for this. Test extensively.

---

## 5. Phase 2 Estimation

| Feature | Complexity | Est. Calendar Time |
|---------|-----------|-------------------|
| Reference video learning | 🔴🔴 Very High | 4–6 weeks |
| Pattern amplification | 🟡 Medium | 1 week |
| Separate learning models | 🟡 Medium | 2 weeks |
| Style profile UI | 🟢 Low | 3–4 days |
| Thumbnail prompt | 🟢 Low | 2 days |
| Audio normalization | 🟢 Low | 1 day |
| **Phase 2 Total** | | **~8–12 weeks** |

---

## 6. Phase 3 Estimation

| Feature | Complexity | Est. Calendar Time |
|---------|-----------|-------------------|
| Vision AI zoom | 🔴🔴 Very High | 4–6 weeks |
| Render chunk resume | 🔴 High | 2–3 weeks |
| Subtitle generation | 🟢 Low | 3 days |
| LLM Shorts scoring | 🟡 Medium | 2 weeks |
| **Phase 3 Total** | | **~8–12 weeks** |

---

## 7. Recommended Build Order (Minimize Time to First Useful Version)

Rather than building everything in order, build in this sequence to get useful output as fast as possible:

```
Week 1–2:  Infrastructure + Models + Transcription + Silence Detection only
           → Can already process a video and remove silence
           → Manually verify output

Week 3–4:  Importance Detection (heuristics only, no LLM yet)
           → Can distinguish speech segments from idle segments

Week 5–6:  Add LLM to importance detection
           → System starts making editorial judgments

Week 7–8:  Cut planning + Basic rendering (no zoom)
           → First watchable edited video output

Week 9–10: Checkpoint system + Email notification
           → System becomes reliable and async

Week 11–12: Shorts + Metadata
            → Complete output package

Week 13–14: Frontend (minimal, functional)
            → First reviewable output on phone

Week 15–16: Feedback system + Learning
            → Full MVP loop complete

Week 17+:  Polish, testing, acceptance criteria
```

**First meaningful output: ~8 weeks in** (basic edited video with silence removed).
**Full MVP: ~16–18 weeks at student pace** (~4 months focused effort).

---

## 8. Honest Assessment

This project is more complex than it appears on the surface. The combination of:

- Cloud infrastructure stitched together from free tiers
- Multi-stage AI pipeline with checkpoint recovery
- Real-time frontend synchronized with async backend
- Intelligent video editing with LLM integration
- A feedback learning system

...is not a weekend project. It is a multi-month engineering effort.

**The good news:**
- Every component uses well-documented, widely-used tools
- The checkpoint design means mistakes don't cause lost work
- Building iteratively means useful output arrives early in the process
- This project will teach more practical engineering than most CS coursework

**The honest advice:**
Start small. Get silence removal working in Week 1. Ship that. Use it. Improve it. Add layers. Do not try to build all 35 features at once.

---

*Document complete. See 35_open_questions.md for unresolved items.*
