"""
Clean tool interface: search, retrieve documents, save notes.
Designed so implementations can later be replaced by MCP servers.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List


@dataclass
class Source:
    """A single source (document or web result)."""
    title: str
    snippet: str
    link: str | None = None


@dataclass
class SearchResult:
    """Result of a search or document retrieval."""
    content: str
    sources: List[Source]


def search(query: str, local_only: bool) -> SearchResult:
    """
    Search for information. If local_only=True, use RAG over local documents;
    otherwise use (mock) web search. MCP: can delegate to an MCP search server.
    """
    from app.tools.search_impl import run_search
    return run_search(query, local_only)


def retrieve_documents(query: str, top_k: int = 5) -> SearchResult:
    """
    Retrieve relevant document chunks from local RAG. MCP: can delegate to
    an MCP document retrieval server.
    """
    from app.rag.retrieve import retrieve
    return retrieve(query, top_k=top_k)


def save_notes(notes: str) -> None:
    """
    Persist notes (e.g., intermediate findings). MCP: can delegate to
    an MCP notes/files server. No-op in this demo.
    """
    pass
