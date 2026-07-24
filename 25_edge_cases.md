# 25 — Edge Cases

**Document Type:** Edge Cases
**Version:** 1.0

---

## 1. Video Input Edge Cases

### EC-V-01: Video with No Speech at All
**Scenario:** Creator records a coding session but never speaks.
**Risk:** Transcription produces empty output; importance detection has no signal.
**Handling:**
- Transcription stage completes normally (empty segments)
- Importance detection falls back 100% to visual activity
- Segments with visual activity → `should_keep`
- Segments with no activity → `can_remove`
- Edit report notes: "No speech detected — editing based on visual activity only"

### EC-V-02: Video with Extremely Long Continuous Silence (> 30 minutes)
**Scenario:** Creator recorded accidentally for 30 minutes with the screen locked.
**Risk:** Large chunk identified as remove — could this be wrong?
**Handling:**
- If silence + no activity for > 5 minutes continuously → flag as "likely unintended idle"
- Remove, but add explicit note in edit report
- Creator review reveals this decision clearly

### EC-V-03: Multiple Videos with Gaps in Between
**Scenario:** Creator uploads 3 recordings that are meant to be sequential but may have content overlap or gaps.
**Risk:** Timestamp discontinuity, duplicate content.
**Handling:**
- Concatenation is timestamp-linear
- Each video processed individually then stitched
- The LLM receives the full combined transcript with video boundary markers
- Duplicate sections (replaying same concept) flagged by LLM as "repetitive" → `can_compress`

### EC-V-04: Video with Corrupted Audio Track
**Scenario:** Recording has video but audio is corrupted, missing, or glitched.
**Risk:** Whisper fails or produces nonsense; importance detection blind.
**Handling:**
- Whisper will produce low-confidence segments or empty output
- Low confidence (<0.5 average) triggers: "Audio quality poor — editing conservatively"
- In low-audio-confidence mode: keep all segments with visual activity, remove only pure idle frames

### EC-V-05: Non-Standard Resolution (Not 1920×1050)
**Scenario:** Creator records at a different resolution than expected.
**Risk:** Zoom coordinates incorrect; Shorts crop region invalid.
**Handling:**
- Validation stage detects resolution
- Zoom and crop formulas are parameterized by actual resolution
- No hardcoded 1920×1050 — config stores detected resolution per project

### EC-V-06: Video Codec Unsupported by FFmpeg
**Scenario:** Unusual screen recording codec.
**Risk:** FFmpeg fails to read the file.
**Handling:**
- Validation stage runs `ffprobe` to detect codec
- If codec unsupported: fail fast with message "Re-encode this video to H.264 MP4 before uploading"
- Do not attempt processing

### EC-V-07: Video File Larger Than Available Colab Disk
**Scenario:** A 15GB video downloaded to Colab which only has 12GB disk.
**Risk:** Download fails mid-way; Colab runs out of local disk.
**Handling:**
- Before download: check Colab disk space with `shutil.disk_usage('/')`
- Process in streaming chunks if file is too large to download fully
- Audio extraction can be done from a streaming read

### EC-V-08: 5-Hour Video (Maximum Expected)
**Scenario:** Creator records an extremely long session.
**Risk:** Processing time may exceed Colab session limit (12h).
**Handling:**
- Checkpoint system handles multi-session processing
- Rendering stage uses chunk-based rendering (15-minute chunks saved to Drive)
- Estimated time shown to creator: "May require 2–3 Colab sessions to complete"
- Documentation recommends splitting recordings over 2 hours into separate projects

### EC-V-09: Video with Two Different Languages
**Scenario:** Creator code-switches between English and another language.
**Risk:** Whisper misidentifies language; importance detection misses non-English explanations.
**Handling:**
- Set Whisper `language=None` (auto-detect per segment)
- Importance detection LLM receives full text — modern LLMs handle multilingual input
- No special action required, but note in documentation

### EC-V-10: Extremely Fast Typing / Scrolling (High Frame Diff Noise)
**Scenario:** Visual activity score is high due to rapid scrolling, not due to important content.
**Risk:** System incorrectly assigns high importance to idle scrolling.
**Handling:**
- Activity detection distinguishes: high-frequency small changes (scrolling) vs. low-frequency large changes (new content)
- Scrolling pattern: consistent frame diff with uniform motion → labeled as `repetitive_action` → `can_compress`
- Coding pattern: irregular frame diff with new content clusters → labeled as `new_content` → higher importance signal

---

## 2. LLM Edge Cases

### EC-L-01: LLM Returns Invalid JSON
**Risk:** Parsing fails; stage errors.
**Handling:**
```python
try:
    result = json.loads(llm_response)
except json.JSONDecodeError:
    # Attempt to extract JSON from text
    match = re.search(r'\[.*\]', llm_response, re.DOTALL)
    if match:
        result = json.loads(match.group())
    else:
        raise LLMParseError("LLM returned unparseable response")
```

### EC-L-02: LLM Returns Scores Outside 0.0–1.0
**Handling:** Clamp all scores: `score = max(0.0, min(1.0, raw_score))`

### EC-L-03: LLM Context Window Exceeded (Very Long Transcript)
**Risk:** A 5-hour video transcript may exceed 100K tokens.
**Handling:**
- Chunk transcript into overlapping windows of 50 segments
- Process each window independently
- Merge: take max score if a segment appears in overlap
- Verify: adjacent segments have coherent scores (no sudden jumps)

### EC-L-04: Groq Rate Limit Hit Mid-Processing
**Handling:**
```python
except RateLimitError:
    wait_seconds = int(response.headers.get('Retry-After', 60))
    time.sleep(wait_seconds)
    # Retry same batch
```

### EC-L-05: Both Groq and Gemini Unavailable Simultaneously
**Handling:** Heuristics-only mode (see `19_failure_handling_strategy.md`). Pipeline completes with reduced intelligence. Flagged prominently in edit report.

---

## 3. Storage Edge Cases

### EC-S-01: Drive Full During Rendering
**Handling:**
- FFmpeg fails with "no space left"
- Stage marked failed; email sent
- Message: "Drive is full. Delete old project files and resume."
- Render chunks already written remain; resume skips them

### EC-S-02: Checkpoint File Deleted From Drive Manually
**Risk:** Creator or another process deleted the checkpoint file.
**Handling:**
- Checkpoint validation fails (file not found)
- Stage re-runs from scratch
- Logged as warning: "Checkpoint for {stage} not found — re-running"

### EC-S-03: Drive API Rate Limit
**Handling:**
- Exponential backoff on all Drive API calls
- Default: retry 5 times with 5/10/20/40/80 second waits
- If persistent: treat as TransientError; retry stage after 5 minutes

### EC-S-04: Output ZIP Exceeds 5GB
**Scenario:** Long video + many Shorts = massive ZIP.
**Handling:**
- If ZIP would exceed 4GB (FAT32 limit): split into `project_part1.zip`, `project_part2.zip`
- Frontend offers both as separate download links
- Alternative: offer individual file downloads instead of ZIP

---

## 4. Feedback Edge Cases

### EC-F-01: Creator Submits Empty Feedback (Rating Only)
**Handling:** Rating-only feedback processed. Text parsing skipped. Magnitude-based adjustment applied based on rating alone.

### EC-F-02: Creator Submits Contradictory Feedback
**Example:** "More cuts AND less cuts" in the same text.
**Handling:**
- LLM extracts both signals
- Contradictory signals cancel each other out (net adjustment = 0 for that parameter)
- Report logged: "Contradictory signals detected — no adjustment made for cuts"

### EC-F-03: Creator Submits Feedback Multiple Times for Same Project
**Handling:** Only the most recent feedback record is used for style profile adjustment. Earlier ones are archived but not re-applied.

### EC-F-04: Feedback Text in a Non-English Language
**Handling:** Modern LLMs (LLaMA 3 70B) handle multilingual input. Signal extraction works in major languages. Minor quality degradation acceptable.

### EC-F-05: Creator Gives Rating 10 for Everything
**Handling:** Positive reinforcement applied. System converges on current parameters. Profile stabilizes. No oscillation.

### EC-F-06: Creator Gives Rating 1 for Everything Without Text
**Handling:**
- Conservative correction: increase keep-bias slightly, reduce cut aggressiveness
- System nudges toward "keep more" as the safest default when creator is consistently unhappy
- Prompt displayed: "Adding specific feedback helps the system improve faster"

---

## 5. Colab/Session Edge Cases

### EC-C-01: Two Colab Sessions Running Simultaneously
**Risk:** Two workers pick up the same job; conflict.
**Handling:**
- On startup, check `job_queue/current.worker_session_id`
- If a different session ID is already active and heartbeat is fresh (< 5 minutes): do not take over
- If heartbeat is stale (> 15 minutes): assume abandoned; take over job

### EC-C-02: Colab Runs Out of RAM During Rendering
**Handling:** FFmpeg is a separate process with its own memory. Colab Python OOM triggers if FFmpeg output is loaded into memory. Fix: FFmpeg writes directly to Drive path — never load video into Python memory.

### EC-C-03: Colab GPU Not Available (Falling Back to CPU)
**Handling:** Fully expected. All stages are designed for CPU fallback. Warning logged. Processing continues normally, just slower.

### EC-C-04: Colab Environment Package Installation Fails
**Handling:**
- Installation cell retries 3 times
- On continued failure: skip optional packages (OpenCV can be skipped; use simpler activity detection)
- Critical packages (whisper, ffmpeg): if these fail, halt with clear install error

---

## 6. Frontend Edge Cases

### EC-FE-01: Creator Opens Two Browser Tabs Simultaneously
**Handling:** Both tabs read the same Firestore data via onSnapshot. State is consistent. No conflict — read-only operations from frontend.

### EC-FE-02: Preview Video Fails to Load on Mobile
**Handling:** Show "Preview unavailable" message + direct Drive link + "Download and preview locally" option.

### EC-FE-03: Creator Loses Internet Mid-Feedback Submission
**Handling:** Firebase SDK queues the write offline and syncs when connection restores. Feedback submitted successfully on reconnect.

### EC-FE-04: Creator Tries to Start New Project While One Is Active
**Handling:** "New Project" button is disabled (grayed out) whenever `job_queue/current.status != 'idle'`. Clear message: "Complete or delete the active project first."

---

*Edge case analysis complete. 36 specific edge cases identified and handled.*
