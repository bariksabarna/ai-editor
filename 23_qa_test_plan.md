# 23 — QA Test Plan

**Document Type:** QA Test Plan
**Version:** 1.0

---

## 1. Test Scope

| In Scope | Out of Scope |
|----------|-------------|
| Pipeline correctness | YouTube upload integration |
| Checkpoint recovery | External API uptime |
| Importance detection accuracy | Colab hardware availability |
| Style profile learning | Gmail deliverability edge cases |
| Frontend functionality | Browser compatibility beyond Chrome/Safari |
| Storage management | Load/performance testing (single user) |

---

## 2. Test Environment

| Component | Test Value |
|-----------|-----------|
| Test video | `test_recording_5min.mp4` (30MB, known content) |
| Whisper model | `tiny` (fast, used for testing only) |
| LLM | Groq free tier (real API calls in integration tests; mocked in unit tests) |
| Firestore | Firebase emulator (local) for unit tests; real project for integration tests |
| Drive | Mock/local filesystem for unit tests; real Drive for integration tests |

---

## 3. Test Cases

### TC-01: Silence Detection Accuracy

| Field | Value |
|-------|-------|
| Test Video | 5-minute recording with 2 minutes of pure silence in the middle |
| Expected | Middle 2 minutes removed or sped up |
| Validation | Edited video duration ≤ 3m 15s |
| Priority | P0 |

### TC-02: Educational Content Preservation

| Field | Value |
|-------|-------|
| Test Video | 10-minute pure explanation (talking head + code explanation, no silence) |
| Expected | < 5% of content removed (only minor pauses/fillers) |
| Validation | Edited duration ≥ 9m 30s |
| Priority | P0 |

### TC-03: Speed-Up on Loading Screen

| Field | Value |
|-------|-------|
| Test Video | Recording with 60-second npm install / compilation |
| Expected | That 60 seconds compressed to 8–15 seconds |
| Validation | Check cut_plan.json for speed_up decision on that timestamp range |
| Priority | P1 |

### TC-04: Zoom Trigger on Phrase

| Field | Value |
|-------|-------|
| Test Video | Recording where speaker says "look at this line of code" |
| Expected | Zoom event created at that timestamp |
| Validation | zoom_plan.json contains entry at correct timestamp |
| Priority | P1 |

### TC-05: Checkpoint Recovery — Mid-Transcription

| Field | Value |
|-------|-------|
| Action | Kill Colab after transcription completes, before importance detection |
| Expected | Resume starts at importance detection; transcript not re-run |
| Validation | Firestore shows `transcription` in checkpoint_stages; timing shows no re-transcription |
| Priority | P0 |

### TC-06: Checkpoint Recovery — Mid-Render

| Field | Value |
|-------|-------|
| Action | Kill Colab after render chunk 3 of 8 saves to Drive |
| Expected | Resume skips chunks 1–3, renders chunks 4–8 only |
| Validation | Render time is proportionally shorter on resume |
| Priority | P0 |

### TC-07: Storage Validation Block

| Field | Value |
|-------|-------|
| Setup | Fill Drive to 14.5 GB with dummy files |
| Action | Attempt to start a new project with a 2GB video |
| Expected | Project rejected with clear storage error; no processing begins |
| Validation | Firestore never shows status=processing; error message shown in UI |
| Priority | P1 |

### TC-08: LLM Fallback Chain

| Field | Value |
|-------|-------|
| Setup | Set invalid Groq API key in config |
| Action | Run importance detection stage |
| Expected | Falls back to Gemini; if Gemini also fails → heuristics mode |
| Validation | Report notes LLM fallback; pipeline completes |
| Priority | P1 |

### TC-09: Feedback → Style Profile Update

| Field | Value |
|-------|-------|
| Action | Submit rating=5, text="too many cuts in explanations" |
| Expected | `min_silence_remove_seconds` increases; profile version increments |
| Validation | Compare style_profile before/after in Firestore |
| Priority | P1 |

### TC-10: Pattern Amplification

| Field | Value |
|-------|-------|
| Action | Submit "too many cuts" in feedback for 5 consecutive projects |
| Expected | Larger adjustment than single feedback; pattern detected |
| Validation | Check adjustment_summary in feedback records for "pattern_significant" |
| Priority | P2 |

### TC-11: Shorts Duration Bounds

| Field | Value |
|-------|-------|
| Expected | All generated Shorts have duration between min and max from style profile |
| Validation | Check all short_0N.mp4 durations against style_profile.shorts settings |
| Priority | P1 |

### TC-12: Email Delivery on Completion

| Field | Value |
|-------|-------|
| Action | Run a full pipeline to completion |
| Expected | Email received within 5 minutes with project name and review link |
| Validation | Manual check of inbox |
| Priority | P1 |

### TC-13: Delete Project — Full Cleanup

| Field | Value |
|-------|-------|
| Action | Click "Delete Project" on completed project |
| Expected | All Drive files deleted; Firestore documents deleted |
| Validation | Drive folder for project_id empty; `projects/{id}` document missing from Firestore |
| Priority | P1 |

### TC-14: Phone UI — Full Review Flow

| Field | Value |
|-------|-------|
| Device | Chrome on Android or Safari on iOS |
| Action | Open review screen; view preview; tap Shorts; read metadata; submit feedback; download ZIP |
| Expected | All interactions work without desktop; no horizontal scroll required |
| Validation | Manual check on physical phone |
| Priority | P1 |

---

## 4. Test Data Required

| File | Description | Size |
|------|-------------|------|
| `test_recording_5min.mp4` | Mixed: explanation + silence + loading screen | ~200MB |
| `test_explanation_only.mp4` | 10 min pure explanation, no silence | ~400MB |
| `test_loading_heavy.mp4` | Many compilation/loading screens | ~100MB |
| `test_phrase_triggers.mp4` | Contains zoom trigger phrases ("look at this") | ~50MB |

---

## 5. Pass/Fail Criteria

A release is considered QA-approved when:
- All P0 test cases pass
- All P1 test cases pass or have documented known exceptions
- No regression in the "never cut important content" invariant
- Phone review flow completes without errors on at least one physical device

