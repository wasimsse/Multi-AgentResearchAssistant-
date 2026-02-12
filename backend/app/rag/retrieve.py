"""Retrieve top-k chunks for a query. Returns content + sources."""
from __future__ import annotations

from app.rag.vector_store import search_vector_store, vector_store_count
from app.rag.index import get_index, get_embeddings, _embed, _keyword_score
from app.tools.interface import SearchResult, Source


def retrieve(query: str, top_k: int = 5) -> SearchResult:
    """Retrieve relevant chunks. Prefers ChromaDB vector store; falls back to in-memory directory index."""
    # Prefer vector store when it has documents
    if vector_store_count() > 0:
        vs_results = search_vector_store(query, top_k)
        if vs_results:
            content = "\n\n---\n\n".join(r["text"] for r in vs_results)
            sources = [
                Source(title=r["source_title"], snippet=r["text"][:200] + ("..." if len(r["text"]) > 200 else ""), link=None)
                for r in vs_results
            ]
            return SearchResult(content=content, sources=sources)
    # Fallback to in-memory index from directory
    chunks = get_index()
    if not chunks:
        return SearchResult(
            content="No local documents found. Upload PDF/DOCX/TXT files or add files to the documents directory.",
            sources=[],
        )
    embs = get_embeddings()
    if embs and len(embs) == len(chunks):
        return _retrieve_embeddings(query, chunks, embs, top_k)
    return _retrieve_keywords(query, chunks, top_k)


def _retrieve_embeddings(query: str, chunks: list, chunk_embeddings: list, top_k: int) -> SearchResult:
    try:
        q_emb = _embed(query)
        if not q_emb:
            return _retrieve_keywords(query, chunks, top_k)
        scored = []
        for c, c_emb in zip(chunks, chunk_embeddings):
            if not c_emb:
                continue
            sim = _cosine_sim(q_emb, c_emb)
            scored.append((sim, c))
        scored.sort(key=lambda x: -x[0])
        top = [c for _, c in scored[:top_k]]
        return _chunks_to_result(top) if top else _retrieve_keywords(query, chunks, top_k)
    except Exception:
        return _retrieve_keywords(query, chunks, top_k)


def _cosine_sim(a: list, b: list) -> float:
    import math
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1
    nb = math.sqrt(sum(x * x for x in b)) or 1
    return dot / (na * nb)


def _retrieve_keywords(query: str, chunks: list, top_k: int) -> SearchResult:
    scored = [(_keyword_score(query, c.text), c) for c in chunks]
    scored.sort(key=lambda x: -x[0])
    top = [c for _, c in scored[:top_k]]
    if not top and chunks:
        top = chunks[:top_k]
    return _chunks_to_result(top)


def _chunks_to_result(chunks: list) -> SearchResult:
    content = "\n\n---\n\n".join(c.text for c in chunks)
    sources = [Source(title=c.source_title, snippet=c.text[:200] + ("..." if len(c.text) > 200 else ""), link=None) for c in chunks]
    return SearchResult(content=content, sources=sources)
