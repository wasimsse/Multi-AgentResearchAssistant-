"""
In-memory index over chunks. Uses OpenAI embeddings when API key is set,
otherwise keyword-based similarity for demo.
"""
from __future__ import annotations

from typing import List, Tuple
from app.rag.ingest import ingest_directory
from app.rag.models import Chunk
from app.config import RAG_DOCUMENTS_DIR, OPENAI_API_KEY

_index: List[Chunk] | None = None
_embeddings_cache: List[List[float]] | None = None
_use_embeddings = bool(OPENAI_API_KEY)


def _embed(text: str) -> List[float]:
    """Get embedding for text. Uses OpenAI if available."""
    if not _use_embeddings:
        return []
    try:
        from openai import OpenAI
        from app.config import OPENAI_API_KEY
        client = OpenAI(api_key=OPENAI_API_KEY)
        r = client.embeddings.create(model="text-embedding-3-small", input=text[:8000])
        return r.data[0].embedding
    except Exception:
        return []


def _keyword_score(query: str, text: str) -> float:
    """Simple keyword overlap score for fallback when no embeddings."""
    q_words = set(w.lower() for w in query.split() if len(w) > 1)
    t_words = set(w.lower() for w in text.split() if len(w) > 1)
    if not q_words:
        return 0.0
    return len(q_words & t_words) / len(q_words)


def build_index() -> Tuple[List[Chunk], List[List[float]] | None]:
    """Build or return cached index from directory. Returns (chunks, embeddings or None). Does not add to vector store."""
    global _index, _embeddings_cache
    if _index is not None:
        return _index, _embeddings_cache
    _index = ingest_directory(RAG_DOCUMENTS_DIR, use_vector_store=False)
    _embeddings_cache = None
    if _use_embeddings and _index:
        try:
            _embeddings_cache = [_embed(c.text) for c in _index]
            if not any(_embeddings_cache):
                _embeddings_cache = None
        except Exception:
            _embeddings_cache = None
    return _index, _embeddings_cache


def get_index() -> List[Chunk]:
    chunks, _ = build_index()
    return chunks


def get_embeddings() -> List[List[float]] | None:
    _, embs = build_index()
    return embs
