import time
import logging
import datetime
from typing import Optional, Dict, Any

from pipeline.models import Project
from pipeline.firestore_client import get_project, get_style_profile
from pipeline.utils.checkpoint_manager import load_checkpoint_data, save_checkpoint, cleanup_checkpoints
from pipeline.utils.retry import run_stage_with_retry, StageFailed
from pipeline.email_sender import send_completion_email, send_failure_email

# Import stages
from pipeline.stages import (
    validation,
    transcription,
    activity_detection,
    importance_detection,
    cut_planning,
    zoom_planning,
    shorts_detection,
    metadata_generation,
    rendering,
    packaging
)

logger = logging.getLogger("ai_editor")

ALL_STAGES = [
    'validation',
    'transcription',
    'activity_detection',
    'importance_detection',
    'cut_planning',
    'zoom_planning',
    'shorts_detection',
    'metadata_generation',
    'rendering',
    'packaging'
]

def format_duration(seconds: float) -> str:
    """Formats float seconds into a readable string (e.g. 1h 23m 45s)."""
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    return f"{h}h {m}m {s}s" if h > 0 else f"{m}m {s}s"

def run_pipeline(project_id: str, config: Any, drive_service: Any, db: Any) -> bool:
    """
    Orchestrates the entire end-to-end processing pipeline for a project,
    supporting resumption from checkpoints and handling stage errors.
    """
    logger.info(f"Starting pipeline orchestration for project: {project_id}")
    start_time = time.time()
    
    # 1. Fetch project from Firestore
    project = get_project(db, project_id)
    if not project:
        logger.error(f"Project {project_id} not found in Firestore.")
        return False
        
    # Check if project is already completed
    if project.status == 'completed':
        logger.info(f"Project {project_id} is already completed. Skipping processing.")
        return True
        
    # 2. Mark project status to processing if it was pending
    if project.status == 'pending':
        db.collection('projects').document(project_id).update({
            'status': 'processing',
            'started_at': datetime.datetime.utcnow()
        })
        project.status = 'processing'
        
    completed_stages = set(project.checkpoint_stages or [])
    context: Dict[str, Any] = {}
    
    # 3. Load completed stage data from checkpoints to populate execution context
    for stage in ALL_STAGES:
        if stage in completed_stages:
            logger.info(f"Loading checkpoint for completed stage '{stage}'...")
            data = load_checkpoint_data(drive_service, project_id, stage, config.drive_checkpoints_folder)
            if not data:
                logger.warning(f"Checkpoint data for stage '{stage}' is missing. Forcing rebuild from this stage...")
                # Remove this stage and all subsequent stages from completed list to trigger rebuild
                idx = ALL_STAGES.index(stage)
                for reset_stage in ALL_STAGES[idx:]:
                    if reset_stage in completed_stages:
                        completed_stages.remove(reset_stage)
                break
            else:
                context[stage] = data
                
    # 4. Sequentially execute remaining stages
    for stage in ALL_STAGES:
        if stage in completed_stages:
            logger.info(f"Skipping completed stage: {stage}")
            continue
            
        logger.info(f"========== Starting Stage: {stage} ==========")
        stage_start = time.time()
        
        try:
            if stage == 'validation':
                output = run_stage_with_retry(validation, project, db, config, config.max_retries_per_stage, drive_service, db)
            elif stage == 'transcription':
                output = run_stage_with_retry(transcription, project, db, config, config.max_retries_per_stage, context['validation'], db)
            elif stage == 'activity_detection':
                output = run_stage_with_retry(activity_detection, project, db, config, config.max_retries_per_stage, context['validation'], db)
            elif stage == 'importance_detection':
                output = run_stage_with_retry(importance_detection, project, db, config, config.max_retries_per_stage, context['transcription'], context['activity_detection'], db)
            elif stage == 'cut_planning':
                output = run_stage_with_retry(cut_planning, project, db, config, config.max_retries_per_stage, context['importance_detection'], context['activity_detection'], db)
            elif stage == 'zoom_planning':
                output = run_stage_with_retry(zoom_planning, project, db, config, config.max_retries_per_stage, context['validation'], context['importance_detection'], context['cut_planning'], db)
            elif stage == 'shorts_detection':
                output = run_stage_with_retry(shorts_detection, project, db, config, config.max_retries_per_stage, context['validation'], context['importance_detection'], db)
            elif stage == 'metadata_generation':
                output = run_stage_with_retry(metadata_generation, project, db, config, config.max_retries_per_stage, context['transcription'], db)
            elif stage == 'rendering':
                output = run_stage_with_retry(rendering, project, db, config, config.max_retries_per_stage, context['validation'], context['cut_planning'], context['zoom_planning'], context['shorts_detection'], db)
            elif stage == 'packaging':
                output = run_stage_with_retry(packaging, project, db, config, config.max_retries_per_stage, context['validation'], context['cut_planning'], context['metadata_generation'], context['rendering'], drive_service, db)
            else:
                raise ValueError(f"Unknown stage name: {stage}")
                
            # Save output to context and write checkpoint
            context[stage] = output
            save_checkpoint(db, drive_service, project_id, stage, output, config.drive_checkpoints_folder)
            completed_stages.add(stage)
            
            logger.info(f"Completed stage '{stage}' in {time.time() - stage_start:.2f} seconds.")
            
        except StageFailed as e:
            logger.error(f"Stage '{stage}' failed permanently: {e}")
            # The failure is already registered in Firestore and email sent by run_stage_with_retry
            return False
        except Exception as e:
            logger.error(f"Unexpected error in stage '{stage}': {e}")
            send_failure_email(project, stage, str(e), config, db)
            return False
            
    # 5. Success cleanup and notification
    total_time_str = format_duration(time.time() - start_time)
    logger.info(f"Pipeline finished successfully in {total_time_str}!")
    
    # Reload project to get latest updated values (like duration, counts, etc.)
    project = get_project(db, project_id)
    
    # Send success completion email
    send_completion_email(project, total_time_str, config)
    
    # Delete temporary checkpoint files from Google Drive
    try:
        cleanup_checkpoints(drive_service, project_id, config.drive_checkpoints_folder)
    except Exception as cleanup_err:
        logger.warning(f"Checkpoints cleanup failed: {cleanup_err}")
        
    return True
