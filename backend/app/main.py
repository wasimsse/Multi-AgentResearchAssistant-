"""
FastAPI backend: POST /run with streaming SSE response, POST /ingest for file uploads.
"""
import json
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from app.langgraph_workflow import run_workflow
from app.rag.ingest import ingest_directory, ingest_upload
from app.rag.vector_store import vector_store_count

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


class RunRequest(BaseModel):
    topic: str
    localOnly: bool = False
    model: str | None = None
    notifyEmail: str | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Agentic Research Assistant backend started.")
    yield
    logger.info("Shutting down.")


app = FastAPI(title="Agentic Research Assistant", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def event_generator(topic: str, local_only: bool, model: str | None, notify_email: str | None):
    """Yield SSE events from the workflow."""
    try:
        for event in run_workflow(topic, local_only, model=model, notify_email=notify_email):
            yield {"data": json.dumps(event)}
    except Exception as e:
        logger.exception("Workflow error")
        yield {"data": json.dumps({"type": "error", "message": str(e)})}


@app.post("/run")
async def run(req: RunRequest):
    """
    Start the agentic workflow. Streams SSE events: timeline steps and final done.
    """
    if not (req.topic or "").strip():
        raise HTTPException(status_code=400, detail="topic is required")
    return EventSourceResponse(
        event_generator(req.topic.strip(), req.localOnly, model=req.model, notify_email=req.notifyEmail)
    )


@app.post("/ingest")
async def ingest_file(file: UploadFile = File(...)):
    """
    Upload a PDF/DOCX/TXT file for RAG. Parses and adds to vector store.
    """
    ext = (file.filename or "").lower()
    if not any(ext.endswith(e) for e in ALLOWED_EXTENSIONS):
        raise HTTPException(status_code=400, detail=f"Allowed: {', '.join(ALLOWED_EXTENSIONS)}")
    content = await file.read()
    chunks = ingest_upload(file.filename or "upload", content)
    return {"ok": True, "chunks": len(chunks), "filename": file.filename}


@app.post("/ingest/sync")
async def ingest_sync():
    """Sync documents directory to vector store."""
    chunks = ingest_directory(use_vector_store=True)
    return {"ok": True, "synced": len(chunks), "message": f"Synced {len(chunks)} chunks from documents directory."}


@app.get("/ingest/status")
async def ingest_status():
    """Return vector store document count."""
    return {"count": vector_store_count()}


# Curated OpenRouter models for the frontend selector
LLM_MODELS = [
    {"id": "openai/gpt-4o-mini", "label": "GPT-4o mini (OpenAI)"},
    {"id": "openai/gpt-4o", "label": "GPT-4o (OpenAI)"},
    {"id": "openai/gpt-4-turbo", "label": "GPT-4 Turbo (OpenAI)"},
    {"id": "anthropic/claude-3-haiku", "label": "Claude 3 Haiku (Anthropic)"},
    {"id": "anthropic/claude-3-sonnet", "label": "Claude 3 Sonnet (Anthropic)"},
    {"id": "anthropic/claude-3-opus", "label": "Claude 3 Opus (Anthropic)"},
    {"id": "google/gemini-2.0-flash-001", "label": "Gemini 2.0 Flash (Google)"},
    {"id": "meta-llama/llama-3.1-70b-instruct", "label": "Llama 3.1 70B (Meta)"},
    {"id": "mistralai/mistral-large", "label": "Mistral Large"},
]


@app.get("/models")
async def list_models():
    """Return available LLM models for the frontend selector."""
    return {"models": LLM_MODELS}


@app.get("/")
async def root():
    """Confirm this is the Agentic Research Assistant backend."""
    return {
        "message": "Agentic Research Assistant API",
        "docs": "/docs",
        "run": "POST /run",
        "health": "GET /health",
    }


@app.get("/health")
async def health():
    return {"status": "ok"}
