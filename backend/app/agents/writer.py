"""Writer Agent: produces a research summary report in markdown (uses LLM)."""
from app.llm import complete

SYSTEM = """You are a research report writer. Write a clear, structured report based on the analyzed content. Suitable for any topic.
Rules: (1) Ground the report in the analysis—do not invent unsupported facts. (2) Synthesize findings across sources when appropriate. (3) If content was limited, say so in the conclusion. (4) Be informative and useful for a general reader.
Structure:
- ## Overview
- ## Key Findings
- ## Conclusion
- *Sources listed below.*
250–400 words."""


def run(analysis: str, topic: str, model: str | None = None, session_context: str | None = None) -> str:
    user = f"Topic: {topic}\n\nKey ideas from analysis:\n{analysis}"
    if session_context:
        user += f"\n\nPrior context (use to add continuity if relevant):\n{session_context}"
    return complete(SYSTEM, user, max_tokens=800, model=model)
