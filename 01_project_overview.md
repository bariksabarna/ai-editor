# 01 — Project Overview

**Document Type:** Project Overview
**Version:** 1.0
**Status:** Approved
**Classification:** Personal Use — Single Creator

---

## 1. What This Project Is

A personal, AI-powered video editing assistant built entirely on free infrastructure. It takes raw screen recordings of coding sessions, AI tool walkthroughs, and educational tutorials, and automatically transforms them into publish-ready YouTube content.

This is not a SaaS. It is not a product. It is a personal tool designed around one creator, one workflow, and zero ongoing cost.

---

## 2. The Problem Being Solved

The creator is a Computer Science student who:

- Regularly records screen sessions while learning, building, and exploring AI tools
- Wants to share this content on YouTube as educational material
- Has very limited time available for post-production editing
- Has no budget for paid editing software, AI APIs, or cloud services
- Currently faces hours of manual editing work per video

The result is that valuable educational content either goes unshared or gets published in raw, unedited form that harms viewer retention and production quality.

---

## 3. The Solution

An end-to-end automated pipeline that:

1. Accepts raw screen recordings as input
2. Transcribes every word spoken
3. Understands what content is educationally important (and must never be cut)
4. Automatically removes silence, dead time, and idle periods
5. Compresses repetitive or loading sections
6. Applies context-aware zoom on important code and UI
7. Extracts engaging moments as vertical Shorts
8. Generates titles, descriptions, hashtags, and chapters
9. Explains every editing decision made
10. Learns the creator's preferences over time from feedback
11. Delivers a review-ready ZIP package via email notification

---

## 4. Core Design Principles

### 4.1 Educational Value Is Sacred
The system will never aggressively cut for retention at the cost of educational clarity. A 10-minute explanation that is coherent and important must be preserved. The default behavior when uncertain is to keep the content.

### 4.2 The System Learns To Become Your Editor
Generic auto-editors apply fixed rules. This system starts with learned patterns from reference videos and evolves through creator feedback until it reflects personal style. It is designed to become progressively more accurate to one person's preferences over time.

### 4.3 Every Decision Is Explainable
No black-box editing. Every cut, every speed-up, every zoom has a stated reason that the creator can read in the report. This is a prerequisite for trust and for improving the system through feedback.

### 4.4 Zero Cost Is Non-Negotiable
Every infrastructure component is free. No component may require a credit card, subscription, or paid API. All AI models used are either open-source running on free compute, or free-tier API services. This constraint is permanent.

### 4.5 Asynchronous By Design
The creator uploads, clicks Start, and leaves. Processing happens in the background over hours. The creator returns when notified by email. There is no requirement to watch a progress bar.

---

## 5. Technical Identity

| Attribute | Value |
|-----------|-------|
| Type | Personal productivity tool |
| Users | 1 (creator only) |
| Budget | ₹0 |
| Compute | Google Colab (free tier), local machine as fallback |
| Storage | Google Drive (15GB free tier) |
| State Layer | Firebase Firestore (free tier) |
| Frontend Hosting | Vercel (free tier) |
| AI Models | Whisper (ASR), Groq API free tier (LLM), Gemini Flash free tier (LLM backup) |
| Video Engine | FFmpeg |
| Email | Gmail SMTP |
| OS Assumption | Linux (creator's machine), Linux (Colab runtime) |
| Input Resolution | 1920 × 1050 |
| Output Formats | MP4 (long-form), MP4 (Shorts, 9:16), JSON/TXT (metadata), Markdown (reports) |

---

## 6. What This System Is Not

- Not a commercial video editor
- Not a SaaS platform
- Not multi-user
- Not real-time
- Not a replacement for intentional storytelling (it assists, it does not create)
- Not guaranteed to perfectly detect all important content on the first run (learning improves this over time)

---

## 7. The Dream Outcome

```
Record Video
    ↓
Upload
    ↓
Click Start → Open Colab → Leave
    ↓
Sleep / Study / Live Life
    ↓
Receive Email: "Your video is ready"
    ↓
Open phone
    ↓
Review edited video, Shorts, metadata
    ↓
Rate the output
    ↓
Download ZIP
    ↓
Publish
```

Every design decision in this project exists to make this workflow reliable, zero-cost, and progressively smarter over time.

---

## 8. Long-Term Vision

The system should gradually evolve so that:

- Reference video learning provides a starting baseline
- Creator feedback refines cut/keep judgment over dozens of videos
- Metadata quality improves as the system learns channel-specific terminology
- Shorts detection aligns with what actually performs well for this creator
- Eventually, the system operates as a trusted personal editor with minimal review needed before publishing

---

*Document status: Final. Approved for downstream document generation.*
