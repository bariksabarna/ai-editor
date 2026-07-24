# 22 — Testing Strategy

**Document Type:** Testing Strategy
**Version:** 1.0

---

## 1. Testing Philosophy

This is a single-developer personal project. A full enterprise QA process is not realistic. The strategy focuses on:

1. **Unit testing** of critical computation functions (importance scoring, cut plan logic)
2. **Integration testing** of the end-to-end pipeline on a short test video
3. **Manual acceptance testing** before each new feature ships
4. **Regression testing** triggered whenever style profile logic changes

No CI/CD pipeline is required, but tests should be runnable from the Colab notebook or locally.

---

## 2. Test Pyramid

```
         ┌─────────────┐
         │   Manual    │  <- 5–10 tests per release
         │  Acceptance │
         ├─────────────┤
         │ Integration │  <- 3–5 end-to-end pipeline tests
         │   Tests     │
         ├─────────────┤
         │    Unit     │  <- ~50 unit tests for core functions
         │    Tests    │
         └─────────────┘
```

---

## 3. Unit Tests

### 3.1 Importance Scoring

```python
def test_silence_only_segment_scored_low():
    seg = Segment(start=0, end=5, text='', confidence=0)
    activity = [ActivityWindow(0, 5, audio_active=False, visual_score=0.01)]
    score = compute_heuristic_score(seg, activity)
    assert score < 0.2

def test_educational_phrase_scores_high():
    seg = Segment(start=0, end=10, text='The key thing to understand here is...', confidence=0.95)
    activity = [ActivityWindow(0, 10, audio_active=True, visual_score=0.3)]
    score = compute_heuristic_score(seg, activity)
    assert score > 0.6

def test_uncertain_segment_always_kept():
    seg = Segment(start=0, end=5, text='Hmm let me think', confidence=0.7)
    action = classify_action(score=0.45, activity=mock_activity(), profile=default_profile())
    assert action == 'should_keep'  # CRITICAL: 0.3-0.7 always kept

def test_uncertain_segment_at_boundary_kept():
    # Boundary case: exactly 0.3
    action = classify_action(score=0.3, activity=mock_activity(), profile=default_profile())
    assert action == 'should_keep'

def test_uncertain_segment_at_upper_boundary_kept():
    # Boundary case: exactly 0.7
    action = classify_action(score=0.7, activity=mock_activity(), profile=default_profile())
    assert action in ('should_keep', 'must_keep')
```

### 3.2 Cut Plan Logic

```python
def test_no_educational_content_removed():
    """Critical test: must_keep segments must never become 'remove' operations."""
    segments = [
        Segment(start=0, end=30, text='Let me explain how...', action='must_keep'),
    ]
    plan = build_cut_plan(segments, mock_activity(), default_profile())
    for decision in plan:
        if decision.start >= 0 and decision.end <= 30:
            assert decision.operation == 'keep'

def test_pure_silence_removed():
    segments = [
        Segment(start=10, end=20, text='', action='can_remove'),
    ]
    plan = build_cut_plan(segments, mock_idle_activity(), default_profile())
    assert any(d.operation == 'remove' for d in plan if d.start >= 10)

def test_speed_multiplier_within_bounds():
    plan = build_cut_plan(loading_segments(), mock_activity(), default_profile())
    for decision in plan:
        if decision.operation == 'speed_up':
            assert 1.5 <= decision.params['multiplier'] <= 16.0
```

### 3.3 Checkpoint System

```python
def test_checkpoint_write_before_firestore_update():
    """Drive write must happen before Firestore update."""
    writes = []
    mock_drive.write = lambda *a: writes.append(('drive', time.time()))
    mock_db.update = lambda *a: writes.append(('firestore', time.time()))
    
    save_checkpoint(mock_db, mock_drive, 'proj_001', 'transcription', {})
    
    assert writes[0][0] == 'drive'
    assert writes[1][0] == 'firestore'

def test_corrupt_checkpoint_triggers_stage_rerun():
    corrupt_data = {'segments': None}  # missing required fields
    assert validate_checkpoint(corrupt_data, 'transcription') == False
```

### 3.4 Style Profile

```python
def test_feedback_weight_grows():
    profile = default_profile()
    assert profile.feedback_weight == 0.0
    updated = process_feedback(rating=7, text='', project=mock_project(), profile=profile)
    assert updated.feedback_weight == 0.05

def test_feedback_weight_never_exceeds_cap():
    profile = default_profile()
    profile.feedback_weight = 0.93
    updated = process_feedback(rating=8, text='', project=mock_project(), profile=profile)
    assert updated.feedback_weight <= 0.95

def test_parameter_bounds_enforced():
    profile = default_profile()
    # Try to push silence threshold beyond max
    profile.long_form.min_silence_remove_seconds = 9.5
    updated = apply_adjustment(profile, 'long_form.min_silence_remove_seconds', +2.0)
    assert updated.long_form.min_silence_remove_seconds <= 10.0

def test_keep_threshold_cannot_exceed_05():
    profile = default_profile()
    profile.long_form.importance_keep_threshold = 0.48
    updated = apply_adjustment(profile, 'long_form.importance_keep_threshold', +0.1)
    assert updated.long_form.importance_keep_threshold <= 0.5
```

---

## 4. Integration Tests

Run on a short (5-minute) test video with known content.

```python
# test_pipeline_integration.py

def test_full_pipeline_5min_video():
    """
    End-to-end pipeline test on a 5-minute test recording.
    Known content: 3 minutes of explanation, 1 minute of silence, 1 minute of loading.
    """
    project = create_test_project('test_recording_5min.mp4')
    result = run_full_pipeline(project, test_config())
    
    # Validate outputs exist
    assert os.path.exists(result.edited_video_path)
    assert os.path.exists(result.preview_path)
    assert len(result.metadata.titles) == 3
    assert len(result.metadata.chapters) >= 1
    
    # Validate editing behavior
    edited_duration = get_video_duration(result.edited_video_path)
    original_duration = 300  # 5 minutes
    
    # Expect: ~30–40% removed (silence + loading)
    assert edited_duration < original_duration * 0.85
    assert edited_duration > original_duration * 0.40  # Didn't remove too much

def test_checkpoint_resume():
    """Pipeline interrupted after transcription; should resume correctly."""
    project = create_test_project('test_recording_5min.mp4')
    
    # Run only first stage
    run_stage(project, 'transcription')
    
    # Simulate session restart — new project object loaded from Firestore
    resumed_project = load_project_from_firestore(project.id)
    
    assert 'transcription' in resumed_project.checkpoint_stages
    resume_stage = determine_resume_stage(db, project.id)
    assert resume_stage == 'activity_detection'

def test_no_educational_content_lost():
    """Use a video with clearly educational content; verify none is cut."""
    project = create_test_project('test_explanation_only.mp4')  # 10min pure explanation
    result = run_full_pipeline(project, test_config())
    
    edited_duration = get_video_duration(result.edited_video_path)
    original_duration = 600
    
    # Pure explanation: only silence removal expected
    # Should lose less than 20%
    assert edited_duration > original_duration * 0.80
```

---

## 5. Manual Acceptance Tests

Run manually before any major release or after significant changes.

| ID | Test | Expected Result | Pass/Fail |
|----|------|----------------|-----------|
| MAT-01 | Upload a 30-min recording, process, review on phone | ZIP ready, preview works on mobile, metadata reasonable | |
| MAT-02 | Disconnect Colab mid-render, reopen, resume | Continues from rendering stage without re-doing earlier stages | |
| MAT-03 | Submit rating of 4 with "too many cuts" feedback | Silence threshold increases in style profile | |
| MAT-04 | Submit same complaint 5 times across projects | Major parameter adjustment triggered | |
| MAT-05 | Drive nearly full (< 2GB free) — start project | System rejects with clear error message | |
| MAT-06 | Groq API key invalid — run importance detection | Gracefully falls back to Gemini, flags in report | |
| MAT-07 | Both LLMs unavailable | Uses heuristics-only mode, flags in report, completes pipeline | |
| MAT-08 | Delete project — verify all Drive files removed | All input, checkpoint, output files gone | |

---

## 6. Regression Test Suite

Run after any change to:
- Importance detection logic
- Cut plan generation
- Style profile adjustment logic
- Checkpoint save/load

The regression suite focuses on the "never cut important content" invariant:

```python
REGRESSION_INVARIANTS = [
    "uncertain_always_kept",          # 0.3-0.7 → should_keep
    "must_keep_never_removed",        # must_keep → operation=keep
    "threshold_never_exceeds_05",     # importance_keep_threshold <= 0.5
    "feedback_weight_capped_at_095",  # feedback_weight <= 0.95
    "checkpoint_drive_before_firestore",  # write order
]
```

