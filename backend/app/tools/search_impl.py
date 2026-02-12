"""Search implementation: RAG when local_only=True, web/Wikipedia search otherwise. MCP when configured."""
import json
import urllib.parse
import urllib.request
from app.tools.interface import SearchResult, Source
from app.rag.retrieve import retrieve
from app.mcp_adapter import mcp_search, use_mcp_search


def run_search(query: str, local_only: bool, top_k: int = 5) -> SearchResult:
    # MCP Search takes precedence when configured
    if use_mcp_search():
        mcp_result = mcp_search(query, top_k)
        if mcp_result and mcp_result.get("content"):
            sources = [
                Source(title=s.get("title", ""), snippet=s.get("snippet", "")[:350], link=s.get("link"))
                for s in mcp_result.get("sources", [])
            ]
            return SearchResult(content=mcp_result["content"], sources=sources)
    if local_only:
        return retrieve(query, top_k=top_k)
    # Combine Wikipedia + DuckDuckGo for broader, general-purpose coverage
    wiki = _wikipedia_search(query, max_results=min(3, top_k))
    ddg = _duckduckgo_search(query, max_results=min(3, top_k))
    return _merge_search_results(query, wiki, ddg, top_k)


def _wikipedia_search(query: str, max_results: int = 5) -> SearchResult | None:
    """Fetch real content from Wikipedia. Returns None on failure."""
    try:
        req = urllib.request.Request(
            "https://en.wikipedia.org/w/api.php?"
            + urllib.parse.urlencode({
                "action": "query",
                "list": "search",
                "srsearch": query,
                "format": "json",
                "srlimit": max_results,
            }),
            headers={"User-Agent": "AgenticResearchAssistant/1.0"},
        )
        with urllib.request.urlopen(req, timeout=12) as r:
            data = json.loads(r.read().decode())
        pages = data.get("query", {}).get("search", [])
        if not pages:
            return None

        titles = [p["title"] for p in pages[:max_results]]
        titles_param = "|".join(titles)
        req2 = urllib.request.Request(
            "https://en.wikipedia.org/w/api.php?"
            + urllib.parse.urlencode({
                "action": "query",
                "prop": "extracts",
                "exintro": "1",
                "explaintext": "1",
                "titles": titles_param,
                "format": "json",
            }),
            headers={"User-Agent": "AgenticResearchAssistant/1.0"},
        )
        with urllib.request.urlopen(req2, timeout=15) as r:
            data2 = json.loads(r.read().decode())
        page_data = data2.get("query", {}).get("pages", {})

        content_parts = []
        sources = []
        for pid, p in page_data.items():
            title = p.get("title", "")
            extract = (p.get("extract") or "").strip()
            if not extract:
                continue
            url = f"https://en.wikipedia.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}"
            content_parts.append(f"[{title}]\n{extract}")
            sources.append(
                Source(title=title, snippet=extract[:350] + ("..." if len(extract) > 350 else ""), link=url)
            )

        if not content_parts:
            return None
        return SearchResult(content="\n\n---\n\n".join(content_parts), sources=sources)
    except Exception:
        return None


def _is_valid_url(url: str | None) -> bool:
    """Reject placeholder or invalid URLs."""
    if not url or not url.strip():
        return False
    lower = url.lower().strip()
    if not (lower.startswith("http://") or lower.startswith("https://")):
        return False
    for bad in ("example.com", "example.org", "example.net", "localhost", "placeholder"):
        if bad in lower:
            return False
    return True


def _duckduckgo_search(query: str, max_results: int = 5) -> SearchResult | None:
    """DuckDuckGo search. Only includes results with real URLs."""
    try:
        from duckduckgo_search import DDGS

        ddgs = DDGS()
        results = list(ddgs.text(query, max_results=max_results))
        if not results:
            return None

        content_parts = []
        sources = []
        for r in results:
            title = (r.get("title") or "").strip()
            body = (r.get("body") or "").strip()
            href = r.get("href") or r.get("link")
            if not title or not body:
                continue
            if not _is_valid_url(href):
                continue
            content_parts.append(f"[{title}]\n{body}")
            sources.append(
                Source(title=title, snippet=body[:300] + ("..." if len(body) > 300 else ""), link=href)
            )
        if not sources:
            return None
        return SearchResult(content="\n\n---\n\n".join(content_parts), sources=sources)
    except Exception:
        return None


def _merge_search_results(query: str, wiki: SearchResult | None, ddg: SearchResult | None, top_k: int) -> SearchResult:
    """Merge Wikipedia and DuckDuckGo for general-purpose coverage across topics."""
    all_sources = []
    content_parts = []
    seen_titles = set()

    for result in (wiki, ddg):
        if not result or not result.sources:
            continue
        for s in result.sources:
            key = (s.title or "").lower()[:60]
            if key in seen_titles:
                continue
            seen_titles.add(key)
            all_sources.append(s)
        if result.content:
            content_parts.append(result.content)

    if not all_sources:
        return _mock_web_search(query)

    content = "\n\n---\n\n".join(content_parts)[:12000]
    return SearchResult(content=content, sources=all_sources[:top_k])


def _mock_web_search(query: str) -> SearchResult:
    """Last resort when Wikipedia and DuckDuckGo fail. Returns no fake sources."""
    content = (
        f"[LIMITED SOURCES] No external search results were available for '{query}'. "
        "For better reports: enable 'Local documents only' and add .txt files to backend/data/documents/, "
        "or check network access to Wikipedia.\n\n"
        f"Topic {query}: limited information retrieved."
    )
    return SearchResult(content=content, sources=[])
