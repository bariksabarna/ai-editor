import os
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Any, Optional

logger = logging.getLogger("ai_editor")

def get_secret(key: str) -> str:
    """Helper to retrieve a secret from Colab secrets or environment variables."""
    # Try Google Colab Secrets
    try:
        from google.colab import userdata
        val = userdata.get(key)
        if val:
            return val
    except Exception:
        pass
    # Fallback to environment variables
    return os.environ.get(key, "")

def send_email(to: str, subject: str, body_text: str, config: Any) -> bool:
    """Sends an email using Gmail SMTP and Gmail App Password."""
    gmail_address = getattr(config, 'gmail_address', '')
    gmail_app_password = get_secret('GMAIL_APP_PASSWORD')
    
    if not gmail_address or not gmail_app_password:
        logger.warning("SMTP email not sent: gmail_address or GMAIL_APP_PASSWORD secret is missing.")
        return False
        
    msg = MIMEMultipart()
    msg['From'] = gmail_address
    msg['To'] = to
    msg['Subject'] = subject
    
    # Convert body text newlines to HTML line breaks for standard layout
    html_body = f"<html><body><pre style='font-family: sans-serif; font-size: 14px;'>{body_text}</pre></body></html>"
    msg.attach(MIMEText(html_body, 'html'))
    
    try:
        with smtplib.SMTP('smtp.gmail.com', 587) as server:
            server.starttls()
            server.login(gmail_address, gmail_app_password)
            server.send_message(msg)
        logger.info(f"Notification email successfully sent to {to}")
        return True
    except Exception as e:
        logger.error(f"Failed to send email to {to}: {e}")
        return False

def _get_config_val(config: Any, key: str, default: str = "") -> str:
    if config is None:
        return default
    if hasattr(config, "get"):
        if key == "gmail_recipient":
            gmail = config.get("gmail", {})
            if isinstance(gmail, dict) and "recipient" in gmail:
                return gmail["recipient"]
        val = config.get(key)
        if val is not None:
            return val
    val = getattr(config, key, None)
    if val is not None:
        return val
    return default

def send_completion_email(project: Any, processing_time_str: str, config: Any) -> bool:
    """Sends a success notification email to the creator."""
    subject = f"✅ Your video is ready — {project.name}"
    
    # Format durations
    duration_str = "N/A"
    if project.edited_duration_seconds is not None:
        m, s = divmod(int(project.edited_duration_seconds), 60)
        h, m = divmod(m, 60)
        duration_str = f"{h}h {m}m {s}s" if h > 0 else f"{m}m {s}s"

    frontend_url = _get_config_val(config, "frontend_url")
    gmail_recipient = _get_config_val(config, "gmail_recipient")

    body = f"""Your AI editor has finished processing.

Project: {project.name}
Processing time: {processing_time_str}
Shorts generated: {project.shorts_count or 0}
Edited duration: {duration_str}

Review your video: {frontend_url}/review/{project.id}

The edited video, Shorts, metadata, and edit report are ready for download.
"""
    return send_email(gmail_recipient, subject, body, config)

def send_failure_email(project: Any, stage: str, error_message: str, config: Any, db: Any = None) -> bool:
    """Sends a failure/pause notification email to the creator."""
    subject = f"⚠️ Processing issue — {project.name}"
    
    # Get last checkpoint
    last_checkpoint = "None"
    if db is not None:
        try:
            from pipeline.firestore_client import get_last_checkpoint as glc
            lc = glc(db, project.id)
            if lc:
                last_checkpoint = lc
        except Exception:
            pass
            
    # Get attempt count for the current stage
    retry_count = project.retry_counts.get(stage, 0)
    
    frontend_url = _get_config_val(config, "frontend_url")
    gmail_recipient = _get_config_val(config, "gmail_recipient")

    body = f"""Your AI editor encountered an issue that requires your attention.

Project: {project.name}
Failed at stage: {stage}
After: {retry_count} retries
Error: {error_message}

Last successful checkpoint: {last_checkpoint}

To resume: Open {frontend_url} and click "Resume from Checkpoint"
To retry from scratch: Delete the project and start a new one.

If the issue persists, check your Google Drive storage and Colab quota.
"""
    return send_email(gmail_recipient, subject, body, config)

