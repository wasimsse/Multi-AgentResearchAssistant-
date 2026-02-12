"""
LangGraph-based research workflow. Planner → Search → Analyzer → Writer.
Uses StateGraph for orchestration; yields SSE events for the frontend.
"""
from __future__ import annotations

from typing import Generator, List, TypedDict

from langgraph.graph import StateGraph, START, END

from app.agents.planner import run as planner_run
from app.agents.search_agent import run as search_run
from app.agents.analyzer import run as analyzer_run
from app.agents.writer import run as writer_run
from app.tools.interface import Source
from app.storage import save_report
from app.email_notify import notify_report_ready
from app.memory import get_session_context, add_report_memory


class ResearchState(TypedDict, total=False):
    topic: str
    local_only: bool
    model: str | None
    notify_email: str | None
    session_context: str
    plan: str
    retrieved_content: str
    sources: list
    analysis: str
    report: str
    timeline: list


def _planner_node(state: ResearchState) -> dict:
    plan = planner_run(
        state["topic"],
        model=state.get("model"),
        session_context=state.get("session_context") or None,
    )
    step = {
        "agent": "Planner",
        "message": "Plan created.",
        "detail": plan,
        "tools": ["LLM"],
        "handoff": "→ Search: retrieve information",
    }
    timeline = list(state.get("timeline", []))
    timeline.append(step)
    return {"plan": plan, "timeline": timeline}


def _search_node(state: ResearchState) -> dict:
    result = search_run(state["topic"], state["local_only"])
    sources = [{"title": s.title, "snippet": s.snippet, "link": s.link} for s in result.sources]
    step = {
        "agent": "Search",
        "message": f"Found {len(sources)} source(s).",
        "detail": result.content[:500] + ("..." if len(result.content) > 500 else ""),
        "tools": ["RAG"] if state["local_only"] else ["Wikipedia", "DuckDuckGo"],
        "handoff": "→ Analyzer: extract key ideas",
    }
    timeline = list(state.get("timeline", []))
    timeline.append(step)
    return {
        "retrieved_content": result.content,
        "sources": sources,
        "timeline": timeline,
    }


def _analyzer_node(state: ResearchState) -> dict:
    content = state.get("retrieved_content", "")
    if not (content or "").strip() or content.startswith("No local documents"):
        analysis = "No content retrieved."
    else:
        analysis = analyzer_run(
            content,
            state["topic"],
            model=state.get("model"),
        )
    step = {
        "agent": "Analyzer",
        "message": "Analysis complete.",
        "detail": analysis[:400] + ("..." if len(analysis) > 400 else ""),
        "tools": ["LLM"],
        "handoff": "→ Writer: produce report",
    }
    timeline = list(state.get("timeline", []))
    timeline.append(step)
    return {"analysis": analysis, "timeline": timeline}


def _writer_node(state: ResearchState) -> dict:
    analysis = state.get("analysis", "")
    if not (analysis or "").strip() or analysis == "No content retrieved.":
        report = f"# Report: {state['topic']}\n\nNo relevant information was found. Try adding documents or disabling \"Local docs only\".\n\n*Sources: none.*"
    else:
        report = writer_run(
            analysis,
            state["topic"],
            model=state.get("model"),
            session_context=state.get("session_context") or None,
        )
    step = {
        "agent": "Writer",
        "message": "Report ready.",
        "detail": None,
        "tools": ["LLM"],
        "handoff": "→ Complete",
    }
    timeline = list(state.get("timeline", []))
    timeline.append(step)
    return {"report": report, "timeline": timeline}


# Build the LangGraph workflow
_builder = StateGraph(ResearchState)
_builder.add_node("planner", _planner_node)
_builder.add_node("search", _search_node)
_builder.add_node("analyzer", _analyzer_node)
_builder.add_node("writer", _writer_node)
_builder.add_edge(START, "planner")
_builder.add_edge("planner", "search")
_builder.add_edge("search", "analyzer")
_builder.add_edge("analyzer", "writer")
_builder.add_edge("writer", END)
_research_graph = _builder.compile()


_BAD_SOURCE_PATTERNS = (
    "example.com", "example.org", "example.net", "placeholder",
    "localhost", "127.0.0.1", "test.com", "dummy.com", "fake",
)


def _is_real_source(s: dict) -> bool:
    title = (s.get("title") or "").strip()
    if not title or title.startswith("(No external"):
        return False
    link = s.get("link") or ""
    if link:
        lower = link.lower()
        if not (lower.startswith("http://") or lower.startswith("https://")):
            return False
        for bad in _BAD_SOURCE_PATTERNS:
            if bad in lower:
                return False
    return True


def _sources_to_dict(sources: list) -> List[dict]:
    return [s for s in sources if _is_real_source(s)]


def run_workflow(
    topic: str, local_only: bool, model: str | None = None, notify_email: str | None = None
) -> Generator[dict, None, None]:
    """
    Execute the LangGraph workflow. Yields SSE events for the frontend.
    """
    session_context = get_session_context(topic)

    initial_state: ResearchState = {
        "topic": topic,
        "local_only": local_only,
        "model": model,
        "notify_email": notify_email,
        "session_context": session_context,
        "timeline": [],
    }

    # Emit "planning" step
    yield {"type": "timeline", "step": {"agent": "Planner", "message": "Planning research steps...", "detail": None, "tools": ["LLM"], "handoff": "Assigns to Search: retrieve information"}}

    # Stream graph execution; collect final state from last chunk
    final: ResearchState = initial_state
    for chunk in _research_graph.stream(initial_state, stream_mode="updates"):
        for node_name, update in chunk.items():
            # Merge update into final state
            final = {**final, **update}
            timeline = update.get("timeline", [])
            if timeline:
                step = timeline[-1]
                yield {"type": "timeline", "step": step}
            # Emit "in progress" for next node
            if node_name == "planner":
                yield {"type": "timeline", "step": {"agent": "Search", "message": "Searching for information...", "detail": None, "tools": ["RAG"] if local_only else ["Wikipedia", "DuckDuckGo"], "handoff": "Assigns to Analyzer: extract key ideas"}}
            elif node_name == "search":
                yield {"type": "timeline", "step": {"agent": "Analyzer", "message": "Analyzing content...", "detail": None, "tools": ["LLM"], "handoff": "Assigns to Writer: produce report"}}
            elif node_name == "analyzer":
                yield {"type": "timeline", "step": {"agent": "Writer", "message": "Writing report...", "detail": None, "tools": ["LLM"], "handoff": "→ Complete"}}

    # final has the last state
    report = final.get("report", "")
    timeline = final.get("timeline", [])
    sources_raw = final.get("sources", [])

    # Save, memory, email
    saved = save_report(topic, report, metadata={"sources": _sources_to_dict(sources_raw)})
    local_path = saved.get("localPath")
    add_report_memory(topic, report[:500], final.get("analysis", "")[:300] if final.get("analysis") else "")

    email_sent = False
    if notify_email:
        email_sent = notify_report_ready(notify_email, topic, report, local_path)

    tools_used = list(dict.fromkeys(t for step in timeline for t in step.get("tools") or []))
    yield {
        "type": "done",
        "report": report,
        "sources": _sources_to_dict(sources_raw),
        "timeline": timeline,
        "toolsUsed": tools_used,
        "savedPath": local_path,
        "emailSent": email_sent,
    }
