import logging
from typing import Any
from pipeline.learning.style_updater import update_style_profile_with_feedback

logger = logging.getLogger("ai_editor")

def process_feedback_and_update(
    db: Any,
    project_id: str,
    rating: int,
    feedback_text: str,
    config: Any
) -> None:
    """Entry point for processing submitted project feedback and updating creator style profile."""
    try:
        update_style_profile_with_feedback(db, rating, feedback_text, project_id, config)
    except Exception as e:
        logger.error(f"Error processing feedback for project {project_id}: {e}")
        raise
