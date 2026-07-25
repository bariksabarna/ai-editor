import unittest
from unittest.mock import MagicMock
from pipeline.learning.behavior_db import BehaviorDatabase

class TestBehaviorDatabase(unittest.TestCase):

    def setUp(self):
        self.mock_db = MagicMock()
        self.behavior_db = BehaviorDatabase(self.mock_db)

    def test_record_behavior(self):
        doc_mock = MagicMock()
        self.mock_db.collection().document.return_value = doc_mock
        
        doc_id = self.behavior_db.record_behavior(
            situation="Speaker introduces key formula",
            action="Apply 110% zoom",
            context={"zoom": 1.1}
        )
        self.assertTrue(doc_mock.set.called)

    def test_default_fallback_behaviors(self):
        # Trigger fallback on query exception
        self.mock_db.collection().where().limit().stream.side_effect = Exception("DB connection error")
        behaviors = self.behavior_db.retrieve_similar_behaviors(["concept", "silence"])
        self.assertTrue(len(behaviors) > 0)
        self.assertIn("situation", behaviors[0])

if __name__ == "__main__":
    unittest.main()
