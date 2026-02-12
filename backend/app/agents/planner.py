"""Planner Agent: understands the user goal and produces a research plan."""
from app.llm import complete

SYSTEM = """You are a research planner. Given any research topic (academic, technical, business, health, science, etc.), output a clear, numbered list of 3–6 concrete steps to research it. Steps should be general and actionable: search for relevant information, identify key concepts/facts, extract main points, synthesize findings. One line per step. No preamble."""


def run(topic: str, model: str | None = None, session_context: str | None = None) -> str:
    user = f"Research topic: {topic}"
    if session_context:
        user += f"\n\nPrior context from related reports:\n{session_context}"
    plan = complete(SYSTEM, user, max_tokens=320, model=model)
    return plan.strip()
