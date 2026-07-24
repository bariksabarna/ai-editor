# 19 — Failure Handling Strategy

**Document Type:** Failure Handling Strategy
**Version:** 1.0

---

## 1. Failure Categories

| Category | Examples | Recovery Strategy |
|----------|---------|-------------------|
| Transient | Network timeout, Groq API rate limit, temp file missing | Auto-retry (up to 3x) |
| Resource | Drive storage full, Colab RAM OOM, disk space on Colab | Email alert, manual fix, then resume |
| Session | Colab disconnect, session timeout | Checkpoint resume on next session |
| Data | Corrupt checkpoint file, invalid video format | Re-run stage from scratch |
| Fatal | Permanent API key revocation, critical bug | Email alert, manual intervention required |

---

## 2. Retry Logic

```python
def run_stage_with_retry(stage_fn, project, db, config, max_retries=3):
    stage_name = stage_fn.__name__
    
    for attempt in range(1, max_retries + 1):
        try:
            # Update retry count in Firestore for frontend display
            update_retry_count(db, project.id, stage_name, attempt)
            
            result = stage_fn(project, config)
            
            # Reset retry count on success
            reset_retry_count(db, project.id, stage_name)
            return result
        
        except TransientError as e:
            wait = 30 * attempt  # 30s, 60s, 90s
            logger.warning(f"{stage_name} attempt {attempt} failed (transient): {e}. Retrying in {wait}s")
            time.sleep(wait)
        
        except ResourceError as e:
            # No point retrying immediately — resource issue needs human fix
            logger.error(f"{stage_name} resource error: {e}")
            handle_terminal_failure(db, project, stage_name, str(e), config)
            raise
        
        except Exception as e:
            if attempt < max_retries:
                logger.warning(f"{stage_name} attempt {attempt} failed: {e}")
                time.sleep(30 * attempt)
            else:
                handle_terminal_failure(db, project, stage_name, str(e), config)
                raise StageFailed(f"{stage_name} failed after {max_retries} attempts: {e}")

def handle_terminal_failure(db, project, stage, error_msg, config):
    # Update Firestore
    db.collection('projects').document(project.id).update({
        'status': 'failed',
        'error_message': error_msg,
        'error_stage': stage,
    })
    # Send email
    send_failure_email(project, stage, error_msg, config)
```

---

## 3. Stage-Specific Failure Handling

| Stage | Likely Failures | Specific Handling |
|-------|----------------|------------------|
| Validation | Invalid format, storage full | Fail fast, clear error message to creator |
| Transcription | OOM on large file, Whisper crash | Retry with smaller model; split audio into chunks |
| Activity Detection | OOM on long video | Process in 10-minute windows |
| Importance Detection | Groq rate limit | Wait 60s, retry; fallback to Gemini Flash |
| LLM calls (any) | Both Groq and Gemini unavailable | Use heuristics-only mode; flag in report |
| Rendering | FFmpeg crash, disk full | Clean temp files; resume from last render chunk |
| Packaging | ZIP creation fails, Drive upload fails | Retry upload; offer individual file downloads |
| Email | SMTP auth failure | Log, retry once; pipeline still marks complete |

---

## 4. Graceful LLM Degradation

If both Groq and Gemini are unavailable:

```python
def importance_detection_with_fallback(segments, activity, profile):
    try:
        return run_llm_importance(segments, activity, profile)
    except LLMUnavailable:
        logger.warning("LLM unavailable — falling back to heuristics-only importance detection")
        return run_heuristic_importance(segments, activity, profile)

def run_heuristic_importance(segments, activity, profile):
    """
    Heuristics-only importance detection. Less accurate but always works.
    Default: KEEP everything with any speech activity.
    Remove only: total silence + total inactivity.
    """
    for seg in segments:
        has_speech = len(seg['text'].strip()) > 0
        is_active = get_activity_at(activity, seg['start'], seg['end']) > 0.05
        
        if has_speech or is_active:
            seg['importance_score'] = 0.6  # keep
            seg['action'] = 'should_keep'
            seg['reason'] = 'Heuristic: speech or visual activity detected (LLM unavailable)'
        else:
            seg['importance_score'] = 0.1
            seg['action'] = 'can_remove'
            seg['reason'] = 'Heuristic: no speech, no activity'
    
    return segments
```

In heuristics-only mode, the edit report notes that LLM-based importance detection was unavailable and results may be less refined.

---

## 5. Colab-Specific Failure Patterns

### Pattern: Session Idle Timeout (most common)
- **Cause:** Colab disconnects the browser after 90 minutes of tab inactivity
- **Detection:** Heartbeat in Firestore stops updating
- **Recovery:** Creator opens notebook, runs all cells — auto-resumes from checkpoint
- **Frontend behavior:** After 15 minutes without a heartbeat, shows "Processing paused — open Colab to resume"

### Pattern: Daily GPU Quota Exhaustion
- **Cause:** Colab free tier has daily GPU limits (~2–4h GPU/day)
- **Detection:** Colab shows "GPU quota exceeded" error
- **Recovery:** Wait until next day (quota resets daily), or continue on CPU
- **Design:** All stages are designed to run on CPU (slower but functional)

### Pattern: Colab RAM OOM (Out of Memory)
- **Cause:** Loading a very large Whisper model or processing long video in memory
- **Recovery:** Clear GPU memory, reload smaller model, retry
```python
except torch.cuda.OutOfMemoryError:
    torch.cuda.empty_cache()
    gc.collect()
    # Retry with smaller model
    model = whisper.load_model('small')
    return retry_transcription(model, audio_path)
```

---

## 6. Failure Email Format

Subject: `⚠️ Processing paused — {project_name}`

```
Your AI editor hit an issue that needs your attention.

Project: {project_name}
Stage: {stage}
Error: {error_message}

Last successful checkpoint: {last_checkpoint}
(You won't lose this work when you resume)

What to do:
{recovery_instructions}

Resume at: {frontend_url}/project/{project_id}
```

---

## 7. Creator-Initiated Recovery Actions

Available in the frontend after a failure:

| Action | When to Use |
|--------|-------------|
| Resume from Checkpoint | Fixed the issue, want to continue |
| Retry Stage | Believe it was a transient error |
| Delete Project | Want to start fresh |
| View Error Details | Need more info to diagnose |

