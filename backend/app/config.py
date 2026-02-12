"""
Load configuration from environment.

OpenRouter API key: put in backend/.env as:
  OPENROUTER_API_KEY=sk-or-v1-your-key
See backend/OPENROUTER-SETUP.md for details.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# OpenRouter (takes precedence when API key is set)
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1").strip()
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini").strip()

# OpenAI (fallback for LLM; also used for embeddings in RAG)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# Use OpenRouter if key set, else OpenAI, else mock
USE_OPENROUTER = bool(OPENROUTER_API_KEY)
MOCK_LLM = not (USE_OPENROUTER or bool(OPENAI_API_KEY))

RAG_DOCUMENTS_DIR = Path(os.getenv("RAG_DOCUMENTS_DIR", "./data/documents")).resolve()
CHROMA_DB_PATH = Path(os.getenv("CHROMA_DB_PATH", "./data/chroma")).resolve()
REPORTS_DIR = Path(os.getenv("REPORTS_DIR", "./data/reports")).resolve()

# Storage
ENABLE_GOOGLE_DRIVE = os.getenv("ENABLE_GOOGLE_DRIVE", "false").lower() == "true"
GOOGLE_DRIVE_CREDENTIALS_FILE = os.getenv("GOOGLE_DRIVE_CREDENTIALS_FILE", "")
GOOGLE_DRIVE_FOLDER_ID = os.getenv("GOOGLE_DRIVE_FOLDER_ID", "")

# Email (SendGrid or Mailgun)
SENDGRID_API_KEY = os.getenv("SENDGRID_API_KEY", "").strip()
MAILGUN_API_KEY = os.getenv("MAILGUN_API_KEY", "").strip()
MAILGUN_DOMAIN = os.getenv("MAILGUN_DOMAIN", "").strip()
EMAIL_FROM = os.getenv("EMAIL_FROM", "noreply@research.local").strip()

# Memory
MEMORY_DB_PATH = Path(os.getenv("MEMORY_DB_PATH", "./data/memory.db")).resolve()

# MCP
MCP_SEARCH_URL = os.getenv("MCP_SEARCH_URL", "").strip()
MCP_FILES_URL = os.getenv("MCP_FILES_URL", "").strip()
MCP_MEMORY_URL = os.getenv("MCP_MEMORY_URL", "").strip()
