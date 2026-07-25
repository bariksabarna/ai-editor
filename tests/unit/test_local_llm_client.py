import unittest
from unittest.mock import MagicMock, patch
from pipeline.utils.local_llm_client import LocalLLMClient

class TestLocalLLMClient(unittest.TestCase):

    @patch("pipeline.utils.local_llm_client.os.makedirs")
    def test_json_clean_parsing(self, mock_makedirs):
        client = LocalLLMClient(cache_dir="/tmp/test_models")
        
        # Test cleaning backticks
        raw_json_str = "```json\n{\"edit_decisions\": [{\"action\": \"keep\"}]}\n```"
        with patch.object(client, "generate_reasoning", return_value=raw_json_str):
            result = client.generate_json_reasoning("Test Prompt")
            self.assertIn("edit_decisions", result)
            self.assertEqual(result["edit_decisions"][0]["action"], "keep")

    def test_unloaded_model_raises_on_failure(self):
        client = LocalLLMClient(model_id="non_existent_model_id", cache_dir="/tmp/invalid")
        with self.assertRaises(RuntimeError):
            client.load_model()

if __name__ == "__main__":
    unittest.main()
