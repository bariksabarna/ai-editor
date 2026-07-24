# 18 — Storage Strategy

**Document Type:** Storage Strategy
**Version:** 1.0

---

## 1. The Hard Constraint

15GB of free Google Drive storage must support:
- Input video files during processing (temporary)
- Checkpoint data during processing (temporary)
- Output ZIP and preview files (until creator deletes)
- Style profile (permanent, tiny)
- Reference videos during learning (temporary, batched)

This is a tight budget. Storage management is a first-class engineering concern.

---

## 2. Storage Budget Per Project

| Phase | Files Present | Peak Usage |
|-------|--------------|------------|
| During processing | Input videos + checkpoints | 4–12 GB |
| After processing | Output ZIP + preview + checkpoints | 2–7 GB |
| After packaging | Output ZIP + preview (inputs + checkpoints deleted) | 1.5–6 GB |
| After creator downloads + deletes | Nothing | 0 GB |

**Critical rule:** Input videos are deleted immediately after the packaging stage succeeds. They are not retained.

---

## 3. Drive Folder Structure

```
MyDrive/ai_editor/
├── config.json                    -- permanent, ~5KB
├── style_profile.json             -- permanent, ~50KB
│
├── input/
│   └── project_{id}/              -- TEMPORARY (deleted after packaging)
│       ├── recording_01.mp4
│       └── recording_02.mp4
│
├── checkpoints/
│   └── project_{id}/              -- TEMPORARY (deleted after project delete)
│       ├── transcript.json
│       ├── activity_windows.json
│       ├── importance_scores.json
│       ├── cut_plan.json
│       ├── zoom_plan.json
│       ├── shorts_plan.json
│       ├── metadata.json
│       └── render_chunk_*.mp4     -- TEMPORARY (deleted after render completes)
│
├── output/
│   └── project_{id}/              -- RETAINED until creator deletes project
│       ├── project_{id}.zip
│       └── preview_720p.mp4
│
└── reference/                     -- TEMPORARY during reference learning
    └── ref_{title}.mp4            -- deleted after learning completes
```

---

## 4. Deletion Schedule

| Event | What Gets Deleted |
|-------|------------------|
| Packaging stage starts | Nothing yet |
| Packaging stage completes successfully | `/input/project_{id}/` |
| Rendering stage completes | `/checkpoints/project_{id}/render_chunk_*.mp4` |
| Project marked complete | `/checkpoints/project_{id}/` (stage JSON files) |
| Creator clicks "Delete Project" | `/output/project_{id}/` + all remaining files |
| Reference learning completes | All files in `/reference/` |

---

## 5. Pre-Processing Storage Check

Before starting any project, the system validates available storage:

```python
def validate_storage(project_video_paths, drive_service):
    available_gb = get_drive_free_space(drive_service)
    total_input_gb = sum(get_file_size(p, drive_service) for p in project_video_paths) / 1e9
    
    # Need: input + checkpoint (~10% of input) + output (~50% of input) + 2GB safety margin
    estimated_need = total_input_gb * 1.6 + 2.0
    
    if available_gb < estimated_need:
        raise StorageError(
            f"Insufficient Drive storage.\n"
            f"Your videos: {total_input_gb:.1f} GB\n"
            f"Estimated total needed: {estimated_need:.1f} GB\n"
            f"Available: {available_gb:.1f} GB\n"
            f"Please delete old projects or clear Drive space before proceeding."
        )
```

---

## 6. Reference Learning Storage Management

100 reference videos CANNOT be stored simultaneously in 15GB. Strategy:

**Batch processing:**
1. Creator uploads 10 reference videos to `/reference/`
2. System processes all 10, extracts style metrics, deletes them
3. Creator uploads next 10
4. Repeat until all reference videos processed
5. Metrics aggregated at the end

```python
def run_reference_batch_learning(batch_size=10):
    all_metrics = []
    reference_files = list_drive_folder('/reference/')
    
    for batch in chunks(reference_files, batch_size):
        batch_metrics = []
        for ref_file in batch:
            local = download_from_drive(ref_file)
            metrics = analyze_reference_video(local)
            batch_metrics.append(metrics)
            delete_from_drive(ref_file)  # Delete immediately after analysis
            os.remove(local)
        
        all_metrics.extend(batch_metrics)
    
    return aggregate_metrics(all_metrics)
```

---

## 7. Storage Monitoring

The frontend displays Drive storage usage at all times:

```
Storage: ████████░░░░░░░░  8.2 GB / 15 GB  (55%)
Active project: 6.1 GB
Style profile: 0.05 MB
```

Warning thresholds:
- 70% full → yellow warning in UI
- 85% full → orange warning + recommend deleting old projects
- 92% full → red alert + block new project starts

---

## 8. Emergency Storage Recovery

If storage fills unexpectedly during processing:

1. Processing halts with `StorageError`
2. Email sent to creator
3. Frontend shows which files are taking space
4. Creator deletes old project ZIPs or other Drive files
5. Creator clicks "Resume from Checkpoint"

