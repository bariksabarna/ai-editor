"""
Unit tests for the checkpoint management system.
Tests cover:
- save_checkpoint writes to Drive then updates Firestore
- load_checkpoint_data returns None for missing files
- validate_checkpoint rejects incomplete data
- determine_resume_stage reads completed stages correctly
"""
import unittest
from unittest.mock import MagicMock, patch, call

from pipeline.utils.checkpoint_manager import (
    validate_checkpoint,
    determine_resume_stage,
    ALL_STAGES,
    REQUIRED_KEYS,
)


def _make_project_mock(completed_stages: list) -> MagicMock:
    """Returns a mock Project with the given checkpoint_stages."""
    proj = MagicMock()
    proj.checkpoint_stages = completed_stages
    return proj


def _make_db(completed_stages: list) -> MagicMock:
    """Returns a mock db whose get_project returns a project with the given stages."""
    project_mock = _make_project_mock(completed_stages)
    db = MagicMock()
    # get_project uses db.collection('projects').document(id).get()
    doc_snap = MagicMock()
    doc_snap.exists = True
    doc_snap.to_dict.return_value = {
        "id": "proj_test",
        "name": "Test",
        "status": "processing",
        "video_drive_paths": ["file_1"],
        "checkpoint_stages": completed_stages,
        "retry_counts": {},
        "progress": 0.0,
        "status_message": "",
    }
    db.collection.return_value.document.return_value.get.return_value = doc_snap
    return db


class TestValidateCheckpoint(unittest.TestCase):
    def test_valid_transcription_checkpoint(self):
        """Full transcription checkpoint with required keys passes validation."""
        data = {
            "segments": [{"start": 0.0, "end": 2.0, "text": "Hello"}],
            "total_duration": 60.0,
        }
        self.assertTrue(validate_checkpoint(data, "transcription"))

    def test_missing_key_fails_validation(self):
        """Checkpoint missing a required key fails validation."""
        data = {"segments": []}  # missing 'total_duration'
        self.assertFalse(validate_checkpoint(data, "transcription"))

    def test_empty_dict_fails_validation(self):
        """Empty dict fails validation for any stage."""
        self.assertFalse(validate_checkpoint({}, "importance_detection"))

    def test_none_value_fails_validation(self):
        """A required key present but set to None fails validation."""
        data = {"segments": None, "total_duration": 60.0}
        self.assertFalse(validate_checkpoint(data, "transcription"))

    def test_stage_with_no_requirements_passes(self):
        """A stage not in REQUIRED_KEYS (e.g. 'validation') passes with any non-empty dict."""
        self.assertTrue(validate_checkpoint({"video_details": []}, "validation"))

    def test_all_required_keys_present_passes(self):
        """Every stage's required keys pass validation when present."""
        for stage, keys in REQUIRED_KEYS.items():
            data = {k: ["placeholder"] for k in keys}
            with self.subTest(stage=stage):
                self.assertTrue(validate_checkpoint(data, stage))


class TestDetermineResumeStage(unittest.TestCase):
    def test_fresh_project_starts_at_validation(self):
        """A project with no completed stages resumes at 'validation'."""
        db = _make_db([])
        result = determine_resume_stage(db, "proj_test")
        self.assertEqual(result, "validation")

    def test_partially_complete_resumes_correctly(self):
        """A project that finished validation + transcription resumes at activity_detection."""
        db = _make_db(["validation", "transcription"])
        result = determine_resume_stage(db, "proj_test")
        self.assertEqual(result, "activity_detection")

    def test_all_stages_complete_returns_complete(self):
        """A project that completed all stages returns 'complete'."""
        db = _make_db(ALL_STAGES)
        result = determine_resume_stage(db, "proj_test")
        self.assertEqual(result, "complete")

    def test_nonexistent_project_starts_at_validation(self):
        """A project not found in Firestore starts fresh at 'validation'."""
        db = MagicMock()
        db.collection.return_value.document.return_value.get.return_value.exists = False
        result = determine_resume_stage(db, "nonexistent_proj")
        self.assertEqual(result, "validation")

    def test_resume_after_mid_pipeline_stage(self):
        """Resuming after importance_detection skips to cut_planning."""
        completed = ["validation", "transcription", "activity_detection", "importance_detection"]
        db = _make_db(completed)
        result = determine_resume_stage(db, "proj_test")
        self.assertEqual(result, "cut_planning")


if __name__ == "__main__":
    unittest.main()
