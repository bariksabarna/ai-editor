import copy
import unittest
from unittest.mock import MagicMock, patch, call
from pipeline.learning.style_updater import update_style_profile_with_feedback, get_nested_val, set_nested_val


class TestStyleProfile(unittest.TestCase):
    def setUp(self):
        # Setup initial style profile state (plain dict, no MagicMocks in it)
        self.initial_profile = {
            "schema_version": 2,
            "projects_processed": 0,
            "long_form": {
                "min_silence_remove_seconds": 2.0,
                "importance_keep_threshold": 0.3,
                "preserve_uncertain_content": True
            },
            "learning_history": {"adjustments": []}
        }

        # Build mock snapshot
        self.mock_snap = MagicMock()
        self.mock_snap.exists = True
        # Return a deep copy so mutations don't corrupt successive calls
        self.mock_snap.to_dict.side_effect = lambda: copy.deepcopy(self.initial_profile)

        # Build a pinned profile_ref mock
        self.mock_profile_ref = MagicMock()
        self.mock_profile_ref.get.return_value = self.mock_snap

        # Wire the db so db.collection(...).document(...) always returns the pinned ref
        self.db = MagicMock()
        self.db.collection.return_value.document.return_value = self.mock_profile_ref

        self.config = MagicMock()

    def test_nested_value_get_and_set(self):
        """Verify dot-notation path helpers retrieve and modify nested structures correctly."""
        d = {"a": {"b": {"c": 42}}}
        self.assertEqual(get_nested_val(d, "a.b.c"), 42)
        self.assertIsNone(get_nested_val(d, "a.z"))

        set_nested_val(d, "a.b.d", 99)
        self.assertEqual(d["a"]["b"]["d"], 99)

    @patch('pipeline.learning.style_updater.call_llm')
    def test_style_updater_clamps_bounds_and_enforces_rules(self, mock_call_llm):
        """Verify that style updater clamps parameters and keeps immutable rules intact."""
        # LLM suggests updates with out-of-bound values
        mock_call_llm.return_value = {
            "changes": [
                # 1. importance_keep_threshold: 0.65 → must be clamped to max 0.5
                {"parameter": "long_form.importance_keep_threshold", "new_value": 0.65, "reason": "Higher threshold"},
                # 2. min_silence_remove_seconds: 12.0 → must be clamped to max 10.0
                {"parameter": "long_form.min_silence_remove_seconds", "new_value": 12.0, "reason": "Much longer cuts"},
                # 3. min_idle_remove_seconds: 0.2 → must be clamped to min 1.0
                {"parameter": "long_form.min_idle_remove_seconds", "new_value": 0.2, "reason": "Super short idle cuts"},
            ]
        }

        update_style_profile_with_feedback(self.db, 4, "Too many cuts", "proj_999", self.config)

        # Verify .set() was called on the pinned profile_ref
        self.assertTrue(self.mock_profile_ref.set.called, "profile_ref.set() was never called")

        # Extract the dict that was saved
        save_call_args = self.mock_profile_ref.set.call_args[0][0]

        # 1. importance_keep_threshold clamped to 0.5 (not 0.65)
        self.assertEqual(save_call_args['long_form']['importance_keep_threshold'], 0.5)

        # 2. min_silence_remove_seconds clamped to 10.0 (not 12.0)
        self.assertEqual(save_call_args['long_form']['min_silence_remove_seconds'], 10.0)

        # 3. min_idle_remove_seconds clamped to 1.0 (not 0.2)
        self.assertEqual(save_call_args['long_form']['min_idle_remove_seconds'], 1.0)

        # 4. preserve_uncertain_content must remain True (immutable rule)
        self.assertTrue(save_call_args['long_form']['preserve_uncertain_content'])

        # 5. A learning history entry must have been appended
        adjustments = save_call_args.get('learning_history', {}).get('adjustments', [])
        self.assertEqual(len(adjustments), 1)
        adj = adjustments[0]
        self.assertEqual(adj['project_id'], "proj_999")
        self.assertEqual(adj['rating'], 4)


if __name__ == '__main__':
    unittest.main()
