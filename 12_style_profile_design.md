# 12 — Style Profile Design

**Document Type:** Style Profile Design
**Version:** 1.0

---

## 1. Purpose

The Style Profile is the persistent memory of the system. It encodes everything learned about the creator's editing preferences in a structured, interpretable, and adjustable format.

It is not a neural network. It is a calibrated parameter set.

---

## 2. Full Profile Schema (JSON)

```json
{
  "schema_version": 2,
  "last_updated": "2024-01-15T14:30:00Z",
  "projects_processed": 7,
  "feedback_weight": 0.35,
  "reference_weight": 0.65,

  "long_form": {
    "min_silence_remove_seconds": 2.0,
    "min_idle_remove_seconds": 3.0,
    "importance_keep_threshold": 0.3,
    "preserve_uncertain_content": true,
    "preferred_avg_segment_duration_s": 8.5,
    "max_consecutive_cuts": 5,
    "preserve_mistakes_and_lessons": true,
    "preserve_natural_thinking_pauses": true,
    "educational_density_preference": "high",
    "zoom_frequency_target": "medium",
    "zoom_min_duration_s": 2.0,
    "zoom_max_duration_s": 8.0,
    "zoom_trigger_phrases": [
      "look at this", "notice", "here", "important",
      "key thing", "watch", "focus on", "right here"
    ],
    "speed_multipliers": {
      "loading_compilation": 6.0,
      "repetitive_actions": 3.0,
      "idle_no_activity": 4.0,
      "slow_typing": 1.5
    },
    "audio_normalize": true
  },

  "shorts": {
    "min_duration_seconds": 30,
    "max_duration_seconds": 90,
    "quality_threshold": 0.65,
    "prefer_content_types": ["concept_explanation", "practical_demonstration", "aha_moment"],
    "avoid_content_types": ["long_setup", "repetitive_scrolling"],
    "crop_strategy": "activity_centroid",
    "max_per_video": 10,
    "title_style": "direct"
  },

  "titles": {
    "style": "educational",
    "avoid_clickbait": true,
    "max_length": 70,
    "include_keywords": true,
    "preferred_formats": ["How I ...", "Building ...", "I learned ..."],
    "avoid_phrases": ["You won't believe", "SHOCKING", "INSANE"]
  },

  "descriptions": {
    "length": "medium",
    "include_chapters": true,
    "include_links_placeholder": true,
    "tone": "conversational_educational",
    "include_what_you_learn": true
  },

  "hashtags": {
    "count": 20,
    "preferred_categories": ["programming", "AI", "learning", "project_build"],
    "include_niche_tags": true,
    "include_broad_tags": true
  },

  "learning_history": {
    "adjustments": [
      {
        "timestamp": "2024-01-10T09:00:00Z",
        "trigger": "feedback",
        "project_id": "proj_001",
        "rating": 5,
        "changes": {
          "long_form.min_silence_remove_seconds": {"old": 1.5, "new": 2.0},
          "long_form.zoom_frequency_target": {"old": "high", "new": "medium"}
        },
        "feedback_summary": "Too many cuts and zooms"
      }
    ]
  }
}
```

---

## 3. Parameter Bounds

Each parameter has enforced bounds to prevent feedback from pushing settings into nonsensical ranges.

| Parameter | Min | Max | Default |
|-----------|-----|-----|---------|
| min_silence_remove_seconds | 0.5 | 10.0 | 2.0 |
| min_idle_remove_seconds | 1.0 | 15.0 | 3.0 |
| importance_keep_threshold | 0.1 | 0.5 | 0.3 |
| preferred_avg_segment_duration_s | 2.0 | 60.0 | 8.5 |
| zoom_min_duration_s | 1.0 | 5.0 | 2.0 |
| zoom_max_duration_s | 3.0 | 15.0 | 8.0 |
| speed_multipliers.loading | 2.0 | 16.0 | 6.0 |
| speed_multipliers.repetitive | 1.5 | 8.0 | 3.0 |
| shorts.min_duration_seconds | 15 | 60 | 30 |
| shorts.max_duration_seconds | 45 | 180 | 90 |
| shorts.quality_threshold | 0.3 | 0.9 | 0.65 |

---

## 4. Immutable Rules (Cannot Be Overridden by Learning)

These rules are hardcoded and protected from style profile adjustments:

1. `preserve_uncertain_content` is always `true` — content with score 0.3–0.7 is always kept
2. Importance threshold cannot exceed 0.5 — the system cannot be taught to cut uncertain content
3. A segment is never removed if any of these are true:
   - Speaker is mid-sentence
   - Transcript contains an explanation trigger phrase
   - Adjacent segments are both `must_keep`

---

## 5. Profile Display Format (Frontend)

The frontend translates raw parameters into human-readable preference statements:

```
Current Preferences:

Long-form Editing:
  • Remove silence longer than 2.0 seconds
  • Keep all content scoring above 30% importance
  • Always keep content when uncertain (protected)
  • Speed up: loading 6x, repetitive actions 3x
  • Zoom: moderate frequency
  • Preserve mistakes and lessons: YES

Shorts:
  • Target duration: 30–90 seconds
  • Prefer: concept explanations, practical demos
  • Quality threshold: 65%

Titles:
  • Style: educational and direct
  • Avoid clickbait: YES
  • Max length: 70 characters

Learning Status:
  • Projects processed: 7
  • Reference influence: 65%
  • Your feedback influence: 35%
```

