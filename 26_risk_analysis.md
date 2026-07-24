# 26 — Risk Analysis

**Document Type:** Risk Analysis
**Version:** 1.0

---

## 1. Risk Register

| ID | Risk | Probability | Impact | Severity | Mitigation |
|----|------|-------------|--------|----------|-----------|
| R-01 | Colab session reliability for multi-hour jobs | High | High | 🔴 Critical | Checkpoint system; chunk rendering; accept multi-session processing |
| R-02 | Content importance detection quality (no GPU LLM) | Medium | High | 🔴 Critical | Layered approach; heuristics first; LLM as refinement; feedback calibration |
| R-03 | 15GB Drive storage exhaustion | High | High | 🔴 Critical | Storage validation; aggressive deletion; monitoring |
| R-04 | Groq free tier discontinued or limits reduced | Low | High | 🟡 High | Gemini fallback; heuristics fallback; design LLM calls to be replaceable |
| R-05 | Vertical Shorts quality from landscape source | High | Medium | 🟡 High | Activity heatmap crop; document quality limitation honestly; optional horizontal mode |
| R-06 | Whisper transcription accuracy on low-quality audio | Medium | Medium | 🟡 Medium | `initial_prompt` for domain context; accept ~15% WER for importance detection purposes |
| R-07 | Firebase free tier limits hit | Low | Medium | 🟡 Medium | Usage analysis shows ample headroom; single user = very low usage |
| R-08 | Reference learning provides limited value | High | Low | 🟢 Low | Reference learning deferred to Phase 2; feedback loop is the primary learning mechanism |
| R-09 | Processing time too long (user patience) | Medium | Medium | 🟡 Medium | Set expectations upfront; async design; email notification handles this well |
| R-10 | Creator abandons the project due to setup complexity | Medium | High | 🟡 High | Detailed setup guide; one-time setup < 2 hours; Colab notebook is self-contained |
| R-11 | Zoom decisions are poor quality without vision AI | Medium | Low | 🟢 Low | Heuristics-based zoom is imperfect but acceptable; feedback will calibrate frequency |
| R-12 | Style profile corrupted by bad feedback | Low | Medium | 🟡 Medium | Profile history allows rollback; parameter bounds prevent extreme values |
| R-13 | Email not delivered (spam filter, SMTP failure) | Low | Low | 🟢 Low | SMTP retry; Firestore shows completion regardless; frontend is primary notification |
| R-14 | FFmpeg encoding quality issues | Low | Low | 🟢 Low | Standard H.264 encoding is well-understood; quality settings are configurable |
| R-15 | Google changes Firebase/Drive free tier terms | Very Low | Very High | 🟡 High | Monitor billing; have migration plan (Supabase, local SQLite); data export always available |

---

## 2. Top Risk Deep-Dives

### R-01: Colab Session Reliability

**Why it's critical:** The entire "upload and walk away" promise depends on processing running unattended. Colab is not designed for unattended long-running jobs.

**Realistic failure rate:** Without mitigation, a 2-session-hour job has ~40% chance of disconnecting at least once on free Colab.

**With mitigation:**
- Checkpoint system means every disconnect costs only a few minutes of re-setup, not hours of work
- Creator must re-open Colab and click "Run All" — total manual effort: ~3 minutes per reconnect
- For a 6-hour job: expect 2–4 reconnects, total manual overhead: 6–12 minutes
- This is acceptable given the alternative (hours of manual editing)

**Acceptable risk:** Yes, with checkpoint system in place.

---

### R-02: Content Importance Detection Quality

**Why it's critical:** The most important feature of the system. If it fails to identify important content, the system damages educational quality — the opposite of its purpose.

**Realistic performance without GPU:**
- Groq API (LLaMA 3 70B): excellent importance detection, no GPU needed
- Heuristics only: ~70% accuracy (good enough for clear cases, poor on ambiguous ones)
- When uncertain (0.3–0.7): always keep → this safety net prevents the worst failures

**Key protection:** The "keep when uncertain" rule means the system can fail gracefully. It may keep too much (longer video), but it will not lose important content.

**Expected improvement:** After 5–10 projects of feedback, the style profile will calibrate to the creator's specific content patterns, improving effective accuracy significantly.

**Acceptable risk:** Yes, with the "keep when uncertain" rule as a hard safety net.

---

### R-03: Storage Exhaustion

**Why it's critical:** If storage fills during processing, the project fails. If multiple completed projects accumulate, new ones can't start.

**Enforcement:**
- Pre-processing storage check with a 2GB safety margin
- Input files deleted immediately after packaging
- Frontend shows real-time storage usage
- Warnings at 70%, 85%, 92%

**Acceptable risk:** Yes, with active monitoring and deletion workflow.

---

## 3. Risk Trends Over Time

As the system matures:

| Risk | Trend | Reason |
|------|-------|--------|
| Content importance detection quality | ↘️ Decreasing | Feedback loop calibrates system to creator's content |
| Storage exhaustion | Stable | Always a constraint; requires ongoing attention |
| Colab reliability | Stable | Infrastructure risk; mitigation is static |
| Reference learning value | Irrelevant | Replaced by feedback learning after Phase 2 |
| Setup complexity | ↘️ Decreasing | One-time setup done; later use is just upload + click |

---

## 4. Risk Acceptance Statement

This system is built on free infrastructure with known limitations. The following risks are explicitly accepted:

1. Processing may require multiple Colab sessions for long videos
2. Vertical Shorts from landscape content will involve some quality loss due to upscaling
3. Importance detection accuracy is initially imperfect and improves with feedback
4. If Groq/Gemini free tiers change, the system requires reconfiguration

These trade-offs are acceptable given the ₹0 budget constraint and single-user personal use case.

