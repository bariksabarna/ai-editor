# 24 — Acceptance Criteria

**Document Type:** Acceptance Criteria
**Version:** 1.0

---

## 1. MVP Acceptance Criteria

The system is accepted as MVP-complete when ALL of the following pass.

---

### AC-01: Core Pipeline Runs End-to-End

**Given:** A raw 1-hour screen recording uploaded to Drive
**When:** Creator clicks "Start Processing" and opens Colab
**Then:**
- [ ] Pipeline completes all 10 stages without manual intervention
- [ ] Edited video is present in output ZIP
- [ ] Edit report is present in output ZIP
- [ ] Metadata files (titles, description, hashtags, chapters) are present
- [ ] At least 1 Short is generated (if content supports it)
- [ ] Creator receives success email within 5 minutes of completion

---

### AC-02: Educational Content Is Preserved

**Given:** A recording containing a 5-minute continuous explanation (no silence)
**When:** Pipeline processes the recording
**Then:**
- [ ] That 5-minute segment is present in the edited video
- [ ] The segment appears in the edit report as `should_keep` or `must_keep`
- [ ] The segment was not sped up or partially removed

---

### AC-03: Silence Is Removed

**Given:** A recording with a 3-minute idle section (no speech, no typing)
**When:** Pipeline processes the recording
**Then:**
- [ ] That 3-minute section is either removed or compressed in the edited video
- [ ] The edit report explains the decision
- [ ] The edited video is at least 2 minutes shorter than the source

---

### AC-04: Uncertain Content Is Always Kept

**Given:** Any segment with an importance score between 0.30 and 0.70
**When:** Cut plan is generated
**Then:**
- [ ] The segment's operation is `keep` (never `remove`)
- [ ] The report explains the uncertainty and the keep decision
- [ ] This behavior holds regardless of style profile settings

---

### AC-05: Checkpoint Recovery Works

**Given:** A project actively processing
**When:** The Colab session is manually terminated after the transcription stage
**Then:**
- [ ] Restarting Colab and running all cells resumes from the activity detection stage
- [ ] Transcription is NOT re-run
- [ ] Final output is identical to if the pipeline ran without interruption

---

### AC-06: Failure Handling Works

**Given:** A stage consistently fails 3 times (simulated by invalid config)
**When:** 3rd retry fails
**Then:**
- [ ] Project status in Firestore is set to `failed`
- [ ] Failure email is sent with stage name and error description
- [ ] Creator can resume from last checkpoint after fixing the issue

---

### AC-07: Storage Validation Blocks Oversized Projects

**Given:** Google Drive has < 2 GB free
**When:** Creator attempts to start a new project
**Then:**
- [ ] Pipeline does not start
- [ ] Frontend shows clear error: insufficient storage
- [ ] Drive is not modified (no partial uploads)

---

### AC-08: Output ZIP Is Correctly Structured

**Given:** A completed project
**When:** Creator downloads ZIP
**Then:**
- [ ] `edited_video.mp4` is present and playable
- [ ] `preview_720p.mp4` is present and smaller than the full video
- [ ] `metadata/titles.txt` contains exactly 3 title options
- [ ] `metadata/description.txt` is between 150–400 words
- [ ] `metadata/hashtags.txt` contains 15–25 hashtags
- [ ] `metadata/chapters.txt` uses `HH:MM:SS Title` format
- [ ] `reports/edit_decisions.md` contains a decision entry for every segment
- [ ] `feedback/feedback_form.json` is present

---

### AC-09: Phone Review Works

**Given:** A completed project
**When:** Creator opens the review screen on a mobile phone browser
**Then:**
- [ ] Preview video streams and is playable on mobile
- [ ] All Shorts are viewable
- [ ] Metadata is readable without horizontal scrolling
- [ ] Feedback can be submitted (rating + text) from mobile
- [ ] ZIP download link works on mobile

---

### AC-10: Feedback Updates Style Profile

**Given:** Creator submits feedback rating=5, text="too many cuts"
**When:** Feedback is submitted
**Then:**
- [ ] `style_profile_history` contains a new entry
- [ ] `min_silence_remove_seconds` is increased in the current profile
- [ ] `feedback_weight` increases by 0.05 (or configured increment)
- [ ] `profile.version` increments

---

### AC-11: Project Deletion Is Complete

**Given:** A completed project with output files in Drive
**When:** Creator clicks "Delete Project"
**Then:**
- [ ] All input, checkpoint, and output files are removed from Drive
- [ ] `projects/{id}` document is deleted from Firestore
- [ ] `feedback/{id}` document is deleted from Firestore
- [ ] Drive folder for project is empty
- [ ] Frontend returns to "No active project" state

---

### AC-12: Cost Remains ₹0

**Given:** The system is running and processing videos
**When:** All billing dashboards are checked (Google Cloud, Groq, Vercel, etc.)
**Then:**
- [ ] Google Cloud billing: ₹0 (Firebase Spark plan, Drive free tier)
- [ ] Groq: ₹0 (free tier API usage within limits)
- [ ] Vercel: ₹0 (free tier)
- [ ] Any other service: ₹0

---

## 2. Definition of Done (Per Feature)

A feature is "done" when:
- Unit tests pass for all new logic
- Integration test passes (or manual equivalents)
- Relevant acceptance criterion passes
- Edit report correctly explains new behavior
- Documentation updated if behavior changes

