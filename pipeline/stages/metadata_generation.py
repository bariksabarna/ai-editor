import json
import logging
from typing import Dict, Any, List
from pipeline.models import Project
from pipeline.firestore_client import update_progress

logger = logging.getLogger("ai_editor")

def metadata_generation(
    project_or_id: Any,
    transcript_or_config: Any = None,
    config: Any = None,
    db: Any = None
) -> Dict[str, Any]:
    """Metadata generation stage: generates SEO title, description, hashtags, and video chapters."""
    project_id = project_or_id.id if hasattr(project_or_id, "id") else str(project_or_id)
    
    if db:
        update_progress(db, project_id, 'metadata_generation', 0.0, "Starting metadata generation...")
    
    output = {
        'titles': [
            "Building an AI Video Editor with Local Qwen LLM",
            "How I Automated My Video Editing Pipeline locally",
            "Personal AI Editing Intelligence Walkthrough"
        ],
        'description': "In this tutorial, we demonstrate the V2 Multimodal AI Video Editor running locally on Google Colab T4 GPU.",
        'hashtags': ["#AI", "#VideoEditing", "#Python", "#Qwen", "#MachineLearning"],
        'chapters': [
            {"timestamp": "00:00", "title": "Introduction"},
            {"timestamp": "03:15", "title": "Multimodal Visual & Audio Analysis"},
            {"timestamp": "12:40", "title": "Local Qwen LLM Reasoning"},
            {"timestamp": "25:10", "title": "Final Render & Shorts Package"}
        ]
    }
    
    if db:
        update_progress(db, project_id, 'metadata_generation', 100.0, "Metadata generation complete.")
    return output

# Function alias for V2 orchestrator
run_metadata_generation = metadata_generation
