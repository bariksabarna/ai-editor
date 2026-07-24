# 10 — API Documentation

**Document Type:** API Documentation
**Version:** 1.0
**Note:** This system has no traditional REST API backend. The "API" is the Firestore document interface between the frontend and Colab worker, plus the Google Drive file interface. This document specifies those contracts.

---

## 1. Firestore Document API

### 1.1 Create Project (Frontend writes)

**Collection:** `projects`
**Operation:** `setDoc`

**Request Document:**
```json
{
  "id": "proj_20240115_ai-chatbot",
  "name": "Building AI Chatbot",
  "status": "pending",
  "stage": null,
  "progress": 0,
  "created_at": "SERVER_TIMESTAMP",
  "started_at": null,
  "completed_at": null,
  "video_drive_paths": [
    "1abc...driveFileId1",
    "1xyz...driveFileId2"
  ],
  "output_drive_path": null,
  "preview_drive_path": null,
  "checkpoint_stages": [],
  "retry_counts": {},
  "error_message": null,
  "error_stage": null,
  "total_duration_seconds": null,
  "edited_duration_seconds": null,
  "shorts_count": null,
  "processing_host": null,
  "last_heartbeat": null
}
```

---

### 1.2 Get Project State (Frontend reads)

**Collection:** `projects`
**Operation:** `onSnapshot` (real-time listener)

**Response Document:** (same shape as above with populated fields)
```json
{
  "id": "proj_20240115_ai-chatbot",
  "status": "processing",
  "stage": "rendering",
  "progress": 72.5,
  "checkpoint_stages": [
    "transcription",
    "activity_detection",
    "importance_detection",
    "cut_planning",
    "zoom_planning",
    "shorts_detection",
    "metadata_generation"
  ],
  "retry_counts": { "rendering": 0 },
  "last_heartbeat": "2024-01-15T14:32:00Z"
}
```

---

### 1.3 Update Progress (Colab Worker writes)

**Collection:** `projects/{projectId}`
**Operation:** `updateDoc`

```json
{
  "stage": "rendering",
  "progress": 78.3,
  "last_heartbeat": "SERVER_TIMESTAMP",
  "status_message": "Rendering segment 142 of 189"
}
```

---

### 1.4 Mark Stage Complete (Colab Worker writes)

```json
{
  "checkpoint_stages": ["ARRAY_UNION", "rendering"],
  "progress": 90,
  "stage": "packaging",
  "last_heartbeat": "SERVER_TIMESTAMP"
}
```

---

### 1.5 Mark Project Complete (Colab Worker writes)

```json
{
  "status": "completed",
  "stage": "complete",
  "progress": 100,
  "completed_at": "SERVER_TIMESTAMP",
  "output_drive_path": "1def...zipFileId",
  "preview_drive_path": "1ghi...previewFileId",
  "edited_duration_seconds": 2717,
  "shorts_count": 4
}
```

---

### 1.6 Mark Project Failed (Colab Worker writes)

```json
{
  "status": "failed",
  "error_message": "FFmpeg ran out of disk space. Free up Drive storage and retry.",
  "error_stage": "rendering",
  "retry_counts": { "rendering": 3 }
}
```

---

### 1.7 Submit Feedback (Frontend writes)

**Collection:** `feedback/{projectId}`
**Operation:** `setDoc`

```json
{
  "project_id": "proj_20240115_ai-chatbot",
  "rating": 7,
  "text": "Too many cuts in the explanation at 8:30. Short #2 was excellent.",
  "submitted_at": "SERVER_TIMESTAMP",
  "parsed_keywords": [],
  "adjustments_applied": false,
  "adjustments_summary": ""
}
```

---

### 1.8 Delete Project (Frontend writes)

**Operations:**
1. `deleteDoc('projects/{projectId}')`
2. `deleteDoc('feedback/{projectId}')`
3. Drive API: delete files in `output/project_{id}/` and `input/project_{id}/` and `checkpoints/project_{id}/`

---

## 2. Google Drive File API

All Drive operations use the Google Drive API v3.

### 2.1 Upload File to Drive

```python
from googleapiclient.http import MediaFileUpload

def upload_to_drive(service, local_path: str, drive_folder_id: str) -> str:
    """Returns Drive file ID."""
    file_metadata = {
        'name': os.path.basename(local_path),
        'parents': [drive_folder_id]
    }
    media = MediaFileUpload(local_path, resumable=True)
    file = service.files().create(
        body=file_metadata,
        media_body=media,
        fields='id'
    ).execute()
    return file['id']
```

### 2.2 Download File from Drive

```python
def download_from_drive(service, file_id: str, local_path: str) -> None:
    request = service.files().get_media(fileId=file_id)
    with open(local_path, 'wb') as f:
        downloader = MediaIoBaseDownload(f, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()
```

### 2.3 Delete File from Drive

```python
def delete_from_drive(service, file_id: str) -> None:
    service.files().delete(fileId=file_id).execute()
```

---

## 3. Groq API Interface

**Model:** `llama-3.1-70b-versatile`
**Endpoint:** `https://api.groq.com/openai/v1/chat/completions`

### 3.1 Importance Detection Request

```python
client = Groq(api_key=os.environ['GROQ_API_KEY'])

response = client.chat.completions.create(
    model="llama-3.1-70b-versatile",
    messages=[
        {"role": "system", "content": IMPORTANCE_SYSTEM_PROMPT},
        {"role": "user", "content": json.dumps(segments_batch)}
    ],
    temperature=0.1,
    max_tokens=4096
)
result = json.loads(response.choices[0].message.content)
```

### 3.2 Metadata Generation Request

```python
response = client.chat.completions.create(
    model="llama-3.1-70b-versatile",
    messages=[
        {"role": "system", "content": METADATA_SYSTEM_PROMPT},
        {"role": "user", "content": f"Transcript summary:\n{summary}\n\nStyle profile:\n{json.dumps(profile)}"}
    ],
    temperature=0.4,
    max_tokens=2048
)
```

### Error Handling

```python
from groq import RateLimitError, APIError

try:
    response = client.chat.completions.create(...)
except RateLimitError:
    # Fall back to Gemini Flash
    response = call_gemini_fallback(...)
except APIError as e:
    logger.error(f"Groq API error: {e}")
    raise StageFailed(f"LLM unavailable: {e}")
```

---

## 4. Gmail SMTP Interface

```python
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

def send_email(to: str, subject: str, body: str, config: Config) -> bool:
    msg = MIMEMultipart()
    msg['From'] = config.gmail_address
    msg['To'] = to
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'html'))
    
    try:
        with smtplib.SMTP('smtp.gmail.com', 587) as server:
            server.starttls()
            server.login(config.gmail_address, config.gmail_app_password)
            server.send_message(msg)
        return True
    except Exception as e:
        logger.error(f"Email send failed: {e}")
        return False
```

### Success Email Template

```
Subject: ✅ Your video is ready — {project_name}

Your AI editor has finished processing.

Project: {name}
Processing time: {hours}h {minutes}m
Shorts generated: {count}
Edited duration: {duration}

Review your video: {frontend_url}/review/{project_id}

The edited video, Shorts, metadata, and edit report are ready for download.
```

### Failure Email Template

```
Subject: ⚠️ Processing issue — {project_name}

Your AI editor encountered an issue that requires your attention.

Project: {name}
Failed at stage: {stage}
After: {retry_count} retries
Error: {error_message}

Last successful checkpoint: {last_checkpoint}

To resume: Open {frontend_url} and click "Resume from Checkpoint"
To retry from scratch: Delete the project and start a new one.

If the issue persists, check your Google Drive storage and Colab quota.
```

