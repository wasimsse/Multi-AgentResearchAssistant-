"""ChromaDB vector store for RAG. Persists ingested documents."""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from app.config import CHROMA_DB_PATH, OPENAI_API_KEY
from app.rag.models import Chunk


def _get_embedding(text: str) -> Optional[List[float]]:
    """Get OpenAI embedding."""
    if not OPENAI_API_KEY:
        return None
    try:
        from openai import OpenAI
        client = OpenAI(api_key=OPENAI_API_KEY)
        r = client.embeddings.create(model="text-embedding-3-small", input=text[:8000])
        return r.data[0].embedding
    except Exception:
        return None


def get_vector_store():
    """Return ChromaDB PersistentClient instance."""
    CHROMA_DB_PATH.mkdir(parents=True, exist_ok=True)
    import chromadb
    from chromadb.config import Settings
    return chromadb.PersistentClient(path=str(CHROMA_DB_PATH), settings=Settings(anonymized_telemetry=False))


_COLLECTION_NAME = "rag_documents"


def add_to_vector_store(chunks: List[Chunk]) -> int:
    """Add chunks to ChromaDB. Returns count added."""
    if not chunks:
        return 0
    client = get_vector_store()
    collection = client.get_or_create_collection(_COLLECTION_NAME, metadata={"hnsw:space": "cosine"})
    ids = [f"chunk_{i}_{hash(c.source_path) % 10**8}" for i, c in enumerate(chunks)]
    texts = [c.text for c in chunks]
    metadatas = [{"source_title": c.source_title, "source_path": c.source_path} for c in chunks]
    embeddings = None
    if OPENAI_API_KEY:
        embs = [_get_embedding(t) for t in texts]
        if all(embs):
            embeddings = embs
    if embeddings:
        collection.add(ids=ids, documents=texts, metadatas=metadatas, embeddings=embeddings)
    else:
        collection.add(ids=ids, documents=texts, metadatas=metadatas)
    return len(chunks)


def search_vector_store(query: str, top_k: int = 5) -> List[dict]:
    """Search ChromaDB. Returns list of {text, source_title, source_path}."""
    client = get_vector_store()
    try:
        collection = client.get_collection(_COLLECTION_NAME)
    except Exception:
        return []
    if collection.count() == 0:
        return []
    use_embedding = OPENAI_API_KEY
    if use_embedding:
        q_emb = _get_embedding(query)
        if q_emb:
            results = collection.query(query_embeddings=[q_emb], n_results=min(top_k, collection.count()))
        else:
            use_embedding = False
    if not use_embedding:
        results = collection.query(query_texts=[query], n_results=min(top_k, collection.count()))
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    out = []
    for i, doc in enumerate(docs):
        meta = metas[i] if i < len(metas) else {}
        out.append({"text": doc, "source_title": meta.get("source_title", ""), "source_path": meta.get("source_path", "")})
    return out


def clear_vector_store() -> int:
    """Delete and recreate collection. Returns previous count."""
    client = get_vector_store()
    try:
        collection = client.get_collection(_COLLECTION_NAME)
        count = collection.count()
        client.delete_collection(_COLLECTION_NAME)
        return count
    except Exception:
        return 0


def vector_store_count() -> int:
    """Return number of documents in vector store."""
    client = get_vector_store()
    try:
        return client.get_collection(_COLLECTION_NAME).count()
    except Exception:
        return 0
