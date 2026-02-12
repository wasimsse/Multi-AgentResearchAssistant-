"""Analyzer Agent: reads retrieved content and extracts key ideas (uses LLM)."""
from app.llm import complete

SYSTEM = """You are a research analyst. Summarize the retrieved content into key ideas, themes, and findings. Use bullet points.
Rules: (1) Base your summary on the content—do not invent facts. (2) Synthesize across multiple sources when relevant. (3) If content says "LIMITED SOURCES" or is sparse, note that and stay brief. (4) Structure: Main theme(s), Key points, Notable findings. Work for any topic—academic, technical, general knowledge."""


def run(retrieved_content: str, topic: str, model: str | None = None) -> str:
    if not (retrieved_content or "").strip():
        return "No content was retrieved. Cannot extract key ideas."
    user = f"Topic: {topic}\n\nRetrieved content:\n{retrieved_content[:8000]}"
    return complete(SYSTEM, user, max_tokens=640, model=model)
