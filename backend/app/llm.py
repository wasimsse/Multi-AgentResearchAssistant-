"""
Single shared LLM client. All agents call the LLM only through this module.
Supports: OpenRouter (when OPENROUTER_API_KEY is set), OpenAI, or mock mode.
"""
from __future__ import annotations

from app.config import MOCK_LLM, USE_OPENROUTER, OPENROUTER_API_KEY, OPENROUTER_BASE_URL, OPENROUTER_MODEL, OPENAI_API_KEY, OPENAI_MODEL

# Lazy init to avoid importing openai when in mock mode
_client = None


def _get_client():
    global _client
    if _client is not None:
        return _client
    if MOCK_LLM:
        return None
    from openai import OpenAI
    if USE_OPENROUTER:
        _client = OpenAI(
            api_key=OPENROUTER_API_KEY,
            base_url=OPENROUTER_BASE_URL,
        )
    else:
        _client = OpenAI(api_key=OPENAI_API_KEY)
    return _client


def _get_model() -> str:
    if USE_OPENROUTER:
        return OPENROUTER_MODEL or "openai/gpt-4o-mini"
    return OPENAI_MODEL


def complete(
    system_prompt: str,
    user_prompt: str,
    *,
    max_tokens: int = 1024,
    model: str | None = None,
) -> str:
    """
    Single LLM call. Used by Planner, Analyzer, and Writer.
    When model is provided, uses that model (e.g. from frontend selection).
    Otherwise uses env default.
    """
    if MOCK_LLM:
        return _mock_complete(system_prompt, user_prompt)
    client = _get_client()
    chosen_model = (model or "").strip() or _get_model()
    resp = client.chat.completions.create(
        model=chosen_model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=max_tokens,
    )
    return (resp.choices[0].message.content or "").strip()


def _mock_complete(system_prompt: str, user_prompt: str) -> str:
    """Demo-friendly mock: short, factual responses without external API."""
    lower = (system_prompt + user_prompt).lower()
    if "plan" in lower or "step" in lower:
        return """1. Search for relevant information on the topic.
2. Analyze the retrieved content for key ideas.
3. Write a concise summary report."""
    # Writer: "report writer" / "write a short summary" — check before analyst
    if "report writer" in lower or "write a short summary report" in lower:
        return """# Summary Report

## Overview
This report summarizes the research topic based on the retrieved sources.

## Key Findings
- Finding 1: Relevant point from the analysis.
- Finding 2: Additional insight from the documents.
- Finding 3: Further detail for the reader.

## Conclusion
The gathered information supports a clear understanding of the topic. *Sources are listed below.*"""
    if "analyze" in lower or "key idea" in lower or "theme" in lower:
        return """Key ideas:
- Main theme: Overview of the topic based on available sources.
- Supporting points: Several relevant findings from the retrieved documents.
- Conclusion: Summary suitable for the final report."""
    return "Mock response: no external LLM configured. Set OPENAI_API_KEY for real answers."
