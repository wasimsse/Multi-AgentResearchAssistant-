"""Session and short-term memory for the research pipeline."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import List, Optional

from app.config import MEMORY_DB_PATH


def _get_conn():
    MEMORY_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(MEMORY_DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def _init_db():
    with _get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS short_term_memory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic TEXT NOT NULL,
                report_summary TEXT,
                key_points TEXT,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_memory_topic ON short_term_memory(topic)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_memory_created ON short_term_memory(created_at)")


def get_recent_reports(topic: str | None = None, limit: int = 5) -> List[dict]:
    """Get recent report summaries for context. If topic given, prioritize matching topic."""
    _init_db()
    with _get_conn() as conn:
        if topic:
            rows = conn.execute(
                "SELECT topic, report_summary, key_points, created_at FROM short_term_memory "
                "WHERE topic LIKE ? ORDER BY created_at DESC LIMIT ?",
                (f"%{topic}%", limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT topic, report_summary, key_points, created_at FROM short_term_memory "
                "ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {
                "topic": r["topic"],
                "report_summary": r["report_summary"] or "",
                "key_points": r["key_points"] or "",
                "created_at": r["created_at"],
            }
            for r in rows
        ]


def add_report_memory(topic: str, report_summary: str, key_points: str) -> None:
    """Store a report in short-term memory."""
    _init_db()
    with _get_conn() as conn:
        conn.execute(
            "INSERT INTO short_term_memory (topic, report_summary, key_points, created_at) VALUES (?, ?, ?, ?)",
            (topic[:500], report_summary[:2000] if report_summary else "", key_points[:1000] if key_points else "", datetime.utcnow().isoformat()),
        )


def get_session_context(topic: str) -> str:
    """Build context string from recent memory for Planner/Writer. Empty if no prior reports."""
    recent = get_recent_reports(topic=topic, limit=3)
    if not recent:
        return ""
    parts = []
    for r in recent:
        parts.append(f"Previous report on {r['topic']}: {r['report_summary'][:300]}...")
        if r.get("key_points"):
            parts.append(f"  Key points: {r['key_points'][:200]}")
    return "\n".join(parts) if parts else ""
