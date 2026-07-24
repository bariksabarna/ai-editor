# Requirements Audit — Personal AI Editing Assistant

**Version:** 1.0
**Auditor Roles:** Principal Software Architect · Principal Product Manager · Senior AI Systems Engineer · Senior Backend Engineer · Senior DevOps Engineer · Senior QA Lead
**Source:** contextaieditor.md
**Status:** 🔴 INCOMPLETE — Critical Questions Required Before Document Generation
**Date:** 2026-06-04

---

> **STOP NOTICE**
> This audit has identified 14 confirmed conflicts, 31 pieces of missing information, and 9 high-severity technical risks. Document generation is BLOCKED until the question section at the end of this file is answered. This is not a formality — several of these gaps could invalidate entire architectural choices.

---

## Section 1 — Confirmed Requirements

These are explicitly stated in the context document. They are taken as hard constraints.

| ID | Requirement | Source Section |
|----|-------------|---------------|
| CR-01 | Budget is exactly ₹0. No paid APIs, subscriptions, cloud spending, or paid AI services. | §4 |
| CR-02 | Single user only. No multi-user, no SaaS, no collaborators. | §3 |
| CR-03 | OS is Linux. | §7 |
| CR-04 | Input is screen recording with embedded audio. No separate mic file. | §6 |
| CR-05 | Input video count: 1–4 videos per project. | §6 |
| CR-06 | Input duration: ~1 minute minimum, 2+ hours maximum, potentially 5 hours in future. | §6 |
| CR-07 | Resolution: 1920 × 1050 (non-standard — not 1080p). | §7 |
| CR-08 | No facecam. Screen-only content. | §7 |
| CR-09 | Dark mode recordings (VS Code, terminal, browser in dark mode). | §7 |
| CR-10 | Editing priority: Educational Value > Accuracy > Retention > Visual Polish. | §8 |
| CR-11 | Remove: long silence, idle periods, no speaking + no activity simultaneously. | §9 |
| CR-12 | Speed up: waiting, loading, repetitive actions. | §9 |
| CR-13 | Zoom: important code, important UI, important explanations — not arbitrary timing. | §9 |
| CR-14 | The AI must determine what should NEVER be cut. This is the highest-value capability. | §10 |
| CR-15 | Transcript importance must outweigh visual activity in importance scoring. | §10 |
| CR-16 | Initial training: ~100 reference videos uploaded and analyzed. | §11 |
| CR-17 | After learning, reference videos can be deleted. Only the learned profile remains. | §11 |
| CR-18 | Storage concern: Google Drive storage is limited. | §11 |
| CR-19 | Learning hierarchy: Phase 1 = reference videos (base style). Phase 2 = creator feedback (personal style). | §12 |
| CR-20 | Creator feedback always wins over reference learning eventually. | §12 |
| CR-21 | Feedback scale: 1–10 with optional text. | §13 |
| CR-22 | Small changes after isolated feedback. Large changes after repeated patterns. | §14 |
| CR-23 | Five similar complaints trigger major adjustment. | §14 |
| CR-24 | Separate learning systems for: Long-form Editing, Shorts, Titles, Descriptions, Hashtags. | §15 |
| CR-25 | Workflow: Upload → Start → Leave → Process → Email → Return → Review → Rate → Download ZIP → Delete. | §16 |
| CR-26 | Website is phone-first, desktop supported. | §17 |
| CR-27 | UI shows: current stage, progress %, estimated time, checkpoint status, retry count. | §17 |
| CR-28 | Processing stages include: Transcription, Analysis, Importance Detection, Cut Planning, Zoom Planning, Shorts Detection, Metadata Generation, Rendering. | §18 |
| CR-29 | Each stage saves a checkpoint. If interrupted, resume from last checkpoint. Never restart full workflow. | §19 |
| CR-30 | Auto-retry: 3 attempts per stage. After repeated failure, email the creator. | §20 |
| CR-31 | Email on failure (with error, stage, reason) and on success (project completed). | §21 |
| CR-32 | Output ZIP: edited_video.mp4, shorts/, metadata/, reports/, feedback/. | §22 |
| CR-33 | Metadata output: titles, descriptions, hashtags, chapters. | §23 |
| CR-34 | Thumbnail: generate thumbnail_prompt.md, not actual image. | §24 |
| CR-35 | Shorts: based on educational value + engaging moments. Original footage only. No AI-generated content. | §25 |
| CR-36 | Subtitles: low priority initially. Can be skipped in first version. | §26 |
| CR-37 | System must explain every cut and zoom decision with a reason. | §27 |
| CR-38 | Review screen before download: edited video preview, shorts preview, titles, description, tags, reports. | §28 |
| CR-39 | System must display current learned preferences to creator. | §29 |
| CR-40 | Projects persist until creator manually clicks Delete. No auto-deletion. | §30 |
| CR-41 | One active project at a time. No queue. | §31 |

---

## Section 2 — Derived Requirements

These are not explicitly stated but are logically required for the system to function.

| ID | Derived Requirement | Reasoning |
|----|---------------------|-----------|
| DR-01 | A free Automatic Speech Recognition (ASR) model is needed for transcription. | CR-14 requires transcript-level importance detection. CR-01 prohibits paid APIs. Only viable free option is OpenAI Whisper (open source, runs locally). |
| DR-02 | A language model or NLP system is needed for importance detection. | CR-14 requires the system to understand what should never be cut, implying semantic understanding of educational content. Requires LLM or fine-tuned NLP. |
| DR-03 | A free video processing framework is needed. | FFmpeg is the only realistic zero-budget option for cutting, speed-ramping, zoom, and rendering. |
| DR-04 | A persistent database is needed for style profiles, project state, checkpoints, feedback, and learned preferences. | CR-19–CR-24 require persistent multi-category learning that survives between sessions. |
| DR-05 | The system needs a long-running backend process capable of handling 2–5 hour videos. | CR-06 and CR-25 require background processing while the creator leaves. |
| DR-06 | The backend needs to survive a browser/session close and continue processing. | CR-25: Creator leaves website. Process must continue independently. |
| DR-07 | A free email delivery service is needed. | CR-31 requires email notifications. Must be free per CR-01. |
| DR-08 | A free web hosting platform is needed for the frontend. | CR-17 implies a website interface. Must be free. |
| DR-09 | A backend API layer is needed to connect the frontend to processing jobs. | The review screen (CR-38) and progress tracking (CR-27) require a live API connection between frontend and backend. |
| DR-10 | Silence detection must be audio-based, not just visual activity-based. | CR-11 requires detecting "no speaking + no activity" simultaneously. Audio analysis is mandatory. |
| DR-11 | Video activity detection is needed (typing, mouse movement, screen changes). | CR-09 requires understanding "what is happening on screen" to avoid cutting active moments. Requires CV or frame diff analysis. |
| DR-12 | The style profile from reference videos must encode extractable, reusable features. | CR-17: After reference videos are deleted, only the learned profile remains. The profile must be complete enough to guide editing without the videos. |
| DR-13 | Shorts must be extracted as standalone MP4 clips, trimmed from original footage. | CR-35 specifies original footage only. Shorts are sub-clips, not separate productions. |
| DR-14 | Chapter markers must be generated in YouTube-compatible format (timestamp + title). | CR-33 includes chapters as metadata output. These must be actionable timestamps. |
| DR-15 | The review screen requires video streaming or pre-rendering of preview. | CR-38 requires previewing edited video and shorts before download. A large MP4 can't be streamed inline easily from Google Drive on mobile. |
| DR-16 | Zoom implementation must be coordinate-based (crop + scale on a specific screen region). | CR-13 requires zooming on specific elements (code block, UI). This requires identifying target region coordinates. |
| DR-17 | Audio normalization or noise reduction is likely needed. | Screen recordings often have inconsistent audio levels. The system should produce clean audio without paid tools. |
| DR-18 | The feedback system must store historical feedback per project and aggregate patterns over time. | CR-23 requires five similar complaints to trigger major adjustment. This requires feedback history and pattern detection. |
| DR-19 | A background task queue is needed to manage stage execution, checkpoints, and retries. | CR-29 and CR-30 require stage-level retry logic and checkpoint persistence, implying a managed task runner. |
| DR-20 | Google Drive must be used as the primary file storage layer. | CR-17 explicitly mentions Google Drive. CR-01 requires free storage. Google Drive is the only explicitly named storage. |

---

## Section 3 — Assumptions

These are assumptions that had to be made due to missing information. Each is a risk. Every one must be confirmed.

| ID | Assumption | Risk if Wrong |
|----|------------|---------------|
| AS-01 | The creator has a local Linux machine with sufficient RAM (≥16GB) to run Whisper and a local LLM. | If machine is underpowered, transcription and importance detection become infeasible locally. |
| AS-02 | Google Colab (free tier) or the local machine is the compute environment for processing. | If neither is available or suitable, there is no viable free compute platform. |
| AS-03 | The creator has access to at least 15–30GB of free Google Drive storage for this project. | Reference videos + outputs could exhaust a 15GB free tier rapidly. |
| AS-04 | The ~100 reference videos are publicly available YouTube videos (not private recordings). | If they are private, download mechanisms differ. |
| AS-05 | The creator has intermediate programming ability and can run backend services locally. | If not, a "no-code" constraint must be added — changing the entire architecture. |
| AS-06 | Email notifications will use a free SMTP service (e.g., Gmail SMTP, Brevo free tier, Resend free tier). | Free email services have daily/monthly send limits; for a single user this is unlikely to be a problem, but must be confirmed. |
| AS-07 | The website frontend will be hosted on Vercel, Netlify, or GitHub Pages (all free). | These platforms have build minutes and bandwidth limits, but are sufficient for a single-user personal tool. |
| AS-08 | Output video quality will match input quality (1920×1050, same codec/bitrate as source). | No quality preference was stated. This is a significant file size implication. |
| AS-09 | The creator is comfortable waiting longer processing times in exchange for zero cost. | If the creator needs fast turnaround (< 1 hour for a 2-hour video), local CPU-only processing is unlikely to meet that expectation. |
| AS-10 | The style profile will be stored as structured JSON/database records, not as raw model weights. | Storing actual fine-tuned model weights is GB-scale and would exhaust storage. Profile must be parametric. |
| AS-11 | Shorts are 30–90 seconds in duration and vertical (9:16) or kept horizontal. | No duration or aspect ratio specified for Shorts. |
| AS-12 | The system will run as a local server (e.g., FastAPI) on the creator's machine, with the website calling it. | No backend hosting platform was specified. This is the most viable free option, but requires the machine to be on during processing. |
| AS-13 | Video processing for a 2-hour video on CPU only may take 4–12 hours depending on hardware. | Creator must be comfortable with overnight processing. |
| AS-14 | The creator's Google Drive is mounted or accessible via API during processing. | If using Colab, Drive mounting is standard. If local, Drive API or rclone must be used. |

---

## Section 4 — Conflicts

These are direct contradictions within the stated requirements or between requirements and technical reality.

| ID | Conflict | Severity |
|----|----------|----------|
| CON-01 | **"Leave the website and come back later" vs. Google Colab Free Tier.** Colab free tier disconnects after ~90 minutes of inactivity and has daily GPU usage limits. Processing a 2+ hour video cannot be reliably "left alone" on free Colab without session management hacks. These are against Colab's Terms of Service. | 🔴 CRITICAL |
| CON-02 | **"₹0 budget" vs. "AI must understand content importance."** True content importance detection at the transcript semantic level requires a capable LLM. Free, locally-runnable LLMs (Mistral 7B, LLaMA 3 8B) require a machine with ≥16GB RAM and ideally a GPU. Running these on CPU is extremely slow. Paid APIs (OpenAI, Anthropic, Gemini) are explicitly prohibited. | 🔴 CRITICAL |
| CON-03 | **"₹0 budget" vs. "Learn from 100 reference videos."** Analyzing 100 YouTube videos means: downloading them (~50–150GB), transcribing each, extracting editing patterns, and building a profile. This is a one-time but massive compute and storage operation that may take days on free hardware. | 🔴 HIGH |
| CON-04 | **"Google Drive storage is limited" vs. "Store 100 reference videos for analysis."** Google Drive free tier is 15GB. 100 reference videos at even 10 minutes each at 720p = roughly 15–30GB. They cannot all fit on the free Drive simultaneously. | 🔴 HIGH |
| CON-05 | **"Reference videos can be deleted after learning" vs. "Learn editing style from them."** This is logically fine in principle, but the implementation challenge is: what exact features must be extracted and stored so the videos can be deleted without losing information? This is not trivially defined. The audit cannot define this without knowing what "editing style" means computationally. | 🟡 MEDIUM |
| CON-06 | **"Phone-first website" vs. "Upload 1–4 screen recordings."** Mobile browsers have file upload size limits and unreliable upload behavior for large files. Uploading a 2+ hour 1920×1050 recording from a phone is impractical (file may be 2–15GB). The upload step almost certainly requires a desktop/laptop. | 🟡 MEDIUM |
| CON-07 | **"Review edited video before download" vs. "No paid hosting."** Streaming a multi-GB edited video in a browser preview requires either: hosting the file somewhere streamable (Google Drive direct streaming is unreliable), or running a local server. This is solvable but has significant UX implications. | 🟡 MEDIUM |
| CON-08 | **"Transcript importance > Visual activity" vs. "No paid LLM."** The most powerful tool for transcript-based importance scoring is an LLM. Free local alternatives are slower and less accurate. This directly undermines the most important capability (CR-14). | 🔴 HIGH |
| CON-09 | **"Separate learning systems for Long-form, Shorts, Titles, Descriptions, Hashtags" vs. "Zero budget/complexity."** Five separate learning models with separate feedback loops is architecturally complex and storage-intensive. This is not a budget issue but a scope/complexity issue. For a solo student developer, this is a major undertaking. | 🟡 MEDIUM |
| CON-10 | **"No paid storage" vs. "Projects persist until manually deleted."** If the creator runs multiple projects before deleting old ones (violating the one-at-a-time rule accidentally), multiple large ZIPs accumulate in storage. On a 15GB Drive, 2–3 completed projects can exhaust storage. | 🟡 MEDIUM |
| CON-11 | **"No queue system" vs. "Checkpoint-based resume."** These two are compatible but the lack of a queue system means if the creator accidentally starts a second project (or system crashes), there is no safe recovery path beyond the checkpoint. The one-project rule must be enforced at the system level, not just by the creator. | 🟡 MEDIUM |
| CON-12 | **"Zoom on important code" vs. "No content understanding of code."** Identifying that a specific line of code is "important enough to zoom" requires either: semantic code understanding (LLM) or heuristics (cursor position, terminal output, etc.). Without content understanding, zoom decisions default to heuristics, which may be poor. | 🟡 MEDIUM |
| CON-13 | **"Automatic retries: 3 attempts" vs. "Checkpoint recovery."** If a stage fails 3 times and emails the creator, but the checkpoint saves partial progress, the system is in an ambiguous state. Does the creator restart from the last checkpoint manually? Automatically? This flow is undefined. | 🟡 MEDIUM |
| CON-14 | **"Email notifications" vs. "₹0 budget."** Free SMTP services (Gmail, Brevo, Resend, Mailgun) exist but have limits. Gmail SMTP requires app password setup and has daily limits. This is technically solvable but was not specified. | 🟢 LOW |

---

## Section 5 — Missing Information

These are facts that are completely unknown and cannot be assumed without creator input.

| ID | Missing Information | Why It Blocks |
|----|---------------------|---------------|
| MI-01 | **Creator's local machine specifications** (CPU model, RAM, GPU model and VRAM, available local storage) | This single fact determines whether local AI processing is feasible at all, which model sizes can run, and whether Colab is even needed. It affects 90% of the architecture. |
| MI-02 | **Primary compute environment** (local machine always on? Colab? Other?) | Every pipeline design choice depends on this. Local = one architecture. Colab = completely different architecture with session management. |
| MI-03 | **Available Google Drive storage capacity** (how many GB free?) | Determines storage strategy, whether reference videos can be batched-processed, and how many output projects can coexist. |
| MI-04 | **Creator's programming proficiency level** (beginner / intermediate / advanced, languages known) | Determines: can the creator run a FastAPI server? Install CUDA dependencies? Maintain a Python codebase? This changes the entire deliverable. |
| MI-05 | **Nature of the ~100 reference videos** (YouTube URLs? Private recordings? Already downloaded? Whose channel?) | Determines download pipeline, storage needs, and whether public YouTube data is being analyzed (which has ethical/ToS considerations). |
| MI-06 | **Preferred output video codec and quality** (same as input? H.264? H.265? What bitrate?) | Affects output file size, render time, and compatibility. |
| MI-07 | **Shorts format** (vertical 9:16 or horizontal? target duration range? maximum number per video?) | Shorts cropping from a horizontal 1920×1050 screen recording for vertical format requires significant implementation (intelligent cropping). Horizontal Shorts are far simpler. |
| MI-08 | **Free email service preference** (Gmail SMTP? Brevo? Resend? Any account already available?) | Blocks email notification implementation. |
| MI-09 | **Frontend hosting preference** (Vercel? Netlify? GitHub Pages? Self-hosted?) | Affects frontend architecture, deployment pipeline. |
| MI-10 | **Backend hosting decision** (local machine with ngrok tunnel? Colab with ngrok? Separate free tier service?) | This is the most critical infrastructure decision in the entire project. |
| MI-11 | **Processing time expectation** (acceptable to wait overnight? must complete within X hours?) | Determines whether CPU-only processing is acceptable or if GPU is mandatory. |
| MI-12 | **What "editing style" means from reference videos** (pace? cut frequency? zoom frequency? zoom regions? what exactly is being learned?) | Without defining what features are extracted, the learning engine cannot be designed. |
| MI-13 | **Maximum number of Shorts per video** | Affects Shorts detection algorithm scope and storage requirements. |
| MI-14 | **Audio quality handling** (does the creator want noise reduction? level normalization? or leave audio as-is?) | Affects audio pipeline complexity. |
| MI-15 | **Output video destination** (always YouTube? What format does YouTube require for upload?) | Metadata format (chapters, descriptions) must match YouTube's requirements. |
| MI-16 | **Speed-up multiplier preferences** (2x? 4x? 8x? for loading/idle sections) | Affects the Cut Planning algorithm and rendering parameters. |
| MI-17 | **Minimum silence duration to trigger removal** (1 second? 2 seconds? 5 seconds?) | Affects cut aggressiveness. |
| MI-18 | **The creator's YouTube channel niche/topics** (this would help the metadata generation LLM produce relevant tags) | Can improve metadata quality without requiring additional system complexity. |
| MI-19 | **Expected project turnaround** (how often does the creator publish? once a week? daily?) | Helps prioritize pipeline speed vs. quality tradeoffs. |
| MI-20 | **Preferred web framework** (React? Vue? plain HTML? Next.js?) for the frontend | Needed to design the UI specification. |
| MI-21 | **Feedback behavior after download** (can the creator revise ratings? or is feedback locked after submission?) | Affects the feedback data model design. |
| MI-22 | **How chapters are defined** (auto-detected from topic shifts? or manually specified by creator?) | Significantly affects chapter generation complexity. |
| MI-23 | **Zoom region definition method** (automatic from cursor/activity? or should creator be able to define important regions?) | Affects zoom planning algorithm design. |
| MI-24 | **What happens when importance detection is uncertain** (lean toward keeping content, or lean toward cutting?) | Critical algorithmic default — should align with the creator's preference for educational value. |
| MI-25 | **Whether the creator wants to approve the cut plan before rendering** (or fully automated?) | Could dramatically change the workflow and add a "review cut plan" step before compute-expensive rendering. |
| MI-26 | **Project naming and organization** (how does the creator identify projects? by date? video title? custom name?) | Affects the project management UI. |
| MI-27 | **Colab usage history** (has the creator used Colab? Are they comfortable with its limitations?) | If Colab is chosen as compute, many workarounds are needed. Creator must understand the tradeoffs. |
| MI-28 | **Whether the creator wants the system containerized** (Docker? or raw Python environment?) | Affects deployment and maintainability strategy. |
| MI-29 | **Whether any existing tools have been tried** (auto-editor, DaVinci Resolve, CapCut, etc.) | Helps understand what the creator knows doesn't work for their needs. |
| MI-30 | **Timeline expectation for building this system** (MVP in 2 weeks? 2 months? No deadline?) | Critical for phasing and MVP scope definition. |
| MI-31 | **What "important explanations" and "valuable mistakes" mean in the creator's content** (are there recognizable patterns? specific phrases? screen events that signal importance?) | Helps design the importance detection heuristics without requiring full LLM reasoning. |

---

## Section 6 — Technical Risks

Ranked by severity.

### Risk T-01 — LLM Content Understanding Without Budget
**Severity:** 🔴 CRITICAL
**Description:** The single most important capability (CR-14: what should never be cut) requires genuine natural language understanding of transcript content. This requires:
- A capable LLM (Mistral 7B, LLaMA 3 8B, or better), OR
- A fine-tuned sentence importance classifier, OR
- Rule-based keyword/phrase heuristics (significantly less intelligent)

Running Mistral 7B on CPU: ~6–15 tokens/second. Transcribing and analyzing a 2-hour video transcript is feasible but slow (30–90 minutes on CPU alone). If the creator's machine has no GPU, this becomes the dominant bottleneck.

**Mitigation:** Profile the creator's hardware first. Design importance detection to work in layers: fast heuristics first, LLM second only when uncertain.

---

### Risk T-02 — Google Colab Session Reliability
**Severity:** 🔴 CRITICAL (if Colab is the chosen compute)
**Description:** Colab free tier:
- Disconnects after 90 minutes of idle browser tab
- Has daily GPU quota (typically 2–4 hours GPU/day on free tier)
- Terminates sessions after 12 hours maximum
- Provides no persistent file system (must use Drive or re-download)
- Prohibits automated session keep-alive scripts in Terms of Service

A 2-hour video processing pipeline that takes 4–8 hours on Colab free CPU cannot be reliably completed in a single unattended session.

**Mitigation:** If Colab is used, must design aggressive checkpoint saves after every micro-stage, so resuming is nearly instant. Or: use the creator's local machine instead (always more reliable for unattended processing).

---

### Risk T-03 — Storage Exhaustion
**Severity:** 🔴 HIGH
**Description:** A 2-hour 1920×1050 screen recording can be 3–15GB depending on codec. 4 such recordings = up to 60GB. Google Drive free tier = 15GB. Even a single project might not fit.

Furthermore, downloading 100 reference YouTube videos for style learning requires temporary storage that may be 20–150GB.

**Mitigation:** Must define a storage strategy before architecture. Options:
- Process locally, never store raw videos on Drive (only outputs)
- Use Drive only for outputs and style profile
- Use external HDD if available
- Process reference videos in small batches

---

### Risk T-04 — Whisper Transcription Time
**Severity:** 🟡 MEDIUM-HIGH
**Description:** OpenAI Whisper (open-source) is the only viable free ASR. On CPU only:
- Whisper `base` model: ~1–2x real-time (1 hour audio = 30–60 min transcription)
- Whisper `large-v3` model: ~4–8x real-time on CPU (1 hour audio = 4–8 hours)
- On GPU (CUDA): Whisper `large-v3` = near real-time

For 2-hour videos with no GPU, transcription alone could take 2–16 hours depending on model size.

**Mitigation:** Use Whisper `small` or `medium` for acceptable accuracy/speed balance on CPU. Confirm GPU availability first.

---

### Risk T-05 — Reference Video Style Learning Feasibility
**Severity:** 🔴 HIGH
**Description:** "Learning editing style" from 100 reference YouTube videos is conceptually vague and technically complex:

What does the system learn?
- Cut frequency? (measurable)
- Zoom timing and zoom region? (partially measurable from downloaded video analysis)
- Pacing? (measurable by cuts/minute, average segment length)
- What is NOT cut? (unknowable from final edited video — we only see the kept content)

The most useful learning would come from cut patterns, but a downloaded YouTube video only shows the final edited result. The system cannot observe what was cut from the reference editor's raw footage.

Therefore, learning from reference videos is necessarily limited to:
- Output pacing (segments/minute, average segment duration)
- Zoom frequency and approximate timing
- Transition style
- Audio characteristics

It CANNOT learn what the reference editor considered "important" vs. "not important" — that requires access to raw + edited pairs.

**Mitigation:** Reframe "learning from reference videos" as "learning output style metrics" not "learning editorial judgment." Editorial judgment must come from creator feedback on their own content.

---

### Risk T-06 — Video Rendering Time
**Severity:** 🟡 MEDIUM
**Description:** FFmpeg rendering of a 2-hour edited video with zoom/speed changes:
- Software encoding (CPU only, H.264): 3–8 hours for a 2-hour source
- Hardware encoding (NVENC/VAAPI): 30–90 minutes

Without GPU hardware encoding, the render phase alone can take longer than the original video on modest hardware.

**Mitigation:** Use hardware encoding if available (VAAPI on Linux for Intel/AMD GPUs). Design render stage to be the last checkpoint so earlier work is never repeated.

---

### Risk T-07 — Video Preview Streaming
**Severity:** 🟡 MEDIUM
**Description:** The review screen requires previewing the edited video before download. Options:
1. **Google Drive embed** — unreliable, cannot be controlled via API, has CORS issues
2. **Local server stream** — requires the local backend to be running and accessible
3. **Download first, then review** — defeats the "review before download" purpose
4. **Frame-sampled preview** — show a montage of sample frames rather than full video

On mobile, streaming a 2–5GB video is impractical regardless of solution.

**Mitigation:** Generate a compressed preview version (720p, high compression) alongside the full output. Stream the preview; offer the full version for download.

---

### Risk T-08 — Zoom Region Identification
**Severity:** 🟡 MEDIUM
**Description:** Identifying "important code" or "important UI" requires understanding screen content. Options:
- **Cursor tracking** — zoom follows cursor position (heuristic, often wrong)
- **Terminal output detection** — zoom when terminal shows output (CV-based)
- **Code diff detection** — zoom when new code appears (frame difference)
- **LLM-based** — send screenshot to a vision LLM (costs money unless using free tier Gemini Flash)

Without vision AI, zoom decisions are heuristic and may be wrong. Explaining zoom decisions accurately (CR-37) is harder without real understanding.

**Mitigation:** Layer: (1) cursor-following as base, (2) activity detection (frame diff), (3) transcript context (if transcript mentions "look at this" → zoom). Expose zoom reason as "followed cursor activity" rather than overclaiming intelligence.

---

### Risk T-09 — Shorts Cropping from Horizontal Content
**Severity:** 🟡 MEDIUM (depends on MI-07 answer)
**Description:** If Shorts must be vertical (9:16), then cropping a 1920×1050 horizontal screen recording requires intelligent selection of which region to focus on (left panel? center? right panel?). This requires understanding screen layout at each moment in the Short.

If Shorts are horizontal (same as source), this risk disappears entirely.

**Mitigation:** Clarify whether Shorts must be vertical. If yes, add an intelligent crop region selector to the Shorts pipeline. If no, simplify the architecture significantly.

---

## Section 7 — Cost Risks

| ID | Risk | Detail |
|----|------|--------|
| CST-01 | Gemini API free tier (60 req/min, 1500 req/day) could be exploited for content understanding without violating the ₹0 rule, but depends on Gemini Flash being free indefinitely. API pricing can change. This is a fragile dependency. | Medium |
| CST-02 | Colab Pro is ₹930/month (~$11). If free Colab proves unworkable, the creator faces a choice: pay, or sacrifice the "leave and come back" workflow. | High |
| CST-03 | Resend/Brevo free tiers are sufficient for single-user email but terms may change. Gmail SMTP is more reliable but requires app password setup and has 500 emails/day limit. | Low |
| CST-04 | YouTube Data API v3 (for uploading directly from the system in the future) has a daily quota. Currently not in scope, but the roadmap mentions "publish" — this would require an OAuth integration with YouTube. | Future |

---

## Section 8 — Scope Risks

| ID | Risk | Detail |
|----|------|--------|
| SCO-01 | **This project is professionally complex.** Broken into components, it includes: an AI video editor, a learning/preference system, a feedback loop engine, a website frontend, a backend API, a checkpoint/recovery system, a metadata generator, a shorts extractor, and an email notifier. Each component alone could be a significant project. The combination, at zero cost, for a solo student developer, is extremely ambitious. | Critical |
| SCO-02 | **The MVP may still be large.** Without aggressive MVP scoping, the creator risks building 20% of a comprehensive system and having nothing usable. The MVP must be defined very narrowly. | High |
| SCO-03 | **"Learning from 100 reference videos" should NOT be in MVP.** This is the most complex, most storage-intensive, most time-consuming feature. It also requires the system to already be working well before the learning data is useful. It should be Phase 3 or later. | High |
| SCO-04 | **The AI judgment capabilities (CR-14: what must never be cut) must be realistic.** Without a capable LLM and significant prompt engineering, the system cannot reliably distinguish "important explanation" from "idle rambling." Rule-based systems will fail on edge cases. This must be communicated to the creator as a limitation of the zero-budget constraint. | High |
| SCO-05 | **Five separate learning systems (CR-24) should not be in MVP.** One combined preference tracker is sufficient initially. Separate systems add architectural complexity without proportional value in early phases. | Medium |

---

## Section 9 — Questions That Must Be Answered

> These are grouped by theme for easy bulk answering. Please answer every question. If unsure, say "unsure" — that is a valid answer that helps the architecture team choose safe defaults.

---

### Group A — Hardware and Compute (CRITICAL — blocks all architecture)

**A1.** What are your local Linux machine's specifications?
- CPU model and core count
- Total RAM (GB)
- Do you have a dedicated GPU? If yes, model and VRAM?
- Available local disk storage (GB free)?

**A2.** When you imagine the system processing a video, where do you expect it to actually run?
- Option 1: My local Linux machine (it stays on while processing)
- Option 2: Google Colab (free tier, I understand the session limits)
- Option 3: A free cloud service I haven't decided yet
- Option 4: I'm not sure, please recommend

**A3.** Are you comfortable with the processing potentially taking 4–12 hours for a 2-hour video if running on CPU only? Or is there a maximum wait time you need the system to respect?

---

### Group B — Storage (CRITICAL — blocks storage architecture)

**B1.** How much free Google Drive storage do you currently have (approximately)?

**B2.** Do you have an external hard drive or significant local disk space (100GB+) available for temporary processing?

**B3.** For the ~100 reference videos: do you have them already downloaded somewhere? Or would they be downloaded from YouTube? Whose videos are they (your own, other creators, specific channels)?

---

### Group C — Reference Learning System (HIGH — blocks learning engine design)

**C1.** When you say "learn from ~100 reference videos," what specifically do you imagine the system learning? Which of these best describes it:
- How often to cut (pace/rhythm)
- When to zoom and on what
- What types of content to keep vs. remove
- All of the above
- Something else

**C2.** Are you aware that a downloaded final YouTube video only shows the edited result, not what was cut? The system cannot know what the reference editor decided to remove. Given this, is the reference learning goal to learn "output style" (how the final video looks and feels) rather than "editorial judgment" (what to cut from raw footage)?

**C3.** Do you have pairs of raw + edited videos for any content? Even 5–10 such pairs would be far more valuable for learning editorial judgment than 100 final-only videos.

---

### Group D — Compute Environment and Backend

**D1.** Is your local machine on and available 24/7 (or at least for the duration of processing), or does it get turned off regularly?

**D2.** Are you comfortable setting up and running a local backend server (FastAPI/Python process) that stays running in the background while you use the website? Or do you need everything to be in the cloud?

**D3.** For email notifications, do you have a Gmail account available? Would you be comfortable setting up a Gmail App Password for SMTP sending?

---

### Group E — Output Specification

**E1.** Should Shorts be vertical (9:16) for YouTube Shorts format, or horizontal (same as source 16:9)?

**E2.** What is the maximum number of Shorts you'd want extracted per video?

**E3.** What is the target duration for each Short? (e.g., 30–60 seconds? 60–90 seconds? Up to 3 minutes?)

**E4.** For output video quality: same resolution as input (1920×1050)? Or do you prefer a standard like 1920×1080? What's your preference on file size vs. quality?

**E5.** When you say "chapters" as metadata output, do you mean:
- Auto-detected topic shift timestamps for YouTube chapter markers
- Manually specified by you during review
- Both

---

### Group F — Processing Preferences

**F1.** What is the minimum silence/inactivity duration that should trigger removal? (e.g., gaps longer than 2 seconds, 3 seconds, 5 seconds?)

**F2.** What speed multiplier should be applied to "speed up" sections (loading, repetitive actions)? (e.g., 2x, 4x, 8x?)

**F3.** When the system is uncertain whether a segment is important or not, should it:
- Default to KEEPING the segment (safer, slightly longer video)
- Default to CUTTING the segment (more aggressive editing)

**F4.** Would you like to see and approve the cut plan BEFORE the system renders the final video? Or do you want fully automatic rendering without a manual review step?

---

### Group G — Scope and Timeline

**G1.** What is your target timeline for having a working MVP?
- 2–4 weeks
- 1–3 months
- 3–6 months
- No strict deadline, build it right

**G2.** What is your programming proficiency?
- Beginner (can run scripts, struggle with architecture)
- Intermediate (comfortable with Python, basic web development)
- Advanced (can architect, build, and deploy full systems)
- Expert (professional-level, multiple languages, systems thinking)

**G3.** Have you tried any existing tools that didn't meet your needs? (e.g., auto-editor, DaVinci Resolve, CapCut, Opus Clip, Descript). What specifically didn't work?

**G4.** Which of these features are truly required for your first usable version, and which can wait?
- Silence/idle removal: Required / Can wait
- Speed-up sections: Required / Can wait
- Zoom on important content: Required / Can wait
- Shorts generation: Required / Can wait
- Metadata (titles, descriptions, tags): Required / Can wait
- Thumbnail prompt: Required / Can wait
- Email notifications: Required / Can wait
- Feedback/learning system: Required / Can wait
- Explainable editing decisions: Required / Can wait
- Reference video learning: Required / Can wait

---

### Group H — Frontend and UX

**H1.** For the website frontend, do you have a preference on technology?
- React / Next.js
- Vue.js
- Plain HTML/CSS/JS
- No preference, choose what's easiest to self-host for free

**H2.** The review screen must show a video preview before download. Since your edited video may be 2–5GB, is it acceptable to show a compressed 720p preview version for review, with the full quality version available for download?

**H3.** Should the website be accessible only from your local network (because the backend is local), or does it need to be accessible from your phone when you're away from home?

---

## Section 10 — Auditor Summary and Recommendation

### Before any document is generated, the following is the auditor team's position:

**This project is architecturally viable but not trivially so.**

The core concept is sound. The zero-budget constraint is achievable for a simplified version. However, the following truths must be acknowledged:

1. **The most important feature (content importance detection) is the hardest to implement at zero cost.** A pragmatic implementation will use a layered approach: heuristics → local LLM → fallback to keeping content. Creator feedback over time will be the primary calibration mechanism.

2. **"Learning from 100 reference videos" should not be in MVP.** It is complex, expensive in storage and compute, and of questionable value compared to learning from the creator's own feedback on their own content.

3. **The compute environment must be decided before any architecture is drawn.** Local machine vs. Colab is not a minor detail — it changes the entire backend design, the job management system, the checkpoint strategy, and the frontend communication model.

4. **Honest scoping is essential.** A fully working version of all 35+ features described is a 6–12 month project for an experienced team. For a solo student developer building in free time, an MVP that handles the core editing pipeline (transcription → importance detection → cut/speed planning → rendering → metadata) is realistically 2–4 months.

5. **The checkpoint system must be designed first** — it is the backbone of the entire processing pipeline and failure recovery system. Everything else builds on top of it.

**Next step: Answer the questions in Section 9. No documents will be generated until answers are received.**

---

*Audit completed. Awaiting creator responses.*

*Auditor Team: Principal Software Architect · Principal PM · Senior AI Systems Engineer · Senior Backend Engineer · Senior DevOps Engineer · Senior QA Lead · Technical Documentation Specialist*
