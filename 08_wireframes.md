# 08 — Wireframes

**Document Type:** Wireframes (ASCII)
**Version:** 1.0
**Note:** Phone-first layout. Desktop is same content, wider container.

---

## Screen 1 — Dashboard (No Active Project)

```
┌────────────────────────────────┐
│ ≡  AI Editor             ⚙️   │
├────────────────────────────────┤
│                                │
│      No active project         │
│                                │
│  ┌──────────────────────────┐  │
│  │   + New Project           │  │
│  └──────────────────────────┘  │
│                                │
│  ─────── Recent ──────────     │
│                                │
│  Project_2024-01-15   ✅ Done  │
│  [View Report] [Delete]        │
│                                │
│  Project_2024-01-08   ✅ Done  │
│  [View Report] [Delete]        │
│                                │
└────────────────────────────────┘
```

---

## Screen 2 — New Project Setup

```
┌────────────────────────────────┐
│ ←  New Project                 │
├────────────────────────────────┤
│                                │
│  Project Name                  │
│  ┌──────────────────────────┐  │
│  │ e.g. Building AI Chatbot  │  │
│  └──────────────────────────┘  │
│                                │
│  Select Videos from Drive      │
│  ┌──────────────────────────┐  │
│  │  📁 Browse Drive          │  │
│  └──────────────────────────┘  │
│                                │
│  Selected:                     │
│  ✅ recording_01.mp4  (4.2 GB) │
│  ✅ recording_02.mp4  (2.1 GB) │
│                                │
│  Storage used: 6.3 GB / 15 GB  │
│  ████████░░░░░░░░  42%         │
│                                │
│  ┌──────────────────────────┐  │
│  │  🚀 Start Processing      │  │
│  └──────────────────────────┘  │
│                                │
└────────────────────────────────┘
```

---

## Screen 3 — Processing In Progress

```
┌────────────────────────────────┐
│ ≡  AI Editor — Processing      │
├────────────────────────────────┤
│                                │
│  Building AI Chatbot           │
│  Started 2h 14m ago            │
│                                │
│  ██████████████░░░░  72%       │
│                                │
│  Current Stage:                │
│  🔄 Rendering edited video...  │
│                                │
│  ─── Checkpoint Status ──────  │
│  ✅ Transcription              │
│  ✅ Importance Detection       │
│  ✅ Cut Planning               │
│  ✅ Zoom Planning              │
│  ✅ Shorts Detection           │
│  ✅ Metadata Generation        │
│  🔄 Rendering          (now)   │
│  ○  Packaging                  │
│                                │
│  Est. remaining: ~45 min       │
│  Retry count: 0                │
│                                │
│  ┌──────────────────────────┐  │
│  │  Open Colab Notebook      │  │
│  └──────────────────────────┘  │
│                                │
└────────────────────────────────┘
```

---

## Screen 4 — Processing Failed

```
┌────────────────────────────────┐
│ ≡  AI Editor — Attention       │
├────────────────────────────────┤
│                                │
│  ⚠️  Processing Failed         │
│                                │
│  Project: Building AI Chatbot  │
│  Failed at: Rendering          │
│  Retries: 3/3                  │
│                                │
│  Error:                        │
│  ┌──────────────────────────┐  │
│  │ FFmpeg ran out of disk    │  │
│  │ space during render.      │  │
│  │ Free up Drive storage.    │  │
│  └──────────────────────────┘  │
│                                │
│  Last checkpoint: Metadata ✅  │
│  (Resume will skip completed   │
│  stages)                       │
│                                │
│  ┌──────────────────────────┐  │
│  │  ↩ Resume from Checkpoint │  │
│  └──────────────────────────┘  │
│                                │
│  ┌──────────────────────────┐  │
│  │  🗑 Delete Project        │  │
│  └──────────────────────────┘  │
│                                │
└────────────────────────────────┘
```

---

## Screen 5 — Review Screen (Tab 1: Video)

```
┌────────────────────────────────┐
│ ←  Review — Building AI Chatbot│
├────────────────────────────────┤
│  [Video] [Shorts] [Metadata]   │
│  [Report]                      │
├────────────────────────────────┤
│                                │
│  ┌──────────────────────────┐  │
│  │                           │  │
│  │   ▶  Preview (720p)       │  │  ← streamable from Drive
│  │   31:42 / 45:17           │  │
│  │                           │  │
│  └──────────────────────────┘  │
│                                │
│  Original: 1h 22m              │
│  Edited:   45m 17s  (45% cut)  │
│  Segments removed: 127         │
│  Segments compressed: 43       │
│                                │
│  ┌──────────────────────────┐  │
│  │  📥 Download Full Quality │  │
│  └──────────────────────────┘  │
│                                │
└────────────────────────────────┘
```

---

## Screen 6 — Review Screen (Tab 2: Shorts)

```
┌────────────────────────────────┐
│ ←  Review — Shorts (4 found)   │
├────────────────────────────────┤
│  [Video] [Shorts] [Metadata]   │
│  [Report]                      │
├────────────────────────────────┤
│                                │
│  Short #1 — 0:47               │
│  "How LLMs decide what to say" │
│  ┌──────┐                      │
│  │ ▶ 9:16│  [Preview] [Save]   │
│  └──────┘                      │
│                                │
│  Short #2 — 1:12               │
│  "The prompt that broke Claude"│
│  ┌──────┐                      │
│  │ ▶ 9:16│  [Preview] [Save]   │
│  └──────┘                      │
│                                │
│  Short #3 — 0:34               │
│  "One-line fix for hallucin..."│
│  ┌──────┐                      │
│  │ ▶ 9:16│  [Preview] [Save]   │
│  └──────┘                      │
│                                │
│  ┌──────────────────────────┐  │
│  │  📥 Download All Shorts   │  │
│  └──────────────────────────┘  │
│                                │
└────────────────────────────────┘
```

---

## Screen 7 — Review Screen (Tab 3: Metadata)

```
┌────────────────────────────────┐
│ ←  Review — Metadata           │
├────────────────────────────────┤
│  [Video] [Shorts] [Metadata]   │
│  [Report]                      │
├────────────────────────────────┤
│                                │
│  TITLES (3 options)            │
│  ○ I Built an AI Chatbot With  │
│    Claude in 45 Minutes        │
│  ○ Building a Real AI App:     │
│    What Nobody Tells You       │
│  ○ CS Student Builds AI Tool   │
│    (Full Build Walkthrough)    │
│                                │
│  DESCRIPTION                   │
│  ┌──────────────────────────┐  │
│  │ In this video, I walk     │  │
│  │ through building a full   │  │
│  │ AI chatbot using Claude   │  │
│  │ API...              [more] │  │
│  └──────────────────────────┘  │
│                                │
│  HASHTAGS                      │
│  #AI #BuildWithClaude          │
│  #MachineLearning #CStutorial  │
│  #PythonProject ...            │
│                                │
│  CHAPTERS                      │
│  00:00 Introduction            │
│  02:14 Setting up the API      │
│  08:30 Building the backend    │
│  ...                           │
│                                │
└────────────────────────────────┘
```

---

## Screen 8 — Review Screen (Tab 4: Edit Report)

```
┌────────────────────────────────┐
│ ←  Review — Edit Decisions     │
├────────────────────────────────┤
│  [Video] [Shorts] [Metadata]   │
│  [Report]                      │
├────────────────────────────────┤
│                                │
│  127 segments removed          │
│   43 segments compressed       │
│   12 zoom events               │
│    4 shorts extracted          │
│                                │
│  ─── Sample Decisions ───────  │
│                                │
│  [00:04:12 - 00:06:33] REMOVED │
│  Reason: No speech. No         │
│  activity. Score: 0.04         │
│                                │
│  [00:08:45 - 00:09:10] 6x SPEED│
│  Reason: Compilation/loading   │
│  screen detected.              │
│                                │
│  [00:11:22 - 00:11:48] ZOOM    │
│  Reason: Trigger phrase "look  │
│  at this" + cursor at          │
│  code block.                   │
│                                │
│  [Full report in download ZIP] │
│                                │
└────────────────────────────────┘
```

---

## Screen 9 — Feedback Submission

```
┌────────────────────────────────┐
│ ←  Rate This Edit              │
├────────────────────────────────┤
│                                │
│  How well did the AI edit      │
│  this video?                   │
│                                │
│   1  2  3  4  5  6  7  8  9 10│
│   ○  ○  ○  ○  ○  ○  ●  ○  ○  ○│
│              Rating: 7          │
│                                │
│  Specific feedback (optional): │
│  ┌──────────────────────────┐  │
│  │ The explanation at 8:30   │  │
│  │ was cut too aggressively. │  │
│  │ Short #2 was perfect.     │  │
│  └──────────────────────────┘  │
│                                │
│  ┌──────────────────────────┐  │
│  │  Submit Feedback          │  │
│  └──────────────────────────┘  │
│                                │
│  Your feedback trains the      │
│  system to edit like you.      │
│                                │
└────────────────────────────────┘
```

---

## Screen 10 — Style Profile

```
┌────────────────────────────────┐
│ ≡  My Editor Profile           │
├────────────────────────────────┤
│                                │
│  Projects processed: 7         │
│  Avg rating: 7.4 / 10          │
│  Feedback calibrations: 23     │
│                                │
│  ─── Current Preferences ────  │
│                                │
│  Long-form Editing             │
│  • Keep explanations ≥ 90s     │
│  • Cut silence > 2.1s          │
│  • Zoom: moderate frequency    │
│  • Preserve mistakes + lessons │
│                                │
│  Shorts                        │
│  • Target: 45–80s              │
│  • Prefer: concept explanations│
│                                │
│  Metadata                      │
│  • Titles: educational, direct │
│  • Avoid clickbait             │
│                                │
│  ─── Learning Source ────────  │
│  Reference weight:   35%       │
│  Feedback weight:    65%       │
│                                │
└────────────────────────────────┘
```

---

*Wireframes complete. See 09_database_schema.md for data model.*
