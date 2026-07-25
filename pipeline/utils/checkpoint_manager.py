import logging
from typing import Optional, Dict, Any
from firebase_admin import firestore
from pipeline.firestore_client import STAGE_PROGRESS_MAP, get_project
from pipeline.drive import file_exists, upload_json, download_json, delete_file, list_folder

logger = logging.getLogger("ai_editor")

ALL_STAGES = [
    'validation',
    'video_analysis',
    'audio_analysis',
    'transcription',
    'ai_reasoning',
    'cut_planning',
    'zoom_planning',
    'rendering',
    'shorts_detection',
    'metadata_generation',
    'packaging'
]

REQUIRED_KEYS = {
    'transcription': ['segments', 'total_duration'],
    'cut_planning': ['decisions'],
    'zoom_planning': ['zoom_events'],
    'shorts_detection': ['shorts'],
    'metadata_generation': ['titles', 'description', 'hashtags', 'chapters']
}

def resolve_parent_folder_id(checkpoints_parent_or_config: Any) -> str:
    """Helper to extract checkpoints parent folder ID from string or config object."""
    if isinstance(checkpoints_parent_or_config, str):
        return checkpoints_parent_or_config
    if checkpoints_parent_or_config is None:
        return 'root'
        
    # If dict-like
    if hasattr(checkpoints_parent_or_config, 'get'):
        drive_folders = checkpoints_parent_or_config.get("drive_folders", {})
        if isinstance(drive_folders, dict) and "checkpoints" in drive_folders:
            return drive_folders["checkpoints"]
        for key in ['drive_checkpoints_folder', 'drive_checkpoints_folder_id']:
            val = checkpoints_parent_or_config.get(key)
            if val:
                return val

    # If object-like
    for attr in ['drive_checkpoints_folder', 'drive_checkpoints_folder_id']:
        val = getattr(checkpoints_parent_or_config, attr, None)
        if val:
            return val
    return 'root'


def get_or_create_subfolder(service, parent_folder_id: str, folder_name: str) -> str:
    """Finds a subfolder in Google Drive or creates it if it doesn't exist."""
    query = f"'{parent_folder_id}' in parents and name = '{folder_name}' and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
    results = service.files().list(q=query, fields="files(id)").execute()
    files = results.get('files', [])
    if files:
        return files[0]['id']
    
    file_metadata = {
        'name': folder_name,
        'mimeType': 'application/vnd.google-apps.folder',
        'parents': [parent_folder_id]
    }
    folder = service.files().create(body=file_metadata, fields='id').execute()
    return folder.get('id')

def determine_resume_stage(db, project_id: str) -> str:
    """Determines the next stage to run based on completed stages in Firestore."""
    project = get_project(db, project_id)
    if not project:
        return 'validation'
    
    completed = set(project.checkpoint_stages or [])
    for stage in ALL_STAGES:
        if stage not in completed:
            return stage
    return 'complete'

def validate_checkpoint(data: Dict[str, Any], stage: str) -> bool:
    """Validates that checkpoint data contains all required keys for the stage."""
    if not data:
        logger.error(f"Checkpoint data is empty for stage: {stage}")
        return False
    required = REQUIRED_KEYS.get(stage, [])
    for key in required:
        if key not in data or data[key] is None:
            logger.error(f"Checkpoint {stage} validation failed: missing key '{key}'")
            return False
    logger.info(f"Checkpoint validation passed for stage: {stage}")
    return True

def save_checkpoint(db, drive_service, project_id: str, stage: str, stage_output: Dict[str, Any], checkpoints_parent_or_config: Any) -> None:
    """Saves stage output to Drive as JSON first, then updates completed stage in Firestore."""
    logger.info(f"Saving checkpoint for stage '{stage}'...")
    parent_folder_id = resolve_parent_folder_id(checkpoints_parent_or_config)
    
    project_folder_id = get_or_create_subfolder(drive_service, parent_folder_id, f"project_{project_id}")
    
    filename = f"{stage}.json"
    upload_json(drive_service, stage_output, filename, project_folder_id)
    
    pct = STAGE_PROGRESS_MAP.get(stage, 0.0)
    db.collection('projects').document(project_id).update({
        'checkpoint_stages': firestore.ArrayUnion([stage]),
        'progress': pct,
        'last_heartbeat': firestore.SERVER_TIMESTAMP
    })
    logger.info(f"Checkpoint saved successfully for stage '{stage}' in Drive and Firestore.")

def load_checkpoint_data(drive_service, project_id: str, stage: str, checkpoints_parent_or_config: Any) -> Optional[Dict[str, Any]]:
    """Loads checkpoint data for a stage from Google Drive if it exists and is valid."""
    logger.info(f"Attempting to load checkpoint for stage '{stage}'...")
    parent_folder_id = resolve_parent_folder_id(checkpoints_parent_or_config)
    
    query = f"'{parent_folder_id}' in parents and name = 'project_{project_id}' and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
    results = drive_service.files().list(q=query, fields="files(id)").execute()
    files = results.get('files', [])
    if not files:
        logger.warning(f"No checkpoint subfolder found for project_{project_id}.")
        return None
    
    project_folder_id = files[0]['id']
    filename = f"{stage}.json"
    file_id = file_exists(drive_service, project_folder_id, filename)
    
    if not file_id:
        logger.warning(f"No checkpoint file found for stage: {stage}")
        return None
    
    try:
        data = download_json(drive_service, file_id)
        if validate_checkpoint(data, stage):
            return data
        else:
            logger.warning(f"Invalid checkpoint data for stage '{stage}' — ignoring.")
            return None
    except Exception as e:
        logger.error(f"Error loading checkpoint for stage '{stage}': {e}")
        return None

# Function alias for orchestrator
load_checkpoint = load_checkpoint_data

def cleanup_checkpoints(drive_service, project_id: str, checkpoints_parent_or_config: Any) -> None:
    """Deletes the project checkpoint directory from Google Drive."""
    logger.info(f"Cleaning up checkpoints for project {project_id}")
    parent_folder_id = resolve_parent_folder_id(checkpoints_parent_or_config)
    query = f"'{parent_folder_id}' in parents and name = 'project_{project_id}' and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
    results = drive_service.files().list(q=query, fields="files(id)").execute()
    files = results.get('files', [])
    if files:
        folder_id = files[0]['id']
        inner_files = list_folder(drive_service, folder_id)
        for f in inner_files:
            delete_file(drive_service, f['id'])
        delete_file(drive_service, folder_id)
        logger.info(f"Successfully deleted checkpoint folder for project {project_id}")
    else:
        logger.info(f"No checkpoint folder found to delete for project {project_id}")
