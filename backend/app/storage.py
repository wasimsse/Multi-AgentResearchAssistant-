"""Storage abstraction: local files and optional Google Drive."""
from __future__ import annotations

import json
from pathlib import Path
from datetime import datetime

from app.config import REPORTS_DIR, ENABLE_GOOGLE_DRIVE, GOOGLE_DRIVE_CREDENTIALS_FILE, GOOGLE_DRIVE_FOLDER_ID


def save_report_locally(topic: str, report: str, metadata: dict | None = None) -> Path:
    """Save report to local reports directory. Returns path."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    slug = "".join(c if c.isalnum() or c in " -_" else "_" for c in topic)[:80].strip() or "report"
    ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    fname = f"{slug}_{ts}.md"
    path = REPORTS_DIR / fname
    header = f"# Report: {topic}\n\nGenerated: {datetime.utcnow().isoformat()}Z\n\n---\n\n"
    path.write_text(header + report, encoding="utf-8")
    if metadata:
        meta_path = path.with_suffix(".meta.json")
        meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return path


def save_to_gdrive(topic: str, report: str, metadata: dict | None = None) -> str | None:
    """Upload report to Google Drive if configured. Returns file ID or None."""
    if not ENABLE_GOOGLE_DRIVE or not GOOGLE_DRIVE_CREDENTIALS_FILE or not GOOGLE_DRIVE_FOLDER_ID:
        return None
    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaInMemoryUpload
        creds = service_account.Credentials.from_service_account_file(GOOGLE_DRIVE_CREDENTIALS_FILE)
        service = build("drive", "v3", credentials=creds)
        slug = "".join(c if c.isalnum() or c in " -_" else "_" for c in topic)[:80].strip() or "report"
        ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        fname = f"{slug}_{ts}.md"
        metadata_drive = {"name": fname, "parents": [GOOGLE_DRIVE_FOLDER_ID]}
        media = MediaInMemoryUpload((f"# Report: {topic}\n\n" + report).encode("utf-8"), mimetype="text/markdown")
        f = service.files().create(body=metadata_drive, media_body=media, fields="id").execute()
        return f.get("id")
    except ImportError:
        return None
    except Exception:
        return None


def save_report(topic: str, report: str, metadata: dict | None = None) -> dict:
    """Save report locally and optionally to Google Drive. Returns {localPath, gdriveId}."""
    result = {"localPath": None, "gdriveId": None}
    try:
        path = save_report_locally(topic, report, metadata)
        result["localPath"] = str(path)
    except Exception:
        pass
    try:
        gid = save_to_gdrive(topic, report, metadata)
        result["gdriveId"] = gid
    except Exception:
        pass
    return result
