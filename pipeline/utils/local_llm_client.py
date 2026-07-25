"""
Local LLM Client for AI Editor V2.
Replaces external APIs (Groq, Gemini) with a local Qwen model running in Google Colab (GPU).
Caches model weights in Google Drive to prevent redundant downloads across runtimes.
Fails explicitly if the model cannot be loaded or executed (no silent heuristic fallbacks).
"""

import os
import json
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

# Default model ID for local execution in Colab T4 GPU
DEFAULT_MODEL_ID = "Qwen/Qwen2.5-7B-Instruct"

class LocalLLMClient:
    """Local LLM interface for Qwen models using HuggingFace Transformers & PyTorch."""
    
    def __init__(self, model_id: str = DEFAULT_MODEL_ID, cache_dir: Optional[str] = None):
        self.model_id = model_id
        self.cache_dir = cache_dir or os.environ.get(
            "MODEL_CACHE_DIR", "/content/drive/MyDrive/ai_editor/models"
        )
        self.tokenizer = None
        self.model = None
        self.is_loaded = False

    def load_model(self):
        """Loads the local Qwen LLM from Drive cache or downloads from HuggingFace."""
        if self.is_loaded:
            return

        logger.info(f"Loading local LLM: {self.model_id} (Cache Dir: {self.cache_dir})...")
        os.makedirs(self.cache_dir, exist_ok=True)

        try:
            import torch
            from transformers import AutoTokenizer, AutoModelForCausalLM

            # Determine device (cuda if GPU available)
            device = "cuda" if torch.cuda.is_available() else "cpu"
            logger.info(f"Using compute device: {device}")

            # Load Tokenizer
            self.tokenizer = AutoTokenizer.from_pretrained(
                self.model_id,
                cache_dir=self.cache_dir,
                trust_remote_code=True
            )

            # Load Model with float16 / 8-bit quantization for Colab T4 GPU
            load_kwargs = {
                "cache_dir": self.cache_dir,
                "trust_remote_code": True,
                "torch_dtype": torch.float16 if device == "cuda" else torch.float32,
            }

            if device == "cuda":
                load_kwargs["device_map"] = "auto"

            self.model = AutoModelForCausalLM.from_pretrained(
                self.model_id,
                **load_kwargs
            )

            self.is_loaded = True
            logger.info(f"✅ Local LLM {self.model_id} successfully loaded.")

        except Exception as e:
            logger.error(f"❌ Failed to load local LLM model {self.model_id}: {str(e)}")
            raise RuntimeError(
                f"AI Reasoning Engine Failure: Local model {self.model_id} could not be loaded. "
                f"Pipeline execution halted to prevent un-edited outputs. Error: {str(e)}"
            )

    def generate_reasoning(self, prompt: str, system_prompt: str = "", max_new_tokens: int = 2048) -> str:
        """Generates text completion using the loaded local model."""
        if not self.is_loaded:
            self.load_model()

        try:
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            # Format chat prompt
            formatted_prompt = self.tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True
            )

            model_inputs = self.tokenizer([formatted_prompt], return_tensors="pt").to(self.model.device)

            import torch
            with torch.no_grad():
                generated_ids = self.model.generate(
                    **model_inputs,
                    max_new_tokens=max_new_tokens,
                    temperature=0.3,
                    top_p=0.9,
                    do_sample=True,
                )

            # Extract generated response tokens only
            generated_ids = [
                output_ids[len(input_ids):]
                for input_ids, output_ids in zip(model_inputs.input_ids, generated_ids)
            ]

            response = self.tokenizer.batch_decode(generated_ids, skip_special_tokens=True)[0]
            return response.strip()

        except Exception as e:
            logger.error(f"❌ Local LLM inference failed: {str(e)}")
            raise RuntimeError(f"AI Reasoning Execution Error: {str(e)}")

    def generate_json_reasoning(self, prompt: str, system_prompt: str = "") -> Dict[str, Any]:
        """Generates and parses structured JSON output from the local model."""
        full_system_prompt = (
            system_prompt + "\n\nCRITICAL: Respond ONLY with valid JSON. "
            "Do not include markdown code block backticks ```json ... ``` or commentary outside JSON."
        )

        response_text = self.generate_reasoning(prompt, system_prompt=full_system_prompt)
        
        # Clean response string of markdown backticks if present
        clean_text = response_text.strip()
        if clean_text.startswith("```json"):
            clean_text = clean_text[7:]
        if clean_text.startswith("```"):
            clean_text = clean_text[3:]
        if clean_text.endswith("```"):
            clean_text = clean_text[:-3]
        clean_text = clean_text.strip()

        try:
            return json.loads(clean_text)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON from local LLM response: {response_text}")
            raise ValueError(f"Local LLM returned invalid JSON structure: {str(e)}")
