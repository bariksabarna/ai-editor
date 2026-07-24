# 09 — Database Schema

**Document Type:** Database Schema
**Version:** 1.0
**Database:** Firebase Firestore (NoSQL document store)

---

## 1. Firestore Collections

### Collection: `projects`

Document ID: auto-generated or `{YYYY-MM-DD}_{slug}`

```
projects/{projectId}
├── id: string                      -- matches document ID
├── name: string                    -- creator-provided name
├── status: string                  -- pending | processing | paused | completed | failed
├── stage: string                   -- current active stage name
├── progress: number                -- 0.0 to 100.0
├── created_at: timestamp
├── started_at: timestamp | null
├── completed_at: timestamp | null
├── video_drive_paths: string[]     -- Drive file IDs for input videos
├── output_drive_path: string | null-- Drive file ID of output ZIP
├── preview_drive_path: string | null
├── checkpoint_stages: string[]     -- list of completed stage names
├── retry_counts: map               -- {stage_name: retry_count}
├── error_message: string | null
├── error_stage: string | null
├── total_duration_seconds: number | null   -- source video total duration
├── edited_duration_seconds: number | null  -- output video duration
├── shorts_count: number | null
├── processing_host: string | null  -- "colab" or "local"
└── last_heartbeat: timestamp       -- updated every 10min by Colab worker
```

---

### Collection: `feedback`

Document ID: same as projectId

```
feedback/{projectId}
├── project_id: string
├── rating: number                  -- 1 to 10
├── text: string                    -- free-text feedback
├── submitted_at: timestamp
├── parsed_keywords: string[]       -- extracted by learning engine
├── adjustments_applied: boolean    -- has style profile been updated?
└── adjustments_summary: string     -- human-readable description of changes
```

---

### Collection: `style_profile`

Single document: `style_profile/current`

```
style_profile/current
├── version: number                 -- increments on each update
├── last_updated: timestamp
├── feedback_weight: number         -- 0.0-1.0, grows with each project
├── reference_weight: number        -- 1.0 - feedback_weight
├── projects_processed: number

├── long_form: map
│   ├── min_silence_remove_seconds: number   -- default 2.0
│   ├── min_idle_remove_seconds: number      -- default 3.0
│   ├── importance_keep_threshold: number    -- default 0.3
│   ├── preferred_avg_segment_duration_s: number
│   ├── zoom_frequency_target: string        -- low | medium | high
│   ├── preserve_mistakes: boolean           -- default true
│   ├── preserve_pauses_during_explanation: boolean
│   └── speed_multipliers: map
│       ├── loading: number                  -- default 6.0
│       ├── repetitive: number               -- default 3.0
│       └── idle: number                     -- default 4.0

├── shorts: map
│   ├── min_duration_seconds: number         -- default 30
│   ├── max_duration_seconds: number         -- default 90
│   ├── prefer_content_types: string[]       -- [explanation, demonstration]
│   └── quality_threshold: number           -- 0.0-1.0

├── titles: map
│   ├── style: string                        -- direct | question | curiosity | howto
│   ├── avoid_clickbait: boolean             -- default true
│   ├── max_length: number                   -- default 70
│   └── preferred_keywords: string[]

├── descriptions: map
│   ├── length: string                       -- short | medium | long
│   ├── include_timestamps: boolean
│   └── tone: string                         -- educational | conversational | technical

└── hashtags: map
    ├── count: number                        -- default 15
    └── preferred_categories: string[]       -- [programming, AI, learning]
```

---

### Collection: `style_profile_history`

Document ID: `{timestamp}_{version}`

```
style_profile_history/{id}
├── version: number
├── changed_at: timestamp
├── trigger: string           -- "feedback" | "reference_learning" | "manual"
├── trigger_project_id: string | null
├── changes: map              -- {field_path: {old_value, new_value}}
└── feedback_summary: string  -- what the creator said
```

---

### Collection: `job_queue`

Single document: `job_queue/current`

```
job_queue/current
├── project_id: string | null
├── status: string            -- idle | pending | processing
├── last_heartbeat: timestamp
├── worker_session_id: string -- identifies which Colab session is working
└── queued_at: timestamp | null
```

---

### Collection: `reference_learning`

Document ID: `current`

```
reference_learning/current
├── status: string            -- idle | processing | complete | failed
├── reference_video_paths: string[]
├── processed_count: number
├── total_count: number
├── started_at: timestamp | null
├── completed_at: timestamp | null
└── extracted_metrics: map    -- raw metrics before profile merge
    ├── avg_segment_duration_s: number
    ├── cuts_per_minute: number
    ├── zoom_frequency_per_minute: number
    ├── hook_patterns: string[]
    └── topic_transition_avg_interval_s: number
```

---

## 2. Google Drive Folder Structure

```
MyDrive/
└── ai_editor/
    ├── config.json                 -- system configuration
    ├── input/                      -- raw uploaded videos (temp)
    │   ├── project_{id}/
    │   │   ├── recording_01.mp4
    │   │   └── recording_02.mp4
    ├── checkpoints/               -- stage output files
    │   └── project_{id}/
    │       ├── transcript.json
    │       ├── activity_windows.json
    │       ├── importance_scores.json
    │       ├── cut_plan.json
    │       ├── zoom_plan.json
    │       ├── shorts_plan.json
    │       └── metadata.json
    ├── output/                    -- completed project outputs
    │   └── project_{id}/
    │       ├── project_{id}.zip
    │       ├── edited_video.mp4   -- full quality
    │       └── preview_720p.mp4  -- for web streaming
    └── reference/                 -- temporary reference video storage
        └── ref_{title}.mp4       -- deleted after learning
```

---

## 3. ZIP Package Internal Structure

```
project_{id}.zip
├── edited_video.mp4
├── shorts/
│   ├── short_01.mp4
│   ├── short_01_title.txt
│   ├── short_02.mp4
│   ├── short_02_title.txt
│   └── ...
├── metadata/
│   ├── titles.txt
│   ├── description.txt
│   ├── hashtags.txt
│   ├── chapters.txt
│   └── thumbnail_prompt.md
├── reports/
│   ├── edit_decisions.md
│   ├── importance_scores.json
│   └── style_profile_snapshot.json
└── feedback/
    └── feedback_form.json        -- pre-filled form for submission
```

---

## 4. Firestore Free Tier Usage Analysis

| Operation | Frequency | Daily Count | Free Limit |
|-----------|-----------|-------------|------------|
| Progress writes (Colab) | ~1/min during processing | ~480 | 20K writes/day ✅ |
| Status reads (frontend) | onSnapshot listener | ~100 | 50K reads/day ✅ |
| Feedback writes | 1 per project | ~1 | 20K writes/day ✅ |
| Style profile reads | 1 per session | ~5 | 50K reads/day ✅ |
| Style profile writes | 1 per feedback | ~1 | 20K writes/day ✅ |

Free tier is more than sufficient for a single-user tool.

