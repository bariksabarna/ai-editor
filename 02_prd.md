# 02 — Product Requirements Document (PRD)

**Document Type:** PRD
**Version:** 1.0
**Status:** Approved
**Owner:** Creator (Single User)

---

## 1. Problem Statement

A Computer Science student who creates educational screen-recording content for YouTube faces an unsustainable editing workload. Raw recordings of coding sessions, AI tool walkthroughs, and learning journeys require hours of manual editing to reach publish quality. This editing burden consumes time better spent on learning and building. No existing free tool adequately addresses the specific combination of educational content preservation, personal style learning, and zero-budget operation.

---

## 2. Vision

Build a personal AI editing assistant that knows this creator's style, understands what is educationally important, and reliably transforms raw screen recordings into publish-ready YouTube content — all without any ongoing cost or manual intervention beyond upload and review.

---

## 3. Goals

| ID | Goal |
|----|------|
| G-01 | Eliminate the manual editing bottleneck entirely for routine videos |
| G-02 | Preserve 100% of educationally important content across all edits |
| G-03 | Learn and refine the creator's editing preferences over time |
| G-04 | Operate at exactly ₹0 ongoing cost |
| G-05 | Require the creator's attention for no longer than 10–15 minutes per video (review + download) |
| G-06 | Produce Shorts that can be published without manual vertical cropping |
| G-07 | Generate metadata that requires minimal manual refinement |
| G-08 | Be accessible from a phone anywhere, at any time |

---

## 4. Non-Goals

| ID | Non-Goal | Reason |
|----|----------|--------|
| NG-01 | Multi-user support | Personal tool by design |
| NG-02 | Real-time editing or preview during processing | Async-first design |
| NG-03 | Direct YouTube/platform publishing | Out of MVP scope |
| NG-04 | Facecam integration or multi-track video | Creator uses screen-only recordings |
| NG-05 | AI-generated B-roll or stock footage insertion | Original footage only |
| NG-06 | Custom subtitles/captions system | Low priority; deferred |
| NG-07 | Advanced motion graphics | Out of scope |
| NG-08 | Commercial or team licensing | Not a product |
| NG-09 | SLA guarantees or uptime commitments | Personal tool on free infrastructure |

---

## 5. Success Metrics

| Metric | Target |
|--------|--------|
| Editing time saved per video | ≥ 80% reduction vs. manual |
| Important content preserved | 100% (zero educational cuts) |
| Creator review + approval time | ≤ 15 minutes per video |
| Pipeline completion rate (no failure) | ≥ 90% of runs complete without manual intervention |
| Checkpoint recovery rate | 100% of interrupted pipelines resume from last checkpoint |
| Cost per month | ₹0 |
| Metadata usability | Creator publishes metadata with ≤ 20% manual edits |
| Feedback loop convergence | After 10 projects, creator rates outputs ≥ 7/10 average |

---

## 6. Persona

**Creator**

| Attribute | Value |
|-----------|-------|
| Role | Computer Science student |
| Technical Level | Intermediate (can run notebooks, understands cloud basics) |
| Time Available | Limited; editing is a secondary activity |
| Primary Goals | Learn CS, build projects, share educational content |
| Device | Phone (primary review), laptop (upload) |
| Content Type | Coding sessions, AI tool exploration, project builds, learning journeys |
| Pain Point | Hours of editing per video, no budget for paid tools |
| Expectation | Upload and walk away; return to a ready-to-publish package |

---

## 7. User Stories

### Core Processing

**US-01:** As a creator, I want to upload raw screen recordings to the system, so that I can start the processing pipeline without any manual editing work.

**US-02:** As a creator, I want the system to transcribe my recordings, so that the AI can understand what I said and identify important content.

**US-03:** As a creator, I want the system to automatically remove silence and idle periods, so that my final video has good pacing without me trimming it manually.

**US-04:** As a creator, I want the system to speed up loading screens and repetitive sections, so that viewers don't experience unnecessary dead time.

**US-05:** As a creator, I want the system to apply zoom on important code and UI elements, so that viewers can clearly read what I'm explaining.

**US-06:** As a creator, I want the system to always keep content when it's uncertain, so that I never lose important explanations due to over-aggressive editing.

### Shorts

**US-07:** As a creator, I want the system to automatically identify engaging or high-value moments and extract them as vertical 9:16 Shorts, so that I can publish short-form content without additional work.

**US-08:** As a creator, I want Shorts to be cropped intelligently from the horizontal source, focusing on the most relevant screen region, so that the content is still readable and coherent.

### Metadata

**US-09:** As a creator, I want the system to generate a title, description, hashtags, and chapter markers, so that I can publish with minimal metadata work.

**US-10:** As a creator, I want chapter timestamps to reflect the actual topic structure of my video, so that viewers can navigate to relevant sections.

**US-11:** As a creator, I want a thumbnail composition prompt, so that I can create or commission a thumbnail without AI generating it automatically.

### Notifications and Progress

**US-12:** As a creator, I want to receive an email when processing completes (or fails), so that I don't have to monitor the pipeline manually.

**US-13:** As a creator, I want to see which processing stage is running and what percentage is complete, so that I can estimate when my video will be ready.

### Review and Download

**US-14:** As a creator, I want to preview the edited video and Shorts in a browser before downloading, so that I can decide whether to accept or request regeneration.

**US-15:** As a creator, I want to download a single ZIP file containing the edited video, Shorts, metadata, and reports, so that I have everything organized in one place.

**US-16:** As a creator, I want to read an explanation for every cut, speed-up, and zoom decision, so that I understand why the system made each choice.

### Learning and Feedback

**US-17:** As a creator, I want to rate my output on a 1–10 scale and add feedback text, so that the system can learn my preferences over time.

**US-18:** As a creator, I want repeated feedback patterns to cause larger adjustments to the system's behavior, so that it converges toward my style over many projects.

**US-19:** As a creator, I want to upload reference videos so the system can learn a baseline editing style before I have any of my own processed content.

**US-20:** As a creator, I want to view the system's current learned preferences, so that I understand how it is calibrated at any given time.

### System Management

**US-21:** As a creator, I want to delete a completed project to free up storage, so that I can maintain available space within the 15GB Drive limit.

**US-22:** As a creator, I want the system to resume from the last completed checkpoint if Colab disconnects, so that I never lose hours of processing progress.

---

## 8. Feature Prioritization

### MVP (Phase 1)

| Feature | Priority | Notes |
|---------|----------|-------|
| Video upload to Google Drive | P0 | Foundational |
| Whisper transcription | P0 | Foundational |
| Transcript-based importance detection (LLM) | P0 | Core capability |
| Silence/idle removal | P0 | Core editing |
| Dead-time speed compression | P0 | Core editing |
| Zoom on important content | P1 | Core editing |
| Checkpoint system | P0 | Required for Colab reliability |
| Failure recovery and retries | P0 | Required for reliability |
| Progress tracking (Firestore) | P0 | Required for UX |
| Email notifications (success + failure) | P1 | Async workflow requirement |
| Explainability report | P1 | Trust and feedback requirement |
| Shorts extraction (9:16) | P1 | Creator-stated MVP requirement |
| Metadata generation (titles, desc, tags, chapters) | P1 | Creator-stated MVP requirement |
| Review screen (preview + metadata) | P1 | UX requirement |
| Rating and feedback submission | P1 | Learning system entry point |
| ZIP download | P0 | Delivery mechanism |
| Project deletion | P1 | Storage management |

### Phase 2

| Feature | Priority | Notes |
|---------|----------|-------|
| Reference video style learning | P2 | Complex; deferred from MVP |
| Separate learning models per output type | P2 | After single-model validation |
| Thumbnail prompt generation | P2 | Low effort but deferred |
| Feedback pattern aggregation and auto-adjustment | P2 | Requires feedback history |
| Style profile display in UI | P2 | Transparency feature |

### Phase 3

| Feature | Priority | Notes |
|---------|----------|-------|
| Advanced zoom targeting | P3 | Vision AI integration |
| Direct YouTube chapter injection | P3 | Platform integration |
| Subtitle/caption generation | P3 | Low priority per creator |
| Learning model versioning and rollback | P3 | Advanced stability feature |

---

## 9. Acceptance Criteria (High-Level)

Full acceptance criteria are in `24_acceptance_criteria.md`. Summary:

- All stated MVP features function end-to-end on a 1-hour test recording
- No educational content is removed without being flagged as "uncertain" and defaulting to keep
- Checkpoint system can be interrupted at any stage and resumed to completion
- Email is delivered within 5 minutes of completion or failure
- ZIP package is organized per the defined structure
- Creator can review preview and submit feedback in one session from a phone
- Cost remains ₹0 after any number of completed projects

---

## 10. Constraints

| Constraint | Details |
|------------|---------|
| Budget | Exactly ₹0. Any feature requiring a paid service is out of scope. |
| Compute | Google Colab free tier (with session limits and quota). Must design around disconnects. |
| Storage | 15GB Google Drive total. Input + output + checkpoint must coexist within this limit. |
| LLM | Only free-tier API services (Groq, Gemini Flash) or locally run open-source models on Colab. |
| User count | One. No account system, no authentication beyond Google OAuth for Drive/Firebase. |
| Output | YouTube-compatible formats only (MP4 H.264, standard aspect ratios). |

---

## 11. Dependencies

| Dependency | Purpose | Risk |
|------------|---------|------|
| Google Colab free tier | Primary compute | Session limits, quota, disconnects |
| Google Drive API | Storage read/write | 15GB limit, rate limits |
| Firebase Firestore | Job state, progress, profile, feedback | Free tier limits (50K reads, 20K writes/day) |
| Groq API free tier | LLM inference (importance, metadata) | Free tier may change; fallback to Gemini |
| Gemini Flash API free tier | LLM backup | Free tier limits |
| Whisper (open source) | Transcription | No external dependency; runs on Colab |
| FFmpeg | Video processing | No external dependency |
| Gmail SMTP | Email notifications | Requires app password; 500 emails/day limit |
| Vercel | Frontend hosting | Free tier; sufficient for single user |

---

*Document complete. See 03_srs.md for technical specifications.*
