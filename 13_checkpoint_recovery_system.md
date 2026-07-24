# 13 — Checkpoint Recovery System

**Document Type:** Checkpoint Recovery System
**Version:** 1.0

---

## 1. Why This Exists

Google Colab free tier is not a reliable compute environment. Sessions disconnect. Quotas exhaust. Networks drop. A 2-hour video may require 6–10 hours of processing. Without checkpoints, every disconnection means starting over. That is unacceptable.

The checkpoint system guarantees that no completed work is ever repeated. The system resumes exactly where it stopped.

---

## 2. Checkpoint Architecture

Two types of checkpoints work in tandem:

**Firestore Checkpoint (fast, lightweight)**
- Records which stages are complete
- Updated at every stage boundary
- Used to determine resume point on startup
- Contains only stage names (strings), not data

**Drive Checkpoint (large, data-rich)**
- Contains the actual output data of each stage
- Stored as JSON or pickle files in `/checkpoints/project_{id}/`
- Read on resume to restore stage outputs without re-running
- Deleted after project completion to free storage

---

## 3. Stage-to-Checkpoint Mapping

| Stage | Firestore Flag | Drive File | Size Estimate |
|-------|---------------|------------|---------------|
| validation | `validation` | none | — |
| transcription | `transcription` | `transcript.json` | 1–10 MB |
| activity_detection | `activity_detection` | `activity_windows.json` | 2–20 MB |
| importance_detection | `importance_detection` | `importance_scores.json` | 2–15 MB |
| cut_planning | `cut_planning` | `cut_plan.json` | 1–5 MB |
| zoom_planning | `zoom_planning` | `zoom_plan.json` | 0.5–2 MB |
| shorts_detection | `shorts_detection` | `shorts_plan.json` | 0.5–2 MB |
| metadata_generation | `metadata_generation` | `metadata.json` | 50–200 KB |
| rendering | `rendering` | (video files — partial not saved) | N/A |
| packaging | `packaging` | none | — |

**Total checkpoint data:** ~10–60 MB per project — well within Drive limits.

---

## 4. Resume Logic (Colab Worker Startup)

```python
def determine_resume_stage(db, project_id: str) -> str:
    """Returns the name of the NEXT stage to run."""
    
    doc = db.collection('projects').document(project_id).get()
    completed = set(doc.get('checkpoint_stages') or [])
    
    ALL_STAGES = [
        'validation',
        'transcription',
        'activity_detection',
        'importance_detection',
        'cut_planning',
        'zoom_planning',
        'shorts_detection',
        'metadata_generation',
        'rendering',
        'packaging'
    ]
    
    for stage in ALL_STAGES:
        if stage not in completed:
            return stage
    
    return 'complete'  # All done

def load_checkpoint_data(project_id: str, stage: str, drive_service) -> dict:
    """Load stage output data from Drive checkpoint file."""
    checkpoint_file = f"checkpoints/project_{project_id}/{stage}.json"
    
    try:
        data = download_json_from_drive(drive_service, checkpoint_file)
        logger.info(f"Loaded checkpoint for stage: {stage}")
        return data
    except FileNotFoundError:
        logger.warning(f"Checkpoint file missing for {stage} — will re-run stage")
        return None
```

---

## 5. Checkpoint Write Protocol

```python
def save_checkpoint(
    db, drive_service,
    project_id: str,
    stage: str,
    stage_output: dict
) -> None:
    """
    Always saves Drive file BEFORE updating Firestore.
    If Drive write fails, Firestore is not updated.
    This ensures the checkpoint is always consistent.
    """
    
    # Step 1: Write data to Drive
    checkpoint_path = f"checkpoints/project_{project_id}/{stage}.json"
    upload_json_to_drive(drive_service, stage_output, checkpoint_path)
    
    # Step 2: Update Firestore (only after Drive write succeeds)
    db.collection('projects').document(project_id).update({
        'checkpoint_stages': firestore.ArrayUnion([stage]),
        'progress': STAGE_PROGRESS_MAP[stage],
        'last_heartbeat': firestore.SERVER_TIMESTAMP
    })
    
    logger.info(f"Checkpoint saved: {stage}")
```

---

## 6. Checkpoint Validation

Before using a checkpoint file, validate it:

```python
def validate_checkpoint(data: dict, stage: str) -> bool:
    REQUIRED_KEYS = {
        'transcription': ['segments', 'total_duration'],
        'activity_detection': ['windows'],
        'importance_detection': ['segments'],
        'cut_planning': ['decisions'],
        'zoom_planning': ['zoom_events'],
        'shorts_detection': ['shorts'],
        'metadata_generation': ['titles', 'description', 'hashtags', 'chapters']
    }
    
    required = REQUIRED_KEYS.get(stage, [])
    for key in required:
        if key not in data:
            logger.error(f"Checkpoint {stage} missing key: {key}")
            return False
    return True
```

If validation fails, the stage is re-run from scratch (not the entire pipeline).

---

## 7. Mid-Stage Resume (Rendering)

Rendering is the longest stage and cannot produce a partial checkpoint (a partial MP4 is not useful). Strategy:

1. The render stage processes segments sequentially into temp files
2. If interrupted: temp files are left in `/tmp/` on Colab (lost on disconnect)
3. On resume: the rendering stage re-runs from the beginning
4. **Mitigation:** Render in smaller batches (e.g., 15-minute chunks), each saving a partial output to Drive

```python
def render_in_chunks(cut_plan, input_video, config):
    CHUNK_MINUTES = 15
    chunk_plans = split_cut_plan_into_chunks(cut_plan, CHUNK_MINUTES * 60)
    chunk_outputs = []
    
    for i, chunk in enumerate(chunk_plans):
        chunk_path = f"/content/drive/MyDrive/ai_editor/checkpoints/{project_id}/render_chunk_{i:03d}.mp4"
        
        if drive_file_exists(chunk_path):
            logger.info(f"Render chunk {i} already exists — skipping")
        else:
            render_chunk(chunk, input_video, chunk_path)
        
        chunk_outputs.append(chunk_path)
    
    # Concatenate all chunks
    final_output = f"/content/drive/MyDrive/ai_editor/output/{project_id}/edited_video.mp4"
    concat_videos(chunk_outputs, final_output)
```

---

## 8. Cleanup After Completion

```python
def cleanup_checkpoints(project_id: str, drive_service) -> None:
    """Delete checkpoint folder from Drive after successful packaging."""
    checkpoint_folder = f"checkpoints/project_{project_id}/"
    delete_drive_folder(drive_service, checkpoint_folder)
    logger.info(f"Checkpoints cleaned up for project: {project_id}")
```

Render chunk files are also deleted after the final video is assembled.

---

## 9. Recovery Decision Tree

```
Colab Worker Starts
        │
        ▼
    Active project in Firestore?
        │
    YES ─────────────► Load last completed stage from Firestore
        │                           │
        NO                          ▼
        │               Load Drive checkpoint file for that stage
        │                           │
        ▼               Validate checkpoint data
    Idle — poll                     │
    every 30s           VALID ─────► Run NEXT stage
                                    │
                        INVALID ───► Re-run SAME stage from scratch
                                    (3 retry limit still applies)
```

