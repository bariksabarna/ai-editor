import os
import json
import time
import logging
from typing import List, Dict, Any, Optional
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload
import google.auth

logger = logging.getLogger("ai_editor")

def get_drive_service():
    """Initializes and returns a Google Drive API service client."""
    credentials, project = google.auth.default()
    service = build('drive', 'v3', credentials=credentials)
    return service

def drive_retry(max_attempts: int = 5, backoff_factor: float = 2.0):
    """Decorator to retry a Drive API call with exponential backoff."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            attempt = 1
            delay = 1.0
            while attempt <= max_attempts:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    logger.warning(f"Drive API call {func.__name__} failed (attempt {attempt}/{max_attempts}): {e}")
                    if attempt == max_attempts:
                        logger.error(f"Drive API call {func.__name__} failed permanently.")
                        raise
                    time.sleep(delay)
                    delay *= backoff_factor
                    attempt += 1
        return wrapper
    return decorator

@drive_retry(max_attempts=5)
def upload_file(service, local_path: str, filename_or_folder: str, parent_folder_id: str = None) -> str:
    """Uploads a file to Google Drive and returns the file ID.
    
    Supports two call signatures:
      upload_file(service, local_path, folder_id)              # uses basename as filename
      upload_file(service, local_path, custom_filename, folder_id)  # uses custom filename
    """
    # Handle both 3-arg and 4-arg call patterns
    if parent_folder_id is None:
        # 3-arg call: upload_file(service, local_path, folder_id)
        folder_id = filename_or_folder
        display_name = os.path.basename(local_path)
    else:
        # 4-arg call: upload_file(service, local_path, custom_filename, folder_id)
        folder_id = parent_folder_id
        display_name = filename_or_folder

    logger.info(f"Uploading {local_path} as '{display_name}' to Drive folder {folder_id}")
    file_metadata = {
        'name': display_name,
        'parents': [folder_id]
    }
    media = MediaFileUpload(local_path, resumable=True)
    file = service.files().create(
        body=file_metadata,
        media_body=media,
        fields='id'
    ).execute()
    file_id = file.get('id')
    logger.info(f"Upload complete. File ID: {file_id}")
    return file_id

@drive_retry(max_attempts=5)
def download_file(service, file_id: str, local_path: str) -> None:
    """Downloads a file from Google Drive to a local path."""
    logger.info(f"Downloading file ID {file_id} to {local_path}")
    request = service.files().get_media(fileId=file_id)
    os.makedirs(os.path.dirname(local_path), exist_ok=True)
    with open(local_path, 'wb') as f:
        downloader = MediaIoBaseDownload(f, request)
        done = False
        while not done:
            status, done = downloader.next_chunk()
    logger.info(f"Download complete.")

@drive_retry(max_attempts=5)
def delete_file(service, file_id: str) -> None:
    """Deletes a file from Google Drive."""
    logger.info(f"Deleting file ID {file_id} from Drive")
    try:
        service.files().delete(fileId=file_id).execute()
        logger.info("Deletion complete.")
    except Exception as e:
        logger.warning(f"Failed to delete file ID {file_id}: {e}")

@drive_retry(max_attempts=5)
def list_folder(service, folder_id: str) -> List[Dict[str, str]]:
    """Lists all files in a Google Drive folder."""
    logger.info(f"Listing contents of folder ID {folder_id}")
    query = f"'{folder_id}' in parents and trashed = false"
    results = service.files().list(
        q=query,
        fields="files(id, name)",
        pageSize=100
    ).execute()
    files = results.get('files', [])
    return [{'id': f['id'], 'name': f['name']} for f in files]

@drive_retry(max_attempts=5)
def get_free_space(service) -> float:
    """Returns available free Google Drive space in GB."""
    logger.info("Retrieving Drive storage info")
    about = service.about().get(fields="storageQuota").execute()
    quota = about.get('storageQuota', {})
    limit = int(quota.get('limit', 0))
    usage = int(quota.get('usage', 0))
    free_bytes = limit - usage
    free_gb = free_bytes / (1024 ** 3)
    logger.info(f"Drive limit: {limit/(1024**3):.2f} GB, usage: {usage/(1024**3):.2f} GB, free: {free_gb:.2f} GB")
    return free_gb

@drive_retry(max_attempts=5)
def file_exists(service, folder_id: str, filename: str) -> Optional[str]:
    """Checks if a file exists in a Drive folder, returns file ID if exists."""
    query = f"'{folder_id}' in parents and name = '{filename}' and trashed = false"
    results = service.files().list(
        q=query,
        fields="files(id, name)",
        pageSize=1
    ).execute()
    files = results.get('files', [])
    if files:
        return files[0]['id']
    return None

@drive_retry(max_attempts=5)
def upload_json(service, data: Dict[str, Any], filename: str, folder_id: str) -> str:
    """Uploads a dictionary as a JSON file to Google Drive."""
    temp_path = f"/tmp/{filename}"
    with open(temp_path, 'w') as f:
        json.dump(data, f, indent=2)
    try:
        # If file already exists, overwrite it by deleting first
        existing_id = file_exists(service, folder_id, filename)
        if existing_id:
            delete_file(service, existing_id)
        
        file_id = upload_file(service, temp_path, folder_id)
        return file_id
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

@drive_retry(max_attempts=5)
def download_json(service, file_id: str) -> Dict[str, Any]:
    """Downloads a JSON file from Drive and returns the parsed dict."""
    temp_path = f"/tmp/dl_{file_id}.json"
    try:
        download_file(service, file_id, temp_path)
        with open(temp_path, 'r') as f:
            data = json.load(f)
        return data
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)
