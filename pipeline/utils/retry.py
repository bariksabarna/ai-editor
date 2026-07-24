import time
import logging
from typing import Callable, Any
from pipeline.firestore_client import update_retry_count, reset_retry_count, mark_project_failed, get_last_checkpoint
from pipeline.email_sender import send_failure_email

logger = logging.getLogger("ai_editor")

class TransientError(Exception):
    """Exception raised for temporary errors that can be recovered with a retry."""
    pass

class ResourceError(Exception):
    """Exception raised when system/API resources are exhausted (e.g. storage full, OOM)."""
    pass

class StageFailed(Exception):
    """Exception raised when a stage fails permanently or after max retries."""
    pass

class LLMUnavailable(Exception):
    """Exception raised when all LLMs (Groq, Gemini) fail to respond."""
    pass

def run_stage_with_retry(
    stage_fn: Callable,
    project: Any,
    db: Any,
    config: Any,
    max_retries: int = 3,
    *args,
    **kwargs
) -> Any:
    """Runs a pipeline stage function with retry handling, logging attempt count to Firestore."""
    stage_name = stage_fn.__name__
    
    for attempt in range(1, max_retries + 1):
        try:
            # Update retry count in Firestore for frontend status monitoring
            update_retry_count(db, project.id, stage_name, attempt)
            
            # Execute the stage
            result = stage_fn(project, config, *args, **kwargs)
            
            # Reset retry count to 0 on success
            reset_retry_count(db, project.id, stage_name)
            return result
        
        except TransientError as e:
            wait = 30 * attempt  # 30s, 60s, 90s
            logger.warning(f"{stage_name} attempt {attempt} failed (transient): {e}. Retrying in {wait}s")
            time.sleep(wait)
            
        except ResourceError as e:
            logger.error(f"{stage_name} resource error: {e}")
            handle_terminal_failure(db, project, stage_name, str(e), config)
            raise
            
        except Exception as e:
            if attempt < max_retries:
                logger.warning(f"{stage_name} attempt {attempt} failed with exception: {e}. Retrying...")
                time.sleep(30 * attempt)
            else:
                handle_terminal_failure(db, project, stage_name, str(e), config)
                raise StageFailed(f"{stage_name} failed after {max_retries} attempts: {e}")

def handle_terminal_failure(db: Any, project: Any, stage: str, error_msg: str, config: Any) -> None:
    """Updates Firestore project status to failed and sends a failure notification email."""
    mark_project_failed(db, project.id, error_msg, stage)
    try:
        send_failure_email(project, stage, error_msg, config, db)
    except Exception as email_err:
        logger.error(f"Failed to send failure email: {email_err}")
