# 15 — Feedback Learning System

**Document Type:** Feedback Learning System
**Version:** 1.0

---

## 1. Purpose

The feedback learning system is the continuous improvement loop. After every project, the creator rates the output and optionally describes specific issues. This document describes how those inputs are converted into concrete style profile changes.

---

## 2. Feedback Lifecycle

```
Creator submits rating + text
          │
          ▼
Text parsed by LLM → structured signals
          │
          ▼
Pattern detector checks feedback history
          │
          ▼
Adjustment magnitude computed (based on rating + history)
          │
          ▼
Style profile parameters adjusted (within bounds)
          │
          ▼
Change logged to style_profile_history
          │
          ▼
Profile version incremented + saved to Firestore
          │
          ▼
Feedback weight increased (+0.05, max 0.95)
```

---

## 3. Rating-to-Signal Mapping

When no text feedback is provided, rating alone drives adjustment:

| Rating | Signal | Action |
|--------|--------|--------|
| 1–3 | Strong dissatisfaction | Flag for specific text feedback request; apply moderate keep-bias increase |
| 4–5 | Moderate dissatisfaction | Apply small keep-bias increase; reduce cut aggressiveness |
| 6 | Slight dissatisfaction | Minor parameter nudges toward safer defaults |
| 7 | Acceptable | Apply small positive reinforcement; no major change |
| 8–9 | Good | Reinforce current parameters; slight drift toward current settings |
| 10 | Excellent | Strong positive reinforcement; lock current parameters more tightly |

**Key principle:** Low ratings without text are ambiguous. The system makes conservative corrections. Text feedback enables precise corrections.

---

## 4. Text Feedback Examples and Resulting Changes

| Feedback Text | Extracted Signal | Parameter Change |
|---------------|-----------------|-----------------|
| "Too many cuts in the explanation" | cuts: decrease, target: long_form | min_silence_remove_seconds += 0.5s |
| "The part at 8:30 explaining X was cut" | important_content_cut: true | importance_keep_threshold -= 0.03 |
| "Speed up the loading screens more" | speed: increase, context: loading | speed_multipliers.loading += 1.0 |
| "Too fast overall" | speed: decrease | all multipliers -= 0.5 |
| "Short #2 was perfect" | shorts_quality: positive | quality_threshold -= 0.05 (generate more like #2) |
| "Shorts too long" | shorts_duration: decrease | max_duration_seconds -= 10 |
| "Titles feel clickbaity" | titles: less_clickbait | avoid_clickbait=true; style='direct' |
| "Need more zoom on code" | zoom: increase | zoom_frequency_target → 'high' |
| "Too much zoom, distracting" | zoom: decrease | zoom_frequency_target → 'low' |
| "Keep the mistakes, they're educational" | preserve_mistakes: yes | preserve_mistakes_and_lessons=true |

---

## 5. Repeated Pattern Amplification

```python
def apply_pattern_amplification(
    pending_adjustment: Adjustment,
    feedback_history: List[FeedbackRecord]
) -> Adjustment:
    """Amplify adjustments when same feedback appears repeatedly."""
    
    similar_count = count_similar_signals(
        pending_adjustment.signal,
        feedback_history,
        lookback=20  # last 20 feedback submissions
    )
    
    if similar_count >= 5:
        # Significant: 3x the base magnitude
        pending_adjustment.magnitude *= 3.0
        pending_adjustment.trigger = 'pattern_significant'
    elif similar_count >= 3:
        # Moderate: 1.75x the base magnitude
        pending_adjustment.magnitude *= 1.75
        pending_adjustment.trigger = 'pattern_moderate'
    
    return pending_adjustment
```

---

## 6. Convergence Behavior

As the system processes more projects and receives more feedback, adjustments become smaller. This prevents oscillation and ensures the profile stabilizes.

```python
CONVERGENCE_TABLE = {
    # (projects_processed, max_adjustment_per_field)
    0:  0.25,   # New system: large adjustments allowed
    5:  0.18,
    10: 0.12,
    15: 0.08,
    20: 0.05,   # Mature system: small fine-tuning only
    30: 0.03,
}
```

Pattern-detected adjustments bypass convergence dampening — if the creator repeatedly complains about the same thing, the system must respond regardless of maturity.

---

## 7. Feedback Storage Format

```json
{
  "project_id": "proj_20240115",
  "rating": 6,
  "text": "Cut too many explanations. Shorts were good.",
  "submitted_at": "2024-01-15T18:00:00Z",
  "parsed_signals": [
    {
      "target": "cuts",
      "direction": "decrease",
      "strength": "moderate",
      "context": "explanation segments were over-cut"
    },
    {
      "target": "shorts",
      "direction": "keep_same",
      "strength": "slight",
      "context": "shorts quality positive"
    }
  ],
  "adjustments_applied": true,
  "adjustments_summary": "Increased silence threshold from 2.0s to 2.5s. Decreased importance threshold from 0.30 to 0.27."
}
```

---

## 8. What Feedback Cannot Change

The following are protected and cannot be modified by feedback:
- `preserve_uncertain_content` — always true
- `importance_keep_threshold` — cannot exceed 0.5 (cannot be taught to cut uncertain content)
- The 3-retry failure limit
- Checkpoint behavior

