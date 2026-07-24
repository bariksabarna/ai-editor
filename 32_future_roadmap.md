# 32 — Future Roadmap

**Document Type:** Future Roadmap
**Version:** 1.0

---

## 1. Roadmap Philosophy

This roadmap is not a commitment. It is a vision.

For a solo student developer building in personal time, every phase must prove its value before the next begins. Features are added because previous phases revealed specific gaps — not because they sound interesting.

The guiding question for every roadmap item: **does this make the creator's life meaningfully better?**

---

## 2. Phase Overview

```
Phase 1 — MVP
  Core pipeline · Basic learning · Phone review
  Exit: 2 working end-to-end runs on real recordings

Phase 2 — Learning Maturity
  Reference learning · Pattern amplification · Style transparency
  Exit: 5 projects processed · avg rating ≥ 7/10

Phase 3 — Quality Polish
  Advanced zoom · Audio quality · Render reliability
  Exit: Creator consistently publishes without manual re-editing

Phase 4 — Workflow Automation
  YouTube integration · Multi-session workflow improvements
  Exit: Creator workflow reduced to < 5 min/video

Long-Term Vision
  Features that may or may not ever happen
```

---

## 3. Phase 2 — Learning Maturity

**Target entry point:** After 5+ projects processed with feedback.

### P2-01: Reference Video Style Learning

**What:** Process ~10–20 reference videos (not 100 — start small) to establish baseline style parameters.

**Why:** Early projects run on hardcoded defaults. Reference learning gives the system a better starting point that reflects actual educational YouTube style rather than arbitrary defaults.

**Implementation notes:**
- Process in batches of 10 to stay within Drive storage
- Extract: avg segment duration, cuts/minute, topic transition frequency, hook patterns
- Do NOT try to learn "what to cut" — only learn output style metrics
- Merge into style profile as `reference_baseline` section

**Complexity:** High. Estimated effort: 2–3 weeks.

---

### P2-02: Pattern Amplification

**What:** Detect when the same feedback complaint appears 3+ and 5+ times, and apply correspondingly stronger adjustments.

**Why:** Single feedback is weak signal. Repeated feedback is strong signal. This makes the learning system significantly more responsive to real preferences.

**Implementation notes:**
- Requires feedback history (accumulated during Phase 1)
- Scan last 20 feedback records for similar signals
- No UI change needed — transparent behavior

**Complexity:** Medium. Estimated effort: 3–5 days.

---

### P2-03: Style Profile Display in UI

**What:** The "Style Profile" screen in the frontend shows current learned preferences in plain English.

**Why:** Creator transparency. The creator should understand how the system is calibrated at any time, not treat it as a black box.

**Implementation notes:**
- Frontend reads Firestore `style_profile/current`
- Translates raw parameters into human-readable statements
- Shows: feedback weight, reference weight, projects processed, recent changes

**Complexity:** Low. Estimated effort: 2–3 days.

---

### P2-04: Separate Learning Models Per Output Type

**What:** Maintain independent preference parameters for: long-form editing, Shorts selection, titles, descriptions, hashtags.

**Why:** Feedback about "too many cuts" should only affect the editing profile, not the Shorts or titles profiles. Currently all learning goes into one combined profile.

**Implementation notes:**
- Refactor style profile to have clearly separated sections (partially done in current design)
- Feedback extraction must classify which section the signal targets
- Each section evolves independently

**Complexity:** Medium. Estimated effort: 1–2 weeks.

---

### P2-05: Thumbnail Prompt Generation

**What:** Add `thumbnail_prompt.md` to every output ZIP.

**Why:** Creator needs to create thumbnails. A well-structured prompt (composition, colors, text, screenshot moment) makes this significantly easier.

**Implementation notes:**
- Simple LLM call in metadata generation stage
- Needs to identify: best screenshot moment, main subject, color palette suggestion
- Low complexity

**Complexity:** Low. Estimated effort: 1–2 days.

---

### P2-06: Audio Normalization

**What:** Normalize audio levels across the edited video (prevent loud/quiet segments).

**Why:** Screen recordings often have inconsistent volume. Post-normalization improves viewer experience.

**Implementation notes:**
- FFmpeg `loudnorm` filter: `ffmpeg -i input.mp4 -af loudnorm output.mp4`
- Apply as final post-processing step before packaging
- Config flag to enable/disable

**Complexity:** Low. Estimated effort: 1 day.

---

## 4. Phase 3 — Quality Polish

**Target entry point:** Creator is consistently rating outputs 7+/10. The "what" is working. Now polish the "how well."

### P3-01: Advanced Zoom Region Selection

**What:** Use Gemini Flash's vision capabilities (free tier) to identify what is actually important on screen — not just cursor position or frame activity.

**Why:** Heuristic zoom is imprecise. Vision AI can identify: "this is a terminal output," "this is a specific line of code," "this is an error message." Zoom decisions become dramatically better.

**Implementation notes:**
- Send sampled frames to Gemini Flash vision (free API)
- Gemini identifies: code regions, terminal output, important UI elements
- Privacy: only screenshots are sent, never audio or full video
- Rate limiting: sample 1 frame per potential zoom event, not every frame

**Complexity:** High. Estimated effort: 2–3 weeks.

**Cost check:** Gemini Flash free tier: 15 requests/minute, 1500/day. For a 1-hour video with ~20 zoom events: 20 requests. Well within free tier.

---

### P3-02: Render Chunk Resume (Within-Stage)

**What:** If the rendering stage is interrupted mid-chunk, resume from the last completed chunk rather than re-rendering from chunk 1.

**Why:** Rendering is the longest stage. A disconnect at chunk 7 of 8 currently means re-rendering all 8 chunks.

**Implementation notes:**
- Each render chunk saved to Drive with chunk index in filename
- On resume: check which chunks exist in Drive, skip those
- Already partially designed in `14_video_processing_pipeline.md`

**Complexity:** Medium. Estimated effort: 1 week.

---

### P3-03: Subtitle Generation

**What:** Auto-generate SRT/VTT subtitles from the Whisper word-level timestamps.

**Why:** Subtitles improve accessibility and search. They are also useful for Shorts (YouTube Shorts with captions typically perform better).

**Implementation notes:**
- Whisper already produces word-level timestamps — subtitle generation is just formatting
- Generate `.srt` file for the main video
- Generate burnt-in subtitles for Shorts (via FFmpeg subtitles filter)
- This is low effort now that Whisper is already running

**Complexity:** Low. Estimated effort: 2–3 days.

---

### P3-04: Improved Shorts Intelligence

**What:** Use the LLM to explicitly score Short candidates on: hook strength, self-containedness, educational value, engagement prediction.

**Why:** Current Shorts detection uses a composite heuristic score. An LLM pass produces higher-quality, more coherent Short candidates.

**Implementation notes:**
- LLM receives candidate transcript + context → rates each dimension
- Minimum viable Short requires all dimensions above threshold
- Generates more contextually appropriate Short titles

**Complexity:** Medium. Estimated effort: 1 week.

---

## 5. Phase 4 — Workflow Automation

**Target entry point:** The system is stable and reliable. Now optimize the workflow itself.

### P4-01: YouTube Data API Integration

**What:** Allow the creator to directly upload the edited video, metadata, and chapters to YouTube from the review screen.

**Why:** Eliminates the manual download → YouTube upload step. Reduces publish time to a single button click.

**Implementation notes:**
- YouTube Data API v3 (OAuth, creator's own quota)
- Upload edited_video.mp4 with title, description, tags, chapters
- Requires YouTube channel OAuth consent
- **Budget note:** YouTube Data API v3 has daily quota. For a single creator uploading 1–2 videos/week, this is well within free quota.

**Complexity:** High. Estimated effort: 2–3 weeks.

---

### P4-02: Scheduled Processing

**What:** Creator uploads files on Sunday → processing starts automatically Monday morning.

**Why:** Eliminates the "open Colab → click run" manual step.

**Implementation notes:**
- This requires a persistent trigger system — which is the hardest free-tier challenge
- Options: GitHub Actions scheduled workflow (free, 2000 min/month) can send a webhook to a sleeping Render/Railway instance that wakes and triggers Colab via a persistent agent — complex
- Alternative: Just accept the manual Colab trigger. It is 30 seconds of work.
- **Recommendation:** Defer indefinitely. The manual step is not a real pain point.

**Complexity:** Very High. Cost risk: May require paid tier for reliable scheduled triggers.

---

### P4-03: Mobile Upload

**What:** Upload video files directly from the phone via the web app.

**Why:** Eliminates the need for a laptop for upload.

**Implementation notes:**
- Large video upload from phone (> 1GB) is unreliable on mobile browsers
- Would require resumable upload (tus protocol or Google Drive resumable upload API)
- Drive has a 5TB file size limit but mobile browser upload is practically limited to < 2GB in most cases
- **Recommendation:** Defer. Screen recordings are produced on a laptop anyway.

**Complexity:** High. Not recommended until mobile screen recording is a use case.

---

## 6. Long-Term Vision

Features that reflect the ultimate dream outcome — not committed, but held as a north star:

| Vision | Description |
|--------|-------------|
| Fully automated publishing | Upload raw recording → receive "Your video is live on YouTube" email |
| Content series awareness | System understands this video is part 3 of a series; adjusts intro/outro accordingly |
| Viewer retention learning | If YouTube analytics shows retention drop at specific edit patterns, system adjusts |
| Multi-format output | Same content edited for YouTube, LinkedIn, and Twitter/X simultaneously |
| Voice clone consistency | Creator's natural speaking pace preserved even after speed adjustments (via time-stretching) |

---

## 7. What Will Never Be In Scope

| Feature | Why Never |
|---------|----------|
| Multi-user / SaaS | Fundamental design choice |
| AI-generated B-roll | Creator explicitly excluded this |
| Face detection / facecam | No facecam in recordings |
| Paid API dependency | ₹0 constraint is permanent |
| Automatic deletion of user content | User controls deletion |

---

*Roadmap complete. All phases are subject to revision based on actual usage and creator feedback.*
