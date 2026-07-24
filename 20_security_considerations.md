# 20 — Security Considerations

**Document Type:** Security Considerations
**Version:** 1.0
**Note:** This is a personal, single-user tool. Security requirements differ from multi-user systems. The focus is data protection and credential safety.

---

## 1. Threat Model

Given this is a personal tool with one user:

| Threat | Relevant? | Priority |
|--------|-----------|---------|
| Unauthorized access to creator's videos | Yes | High |
| API key exposure | Yes | High |
| Credential leakage in public notebook | Yes | High |
| Third-party data exfiltration | Yes | Medium |
| XSS / CSRF on frontend | Low (single user, private) | Low |
| DDoS | Not applicable | — |
| Multi-user privilege escalation | Not applicable | — |

---

## 2. Firebase Security Rules

Firestore must be restricted to the authenticated creator only.

```javascript
// firestore.rules
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    // Only the authenticated creator can read/write anything
    match /{document=**} {
      allow read, write: if request.auth != null 
        && request.auth.token.email == "creator@gmail.com";
    }
  }
}
```

Replace `"creator@gmail.com"` with the actual creator's Google email.

**Firebase Auth:** Use Google OAuth. The frontend shows a "Sign in with Google" screen. Only the creator's account gains access.

---

## 3. API Key Management

| Credential | Storage Location | Never Store In |
|-----------|-----------------|----------------|
| Groq API key | Colab Secrets (userdata) | Notebook code, Drive files |
| Gemini API key | Colab Secrets (userdata) | Notebook code, Drive files |
| Gmail App Password | Colab Secrets (userdata) | Notebook code, Drive files |
| Firebase service account key | Colab Secrets or Drive (private folder) | Public notebook, GitHub |

```python
# Correct: read from Colab Secrets
from google.colab import userdata
GROQ_KEY = userdata.get('GROQ_API_KEY')
GEMINI_KEY = userdata.get('GEMINI_API_KEY')
GMAIL_PASSWORD = userdata.get('GMAIL_APP_PASSWORD')
```

**Critical:** If the Colab notebook is ever shared or made public, secrets are NOT included (they are per-user). The notebook itself can be shared safely.

---

## 4. What Data Is Sent Externally

| Data | Sent To | Format | Contains Video? |
|------|---------|--------|----------------|
| Transcript text | Groq API | Plain text | No |
| Transcript text | Gemini API (fallback) | Plain text | No |
| Job status | Firebase Firestore | JSON | No |
| Email notification | Gmail SMTP | Plain text | No |

**Video frames and audio are never sent externally.** All video processing happens locally on Colab's machine. Only text (transcripts) is sent to LLM APIs.

---

## 5. Google Drive Access Scope

The Colab worker requests only the minimum required Drive scopes:

```python
SCOPES = [
    'https://www.googleapis.com/auth/drive.file',  # Only files created by this app
    # NOT 'https://www.googleapis.com/auth/drive' (full access)
]
```

`drive.file` scope means the app can only access files it created — not the creator's entire Drive.

---

## 6. Frontend Security

- Firebase Auth ensures only the creator can access the web app
- No sensitive data is stored in localStorage or sessionStorage
- Drive file links use time-limited access tokens, not permanent public URLs
- HTTPS enforced by Vercel (automatic)

---

## 7. Notebook Security

- Colab notebook should NOT be shared publicly if config.json contains any sensitive paths
- Before sharing the notebook for any reason, review all cells for hardcoded values
- Regularly rotate Gmail App Password (every 6 months recommended)

---

## 8. Incident Response (Personal Tool)

If API keys are compromised:
1. Immediately revoke the key in the respective console (Groq, Google Cloud)
2. Generate a new key
3. Update Colab Secrets
4. Check API usage logs for unauthorized activity

If Drive is compromised:
1. Revoke all connected app access in Google Account Security
2. Review Drive sharing settings
3. Check recent file access in Drive activity log

