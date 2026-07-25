import logging
import datetime
from typing import Optional, Dict, Any, List
from firebase_admin import firestore
from pipeline.models import Project, StyleProfile

logger = logging.getLogger("ai_editor")

STAGE_PROGRESS_MAP = {
    'validation': 5.0,
    'transcription': 20.0,
    'activity_detection': 30.0,
    'importance_detection': 45.0,
    'cut_planning': 55.0,
    'zoom_planning': 60.0,
    'shorts_detection': 70.0,
    'metadata_generation': 75.0,
    'rendering': 90.0,
    'packaging': 95.0,
    'complete': 100.0
}

def update_progress(db, project_id: str, stage: str, pct: float, message: str = '') -> None:
    """Updates the stage progress and message in Firestore."""
    logger.info(f"Project {project_id} progress updated: stage={stage}, progress={pct}%, msg='{message}'")
    db.collection('projects').document(project_id).update({
        'stage': stage,
        'progress': pct,
        'status_message': message,
        'last_heartbeat': firestore.SERVER_TIMESTAMP
    })

def update_project_status(db, project_id: str, status: str, progress: float = 0.0, current_stage: str = '', status_message: str = '') -> None:
    """Alias helper to update status, progress, current stage, and status message in Firestore."""
    logger.info(f"Project {project_id} status updated: status={status}, stage={current_stage}, progress={progress*100:.1f}%")
    payload = {
        'status': status,
        'progress': progress,
        'last_heartbeat': firestore.SERVER_TIMESTAMP
    }
    if current_stage:
        payload['current_stage'] = current_stage
        payload['stage'] = current_stage
    if status_message:
        payload['status_message'] = status_message
    db.collection('projects').document(project_id).update(payload)

def mark_stage_complete(db, project_id: str, stage: str) -> None:
    """Marks a stage as completed by appending it to checkpoint_stages and updating progress."""
    logger.info(f"Project {project_id} stage completed: {stage}")
    pct = STAGE_PROGRESS_MAP.get(stage, 0.0)
    db.collection('projects').document(project_id).update({
        'checkpoint_stages': firestore.ArrayUnion([stage]),
        'progress': pct,
        'last_heartbeat': firestore.SERVER_TIMESTAMP
    })

def mark_project_complete(db, project_id: str, output_path: str, preview_path: str, edited_duration: float, shorts_count: int) -> None:
    """Marks project status as completed and writes final outputs."""
    logger.info(f"Project {project_id} completed successfully.")
    db.collection('projects').document(project_id).update({
        'status': 'completed',
        'stage': 'complete',
        'progress': 100.0,
        'completed_at': firestore.SERVER_TIMESTAMP,
        'output_drive_path': output_path,
        'preview_drive_path': preview_path,
        'edited_duration_seconds': edited_duration,
        'shorts_count': shorts_count,
        'last_heartbeat': firestore.SERVER_TIMESTAMP
    })

def mark_project_failed(db, project_id: str, error_message: str, error_stage: str) -> None:
    """Marks project status as failed and registers the error."""
    logger.error(f"Project {project_id} failed at stage {error_stage}: {error_message}")
    db.collection('projects').document(project_id).update({
        'status': 'failed',
        'error_message': error_message,
        'error_stage': error_stage,
        'last_heartbeat': firestore.SERVER_TIMESTAMP
    })

def get_project(db, project_id: str) -> Optional[Project]:
    """Retrieves a Project object from Firestore."""
    doc = db.collection('projects').document(project_id).get()
    if not doc.exists:
        return None
    data = doc.to_dict()
    
    created_at = data.get('created_at')
    started_at = data.get('started_at')
    completed_at = data.get('completed_at')
    last_heartbeat = data.get('last_heartbeat')

    return Project(
        id=data.get('id', project_id),
        name=data.get('name', ''),
        status=data.get('status', 'pending'),
        stage=data.get('stage'),
        progress=float(data.get('progress', 0.0)),
        created_at=created_at,
        started_at=started_at,
        completed_at=completed_at,
        video_drive_paths=data.get('video_drive_paths', []),
        output_drive_path=data.get('output_drive_path'),
        preview_drive_path=data.get('preview_drive_path'),
        checkpoint_stages=data.get('checkpoint_stages', []),
        retry_counts=data.get('retry_counts', {}),
        error_message=data.get('error_message'),
        error_stage=data.get('error_stage'),
        total_duration_seconds=data.get('total_duration_seconds'),
        edited_duration_seconds=data.get('edited_duration_seconds'),
        shorts_count=data.get('shorts_count'),
        processing_host=data.get('processing_host'),
        last_heartbeat=last_heartbeat,
        status_message=data.get('status_message', '')
    )

def get_last_checkpoint(db, project_id: str) -> Optional[str]:
    """Returns the name of the last successfully completed checkpoint stage."""
    project = get_project(db, project_id)
    if project and project.checkpoint_stages:
        return project.checkpoint_stages[-1]
    return None

def update_retry_count(db, project_id: str, stage: str, attempt: int) -> None:
    """Updates the retry count for a given stage in Firestore."""
    db.collection('projects').document(project_id).update({
        f'retry_counts.{stage}': attempt,
        'last_heartbeat': firestore.SERVER_TIMESTAMP
    })

def reset_retry_count(db, project_id: str, stage: str) -> None:
    """Resets the retry count for a given stage back to 0 on success."""
    db.collection('projects').document(project_id).update({
        f'retry_counts.{stage}': 0,
        'last_heartbeat': firestore.SERVER_TIMESTAMP
    })

def save_feedback(db, project_id: str, rating: int, text: str) -> None:
    """Saves creator feedback for a project in Firestore."""
    logger.info(f"Saving feedback for project {project_id}")
    db.collection('feedback').document(project_id).set({
        'project_id': project_id,
        'rating': rating,
        'text': text,
        'submitted_at': firestore.SERVER_TIMESTAMP,
        'parsed_keywords': [],
        'adjustments_applied': False,
        'adjustments_summary': ""
    })

def update_style_profile(db, profile: StyleProfile) -> None:
    """Updates the style profile in Firestore and logs changes to history."""
    logger.info("Updating style profile in Firestore")
    db.collection('style_profile').document('current').set(profile.to_dict())

def get_style_profile(db) -> StyleProfile:
    """Retrieves the style profile from Firestore, or returns the system default."""
    doc = db.collection('style_profile').document('current').get()
    if doc.exists:
        data = doc.to_dict()
        return StyleProfile(
            version=data.get('version', 1),
            last_updated=data.get('last_updated'),
            feedback_weight=data.get('feedback_weight', 0.0),
            reference_weight=data.get('reference_weight', 1.0),
            projects_processed=data.get('projects_processed', 0),
            long_form=data.get('long_form', {}),
            shorts=data.get('shorts', {}),
            titles=data.get('titles', {}),
            descriptions=data.get('descriptions', {}),
            hashtags=data.get('hashtags', {})
        )
    else:
        logger.info("Style profile not found. Creating default style profile.")
        default_profile = StyleProfile(
            version=1,
            last_updated=firestore.SERVER_TIMESTAMP,
            feedback_weight=0.0,
            reference_weight=1.0,
            projects_processed=0,
            long_form={
                "min_silence_remove_seconds": 2.0,
                "min_idle_remove_seconds": 3.0,
                "importance_keep_threshold": 0.3,
                "preserve_uncertain_content": True,
                "preferred_avg_segment_duration_s": 8.5,
                "max_consecutive_cuts": 5,
                "preserve_mistakes_and_lessons": True,
                "preserve_natural_thinking_pauses": True,
                "educational_density_preference": "high",
                "zoom_frequency_target": "medium",
                "zoom_min_duration_s": 2.0,
                "zoom_max_duration_s": 8.0,
                "zoom_trigger_phrases": [
                    "look at this", "notice that", "here", "right here",
                    "focus on", "this line", "this code", "watch this",
                    "important", "key thing", "pay attention"
                ],
                "speed_multipliers": {
                    "loading": 6.0,
                    "repetitive": 3.0,
                    "idle": 4.0,
                    "slow_typing": 1.5
                },
                "audio_normalize": True
            },
            shorts={
                "min_duration_seconds": 30,
                "max_duration_seconds": 90,
                "quality_threshold": 0.65,
                "prefer_content_types": ["concept_explanation", "practical_demonstration", "aha_moment"],
                "avoid_content_types": ["long_setup", "repetitive_scrolling"],
                "crop_strategy": "activity_centroid",
                "max_per_video": 10,
                "title_style": "direct"
            },
            titles={
                "style": "educational",
                "avoid_clickbait": True,
                "max_length": 70,
                "include_keywords": True,
                "preferred_formats": ["How I ...", "Building ...", "I learned ..."],
                "avoid_phrases": ["You won't believe", "SHOCKING", "INSANE"]
            },
            descriptions={
                "length": "medium",
                "include_chapters": True,
                "include_links_placeholder": True,
                "tone": "conversational_educational",
                "include_what_you_learn": True
            },
            hashtags={
                "count": 15,
                "preferred_categories": ["programming", "AI", "learning", "project_build"],
                "include_niche_tags": True,
                "include_broad_tags": True
            }
        )
        db.collection('style_profile').document('current').set(default_profile.to_dict())
        return default_profile

def update_heartbeat(db, project_id: str) -> None:
    """Updates the project's heartbeat in Firestore."""
    db.collection('projects').document(project_id).update({
        'last_heartbeat': firestore.SERVER_TIMESTAMP
    })
