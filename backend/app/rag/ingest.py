"""Ingest local text documents: read from folder, chunk, and optionally embed."""
from __future__ import annotations

from pathlib import Path
from typing import List

from app.config import RAG_DOCUMENTS_DIR
from app.rag.models import Chunk
from app.rag.parsers import parse_file
from app.rag.vector_store import add_to_vector_store


def get_documents_dir() -> Path:
    return RAG_DOCUMENTS_DIR


def list_document_files(dir_path: Path) -> List[Path]:
    """List PDF, DOCX, and TXT files."""
    if not dir_path.exists():
        return []
    exts = {".pdf", ".docx", ".txt"}
    return [p for p in dir_path.rglob("*") if p.suffix.lower() in exts and p.is_file()]


def list_txt_files(dir_path: Path) -> List[Path]:
    if not dir_path.exists():
        return []
    return list(dir_path.glob("**/*.txt"))


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    """Split text into overlapping chunks (by character count)."""
    if not text.strip():
        return []
    chunks = []
    start = 0
    text = text.replace("\r", "")
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        if chunk.strip():
            chunks.append(chunk.strip())
        start = end - overlap
    return chunks


def _file_to_chunks(fp: Path, raw: str, source_path: str) -> List[Chunk]:
    title = fp.stem
    return [Chunk(text=p, source_title=title, source_path=source_path) for p in chunk_text(raw)]


def ingest_directory(dir_path: Path | None = None, use_vector_store: bool = False) -> List[Chunk]:
    """Read PDF/DOCX/TXT from directory and return chunked content. Set use_vector_store=True to sync dir to vector store."""
    base = dir_path or get_documents_dir()
    base.mkdir(parents=True, exist_ok=True)
    files = list_document_files(base)
    all_chunks: List[Chunk] = []
    for fp in files:
        try:
            raw, _ = parse_file(fp)
            chunks = _file_to_chunks(fp, raw, str(fp))
            all_chunks.extend(chunks)
        except Exception:
            continue
    if use_vector_store and all_chunks:
        add_to_vector_store(all_chunks)
    return all_chunks


def ingest_upload(filename: str, content: bytes) -> List[Chunk]:
    """Parse uploaded file and add to vector store. Returns chunks."""
    fp = Path(filename)
    raw, _ = parse_file(fp, content)
    chunks = _file_to_chunks(fp, raw, f"upload:{filename}")
    if chunks:
        add_to_vector_store(chunks)
    return chunks
