"""Search Agent: retrieves relevant information. Uses tools only — no LLM for retrieval."""
from app.tools.interface import search, SearchResult


def run(topic: str, local_only: bool) -> SearchResult:
    return search(topic, local_only)
