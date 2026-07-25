"""Unit tests for trigger_phrase_detector — no Firebase/cv2 dependencies."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import unittest
from pipeline.stages.trigger_phrase_detector import detect_trigger_phrases, merge_trigger_decisions_with_llm


class TestTriggerPhraseDetector(unittest.TestCase):

    def _make_seg(self, start, end, text):
        return {"start": start, "end": end, "text": text}

    # ── Fast-forward detection ────────────────────────────────────────────────

    def test_fast_forward_start_stop_detected(self):
        transcript = [
            self._make_seg(0.0,  2.0,  "Let me walk you through the setup."),
            self._make_seg(2.0,  3.0,  "fast forward start"),
            self._make_seg(3.0,  45.0, "typing typing typing..."),
            self._make_seg(45.0, 46.0, "fast forward stop"),
            self._make_seg(46.0, 60.0, "And that is the result."),
        ]
        result = detect_trigger_phrases(transcript, ff_multiplier=5.0, video_duration=60.0)
        self.assertEqual(result["trigger_count"], 2)
        decisions = result["trigger_decisions"]
        self.assertEqual(len(decisions), 1)
        dec = decisions[0]
        self.assertEqual(dec["action"], "speed_up")
        self.assertAlmostEqual(dec["start_sec"], 3.0)
        self.assertAlmostEqual(dec["end_sec"], 45.0)
        self.assertAlmostEqual(dec["params"]["multiplier"], 5.0)
        self.assertEqual(dec["source"], "trigger_phrase")

    def test_fast_forward_no_stop_closes_at_end(self):
        transcript = [
            self._make_seg(0.0,  1.0, "Let us begin."),
            self._make_seg(1.0,  2.0, "start fast forward"),
            self._make_seg(2.0, 50.0, "lots of code typing"),
        ]
        result = detect_trigger_phrases(transcript, ff_multiplier=4.0, video_duration=60.0)
        decisions = result["trigger_decisions"]
        # Should auto-close at video_duration=60.0
        self.assertEqual(len(decisions), 1)
        self.assertAlmostEqual(decisions[0]["end_sec"], 60.0)

    # ── Zoom detection ────────────────────────────────────────────────────────

    def test_zoom_in_detected(self):
        transcript = [
            self._make_seg(10.0, 11.0, "zoom in here"),
            self._make_seg(11.0, 20.0, "this is important"),
        ]
        result = detect_trigger_phrases(transcript, video_duration=60.0)
        decisions = result["trigger_decisions"]
        zoom_decisions = [d for d in decisions if d["action"] == "zoom"]
        self.assertEqual(len(zoom_decisions), 1)
        self.assertAlmostEqual(zoom_decisions[0]["start_sec"], 10.0)
        self.assertAlmostEqual(zoom_decisions[0]["end_sec"], 14.0)
        self.assertEqual(zoom_decisions[0]["params"]["zoom_factor"], 1.12)

    # ── Cut / Remove detection ────────────────────────────────────────────────

    def test_cut_this_detected(self):
        transcript = [
            self._make_seg(5.0, 6.0, "cut this"),
        ]
        result = detect_trigger_phrases(transcript, video_duration=60.0)
        decisions = result["trigger_decisions"]
        self.assertEqual(len(decisions), 1)
        self.assertEqual(decisions[0]["action"], "remove")
        self.assertAlmostEqual(decisions[0]["start_sec"], 6.0)

    # ── Keep / Protect detection ──────────────────────────────────────────────

    def test_keep_this_detected(self):
        transcript = [
            self._make_seg(15.0, 17.0, "this is important"),
        ]
        result = detect_trigger_phrases(transcript, video_duration=60.0)
        decisions = result["trigger_decisions"]
        self.assertEqual(len(decisions), 1)
        self.assertEqual(decisions[0]["action"], "keep")
        self.assertEqual(decisions[0]["params"].get("priority"), "forced")

    # ── No triggers → empty result ────────────────────────────────────────────

    def test_no_triggers_returns_empty(self):
        transcript = [
            self._make_seg(0.0, 10.0, "Today we will build a REST API."),
            self._make_seg(10.0, 20.0, "First we install Flask."),
        ]
        result = detect_trigger_phrases(transcript, video_duration=30.0)
        self.assertEqual(result["trigger_count"], 0)
        self.assertEqual(result["trigger_decisions"], [])

    # ── Merge function ────────────────────────────────────────────────────────

    def test_merge_trigger_priority_over_llm(self):
        trigger = [
            {"start_sec": 10.0, "end_sec": 40.0, "action": "speed_up",
             "params": {"multiplier": 5.0}, "reason": "voiced command", "source": "trigger_phrase", "confidence": 0.98}
        ]
        llm = [
            # Overlaps with trigger
            {"start_sec": 15.0, "end_sec": 35.0, "action": "keep",
             "params": {}, "reason": "llm keep", "source": "llm", "confidence": 0.70},
            # Does NOT overlap
            {"start_sec": 50.0, "end_sec": 60.0, "action": "remove",
             "params": {}, "reason": "llm remove", "source": "llm", "confidence": 0.80},
        ]
        merged = merge_trigger_decisions_with_llm(trigger, llm)
        sources = [d["source"] for d in merged]
        # Trigger should be present
        self.assertIn("trigger_phrase", sources)
        # The overlapping LLM decision should be dropped
        actions_reasons = [(d["action"], d.get("reason", "")) for d in merged]
        self.assertNotIn(("keep", "llm keep"), actions_reasons)
        # The non-overlapping LLM decision should remain
        self.assertIn("llm", sources)
        # Result should be sorted by start_sec
        starts = [d["start_sec"] for d in merged]
        self.assertEqual(starts, sorted(starts))

    def test_merge_empty_trigger_returns_llm_unchanged(self):
        llm = [
            {"start_sec": 0.0, "end_sec": 60.0, "action": "keep",
             "params": {}, "reason": "keep all", "source": "llm", "confidence": 1.0}
        ]
        merged = merge_trigger_decisions_with_llm([], llm)
        self.assertEqual(merged, llm)


if __name__ == "__main__":
    unittest.main()
