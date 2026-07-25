import unittest
from unittest.mock import MagicMock, patch, call
from pipeline.learning.reference_comparator import compare_raw_and_edited_video, calibrate_profile_from_comparison

class TestReferenceComparator(unittest.TestCase):

    def test_compare_raw_and_edited_video(self):
        raw_transcript = [
            {"start": 0.0, "end": 1.0, "text": "hello", "word": "hello"},
            {"start": 1.0, "end": 2.0, "text": "world", "word": "world"},
            {"start": 2.0, "end": 3.0, "text": "this", "word": "this"},
            {"start": 3.0, "end": 4.0, "text": "is", "word": "is"},
            {"start": 4.0, "end": 5.0, "text": "a", "word": "a"},
            {"start": 5.0, "end": 6.0, "text": "test", "word": "test"},
        ]
        # User removed "world" and "this" (from start 1.0 to end 3.0)
        edited_transcript = [
            {"start": 0.0, "end": 1.0, "text": "hello", "word": "hello"},
            {"start": 1.0, "end": 2.0, "text": "is", "word": "is"},
            {"start": 2.0, "end": 3.0, "text": "a", "word": "a"},
            {"start": 3.0, "end": 4.0, "text": "test", "word": "test"},
        ]

        behaviors = compare_raw_and_edited_video(
            raw_transcript=raw_transcript,
            edited_transcript=edited_transcript,
            raw_duration=6.0,
            edited_duration=4.0
        )

        self.assertEqual(len(behaviors), 1)
        b = behaviors[0]
        self.assertIn("removed this segment", b["action"])
        self.assertEqual(b["context"]["start_sec"], 1.0)
        self.assertEqual(b["context"]["end_sec"], 3.0)
        self.assertEqual(b["context"]["duration_sec"], 2.0)
        self.assertEqual(b["context"]["removed_text"], "world this")

    def test_calibrate_profile_from_comparison(self):
        # Setup mock db
        db = MagicMock()
        profile_ref = MagicMock()
        profile_snap = MagicMock()
        profile_snap.exists = True
        
        initial_profile = {
            "version": 1,
            "projects_processed": 0,
            "long_form": {
                "min_silence_remove_seconds": 2.0,
                "preferred_avg_segment_duration_s": 8.5,
                "importance_keep_threshold": 0.3
            }
        }
        profile_snap.to_dict.return_value = initial_profile
        profile_ref.get.return_value = profile_snap
        
        # Wire db.collection().document()
        collections = {}
        def get_collection(name):
            col = MagicMock()
            collections[name] = col
            # document() returns profile_ref for 'current' or 'default'
            col.document.return_value = profile_ref
            return col
            
        db.collection.side_effect = get_collection

        behaviors = [
            {
                "situation": "Raw video segment of duration 1.8s",
                "action": "Creator removed this segment during manual edit",
                "context": {
                    "start_sec": 1.0,
                    "end_sec": 2.8,
                    "duration_sec": 1.8,
                    "removed_text": "bla bla"
                }
            }
        ]

        # Call calibration
        calibrate_profile_from_comparison(db, raw_duration=10.0, edited_duration=5.0, behaviors=behaviors)

        # Check set was called on the mock profile_ref
        self.assertTrue(profile_ref.set.called)
        
        # Verify both 'current' and 'default' were set (via db.collection side_effects)
        db.collection.assert_any_call('style_profile')
        db.collection.assert_any_call('style_profiles')
        
        # Check settings
        saved_dict = profile_ref.set.call_args_list[0][0][0]
        # Silence limit should be updated (1.8 - 0.2 = 1.6)
        self.assertEqual(saved_dict["long_form"]["min_silence_remove_seconds"], 1.6)
        # Average segment duration should be reduced (keep ratio is 0.5, so 8.5 * (0.5 + 0.5 * 0.5) = 8.5 * 0.75 = 6.38)
        self.assertEqual(saved_dict["long_form"]["preferred_avg_segment_duration_s"], 6.38)

if __name__ == "__main__":
    unittest.main()
