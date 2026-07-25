import unittest
from pipeline.stages.shorts_detection import _score_short_candidate, _generate_short_candidate_windows

class TestShortsDetection(unittest.TestCase):

    def test_score_short_candidate_high_value(self):
        cand = {
            "text": "How to build a custom FastAPI backend. In this video we look at database setup.",
            "duration_sec": 45.0
        }
        scores = _score_short_candidate(cand)
        self.assertGreaterEqual(scores["composite_score"], 0.65)
        self.assertGreater(scores["hook_strength"], 0.70)
        self.assertGreater(scores["educational_value"], 0.50)

    def test_generate_short_candidate_windows(self):
        mock_transcript = [
            {"start": 0.0, "end": 10.0, "word": "Hello"},
            {"start": 10.0, "end": 25.0, "word": "and"},
            {"start": 25.0, "end": 40.0, "word": "welcome"},
            {"start": 40.0, "end": 55.0, "word": "to"},
            {"start": 55.0, "end": 70.0, "word": "tutorial"}
        ]
        windows = _generate_short_candidate_windows(mock_transcript, total_duration=80.0)
        self.assertTrue(len(windows) > 0)
        self.assertGreaterEqual(windows[0]["duration_sec"], 30.0)

if __name__ == "__main__":
    unittest.main()
