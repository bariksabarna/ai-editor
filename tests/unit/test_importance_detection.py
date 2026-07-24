import unittest
from unittest.mock import MagicMock, patch
from pipeline.models import Project, StyleProfile
from pipeline.stages.importance_detection import (
    importance_detection,
    classify_action,
    run_heuristic_importance,
)
from pipeline.utils.retry import LLMUnavailable


def make_db_with_style_profile(profile_data: dict) -> MagicMock:
    """Creates a mock Firestore db whose style_profile/current document returns profile_data."""
    mock_snap = MagicMock()
    mock_snap.exists = True
    mock_snap.to_dict.return_value = profile_data

    mock_doc_ref = MagicMock()
    mock_doc_ref.get.return_value = mock_snap

    db = MagicMock()
    # Every call to db.collection(...).document(...) returns our pinned mock
    db.collection.return_value.document.return_value = mock_doc_ref
    return db


STYLE_DATA = {
    "long_form": {
        "importance_keep_threshold": 0.3,
        "preserve_uncertain_content": True,
        "speed_multipliers": {"loading": 6.0, "repetitive": 3.0, "idle": 4.0, "slow_typing": 1.5},
    },
    "shorts": {},
    "titles": {},
    "descriptions": {},
    "hashtags": {},
}


class TestImportanceDetection(unittest.TestCase):
    def setUp(self):
        self.project = Project(
            id="test_proj_123",
            name="Test Project",
            video_drive_paths=["file_1"],
            status="processing",
        )
        self.config = MagicMock()
        self.config.llm_batch_size = 5
        self.config.llm_primary_model = "llama-3.1-70b-versatile"
        self.config.llm_fallback_model = "gemini-1.5-flash"
        self.db = make_db_with_style_profile(STYLE_DATA)

    # -----------------------------------------------------------------------
    def test_classify_action_safety_margins(self):
        """Scores 0.3–0.7 must always be 'should_keep' (safety margin)."""
        thresh = 0.3
        self.assertEqual(classify_action(0.75, thresh), "must_keep")
        self.assertEqual(classify_action(0.70, thresh), "must_keep")
        self.assertEqual(classify_action(0.69, thresh), "should_keep")
        self.assertEqual(classify_action(0.50, thresh), "should_keep")
        self.assertEqual(classify_action(0.30, thresh), "should_keep")
        self.assertEqual(classify_action(0.20, thresh), "can_compress")
        self.assertEqual(classify_action(0.10, thresh), "can_remove")

    def test_classify_action_custom_keep_threshold(self):
        """Keep classification adapts to custom thresholds (capped at 0.5)."""
        self.assertEqual(classify_action(0.45, 0.4), "should_keep")
        self.assertEqual(classify_action(0.35, 0.4), "can_compress")
        self.assertEqual(classify_action(0.14, 0.4), "can_remove")

    def test_heuristic_fallback_when_llm_fails(self):
        """When LLM is unavailable heuristics preserve speech/motion and remove pure silence."""
        segments = [
            {"start": 0.0, "end": 2.0, "text": "Hello world", "confidence": 0.9},
            {"start": 2.0, "end": 4.0, "text": "", "confidence": 1.0},
        ]
        windows = [
            {"start": 0.0, "end": 2.0, "visual_score": 0.02, "audio_active": True},
            {"start": 2.0, "end": 4.0, "visual_score": 0.00, "audio_active": False},
        ]
        results = run_heuristic_importance(segments, windows, keep_thresh=0.3)

        # Segment with speech → should_keep
        self.assertEqual(results[0]["action"], "should_keep")
        self.assertEqual(results[0]["importance_score"], 0.6)

        # Segment with no speech + no audio/motion → can_remove
        self.assertEqual(results[1]["action"], "can_remove")
        self.assertEqual(results[1]["importance_score"], 0.1)

    @patch("pipeline.stages.importance_detection.call_llm")
    def test_llm_based_scoring_success(self, mock_call_llm):
        """LLM scores are mapped correctly; 0.45 → should_keep (safety margin)."""
        mock_call_llm.return_value = {
            "scores": [
                {"start": 0.0, "end": 2.0, "score": 0.85, "reason": "High education"},
                {"start": 2.0, "end": 4.0, "score": 0.45, "reason": "Uncertain code explain"},
            ]
        }
        trans_output = {
            "segments": [
                {"start": 0.0, "end": 2.0, "text": "Educational explanation", "confidence": 0.9},
                {"start": 2.0, "end": 4.0, "text": "Uncertain text", "confidence": 0.8},
            ]
        }
        activity_output = {
            "windows": [
                {"start": 0.0, "end": 2.0, "visual_score": 0.01, "audio_active": True},
                {"start": 2.0, "end": 4.0, "visual_score": 0.01, "audio_active": True},
            ]
        }

        output = importance_detection(
            self.project, self.config, trans_output, activity_output, self.db
        )
        segs = output["segments"]

        self.assertAlmostEqual(segs[0]["importance_score"], 0.85)
        self.assertEqual(segs[0]["action"], "must_keep")

        self.assertAlmostEqual(segs[1]["importance_score"], 0.45)
        self.assertEqual(segs[1]["action"], "should_keep")  # 0.45 is within 0.3–0.7


if __name__ == "__main__":
    unittest.main()
