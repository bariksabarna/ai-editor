import unittest
from unittest.mock import MagicMock
from pipeline.models import Project, EditDecision
from pipeline.stages.cut_planning import cut_planning, merge_adjacent_decisions


def make_db_with_style(style_data: dict) -> MagicMock:
    mock_snap = MagicMock()
    mock_snap.exists = True
    mock_snap.to_dict.return_value = style_data

    mock_doc_ref = MagicMock()
    mock_doc_ref.get.return_value = mock_snap

    db = MagicMock()
    db.collection.return_value.document.return_value = mock_doc_ref
    return db


STYLE_DATA = {
    "long_form": {
        "min_silence_remove_seconds": 2.0,
        "speed_multipliers": {
            "loading": 6.0,
            "repetitive": 3.0,
            "idle": 4.0,
            "slow_typing": 1.5,
        },
    },
    "shorts": {},
    "titles": {},
    "descriptions": {},
    "hashtags": {},
}


class TestCutPlanning(unittest.TestCase):
    def setUp(self):
        self.project = Project(
            id="test_proj_456",
            name="Test Project",
            video_drive_paths=["file_1"],
            status="processing",
        )
        self.config = MagicMock()
        self.db = make_db_with_style(STYLE_DATA)

    # -----------------------------------------------------------------------
    def test_merge_adjacent_decisions_logic(self):
        """Consecutive identical operations are merged; different params stay separate."""
        decisions = [
            EditDecision(start=0.0, end=1.5, operation="keep", params={}, reason="A"),
            EditDecision(start=1.5, end=3.0, operation="keep", params={}, reason="B"),
            EditDecision(start=3.0, end=5.0, operation="speed_up", params={"multiplier": 3.0}, reason="C"),
            EditDecision(start=5.0, end=7.5, operation="speed_up", params={"multiplier": 3.0}, reason="D"),
            EditDecision(start=7.5, end=9.0, operation="speed_up", params={"multiplier": 1.5}, reason="E"),
            EditDecision(start=9.0, end=10.0, operation="remove", params={}, reason="F"),
        ]
        merged = merge_adjacent_decisions(decisions)

        self.assertEqual(len(merged), 4)

        # Two keeps → merged into one
        self.assertEqual(merged[0].operation, "keep")
        self.assertEqual(merged[0].start, 0.0)
        self.assertEqual(merged[0].end, 3.0)

        # Two speed_up 3.0x → merged
        self.assertEqual(merged[1].operation, "speed_up")
        self.assertEqual(merged[1].params["multiplier"], 3.0)
        self.assertEqual(merged[1].start, 3.0)
        self.assertEqual(merged[1].end, 7.5)

        # Different speed (1.5x) → separate
        self.assertEqual(merged[2].operation, "speed_up")
        self.assertEqual(merged[2].params["multiplier"], 1.5)

        self.assertEqual(merged[3].operation, "remove")

    def test_preserves_educational_content(self):
        """must_keep and should_keep segments are always mapped to 'keep' operation."""
        importance_output = {
            "segments": [
                {"start": 0.0, "end": 2.0, "action": "must_keep", "importance_score": 0.8, "reason": ""},
                {"start": 2.0, "end": 4.0, "action": "should_keep", "importance_score": 0.4, "reason": ""},
            ]
        }
        activity_output = {"windows": []}

        output = cut_planning(self.project, self.config, importance_output, activity_output, self.db)
        decs = output["decisions"]

        # Both segments are kept, so they should merge
        self.assertEqual(len(decs), 1)
        self.assertEqual(decs[0]["operation"], "keep")
        self.assertEqual(decs[0]["start"], 0.0)
        self.assertEqual(decs[0]["end"], 4.0)

    def test_silence_threshold_preservation(self):
        """Silence shorter than min_silence_remove_seconds is NOT removed."""
        importance_output = {
            "segments": [
                # 1.5 s silence < threshold of 2.0 s → must be converted to keep
                {"start": 0.0, "end": 1.5, "action": "can_remove", "importance_score": 0.05, "reason": "silence"},
            ]
        }
        activity_output = {"windows": []}

        output = cut_planning(self.project, self.config, importance_output, activity_output, self.db)
        decs = output["decisions"]

        self.assertEqual(len(decs), 1)
        self.assertEqual(decs[0]["operation"], "keep")
        self.assertIn("Preserved", decs[0]["reason"])

    def test_long_silence_is_removed(self):
        """Silence longer than min_silence_remove_seconds IS removed."""
        importance_output = {
            "segments": [
                # 5.0 s silence > threshold of 2.0 s → should be removed
                {"start": 0.0, "end": 5.0, "action": "can_remove", "importance_score": 0.05, "reason": "long silence"},
            ]
        }
        activity_output = {"windows": []}

        output = cut_planning(self.project, self.config, importance_output, activity_output, self.db)
        decs = output["decisions"]

        self.assertEqual(len(decs), 1)
        self.assertEqual(decs[0]["operation"], "remove")


if __name__ == "__main__":
    unittest.main()
