import json
import logging
from typing import Dict, Any, List

logger = logging.getLogger("ai_editor")

class Config:
    def __init__(self, data: Dict[str, Any]):
        self.version = data.get("version", "1.0")
        
        # drive_folders
        drive_folders = data.get("drive_folders", {})
        self.drive_input_folder = drive_folders.get("input", "")
        self.drive_checkpoints_folder = drive_folders.get("checkpoints", "")
        self.drive_output_folder = drive_folders.get("output", "")
        self.drive_reference_folder = drive_folders.get("reference", "")
        self.drive_logs_folder = drive_folders.get("logs", "")
        
        # firebase
        firebase = data.get("firebase", {})
        self.firebase_project_id = firebase.get("project_id", "")
        self.firebase_creator_email = firebase.get("creator_email", "")
        
        # gmail
        gmail = data.get("gmail", {})
        self.gmail_address = gmail.get("address", "")
        self.gmail_recipient = gmail.get("recipient", "")
        
        # frontend_url
        self.frontend_url = data.get("frontend_url", "")
        
        # processing
        processing = data.get("processing", {})
        self.whisper_model_cpu = processing.get("whisper_model_cpu", "medium")
        self.whisper_model_gpu = processing.get("whisper_model_gpu", "large-v3")
        self.max_retries_per_stage = processing.get("max_retries_per_stage", 3)
        self.render_chunk_minutes = processing.get("render_chunk_minutes", 15)
        self.heartbeat_interval_seconds = processing.get("heartbeat_interval_seconds", 600)
        self.colab_poll_interval_seconds = processing.get("colab_poll_interval_seconds", 30)
        self.max_video_duration_hours = processing.get("max_video_duration_hours", 5)
        self.storage_safety_margin_gb = processing.get("storage_safety_margin_gb", 2.0)
        self.storage_warning_threshold_gb = processing.get("storage_warning_threshold_gb", 12.0)
        self.storage_block_threshold_gb = processing.get("storage_block_threshold_gb", 13.5)
        
        # llm
        llm = data.get("llm", {})
        self.llm_primary = llm.get("primary", "groq")
        self.llm_primary_model = llm.get("primary_model", "llama-3.1-70b-versatile")
        self.llm_fallback = llm.get("fallback", "gemini")
        self.llm_fallback_model = llm.get("fallback_model", "gemini-1.5-flash")
        self.llm_temperature = llm.get("temperature", 0.1)
        self.llm_max_tokens = llm.get("max_tokens", 4096)
        self.llm_batch_size = llm.get("batch_size", 50)
        
        # defaults
        defaults = data.get("defaults", {})
        self.silence_remove_seconds = defaults.get("silence_remove_seconds", 2.0)
        self.idle_remove_seconds = defaults.get("idle_remove_seconds", 3.0)
        self.importance_keep_threshold = defaults.get("importance_keep_threshold", 0.3)
        self.zoom_trigger_phrases = defaults.get("zoom_trigger_phrases", [
            "look at this", "notice that", "here", "right here",
            "focus on", "this line", "this code", "watch this",
            "important", "key thing", "pay attention"
        ])
        self.speed_loading_multiplier = defaults.get("speed_loading_multiplier", 6.0)
        self.speed_repetitive_multiplier = defaults.get("speed_repetitive_multiplier", 3.0)
        self.speed_idle_multiplier = defaults.get("speed_idle_multiplier", 4.0)
        self.shorts_min_seconds = defaults.get("shorts_min_seconds", 30)
        self.shorts_max_seconds = defaults.get("shorts_max_seconds", 90)
        self.shorts_quality_threshold = defaults.get("shorts_quality_threshold", 0.65)
        self.metadata_title_count = defaults.get("metadata_title_count", 3)
        self.metadata_hashtag_count = defaults.get("metadata_hashtag_count", 20)

def load_config(config_path: str) -> Config:
    """Loads configuration JSON file and returns a Config object."""
    logger.info(f"Loading config from {config_path}")
    try:
        with open(config_path, 'r') as f:
            data = json.load(f)
        return Config(data)
    except Exception as e:
        logger.error(f"Failed to load config from {config_path}: {e}")
        raise
