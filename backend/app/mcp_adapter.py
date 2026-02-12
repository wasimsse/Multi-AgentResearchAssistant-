"""MCP adapter: call MCP servers for Search, Files, Memory when configured. Fallback to built-in tools."""
from __future__ import annotations

from typing import Optional

from app.config import MCP_SEARCH_URL, MCP_FILES_URL, MCP_MEMORY_URL


def mcp_search(query: str, top_k: int = 5) -> Optional[dict]:
    """Call MCP Search server if configured. Returns None to use fallback."""
    if not MCP_SEARCH_URL:
        return None
    try:
        import httpx
        r = httpx.post(
            MCP_SEARCH_URL,
            json={"query": query, "top_k": top_k},
            timeout=15,
        )
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None


def mcp_files_list(path: str = "") -> Optional[list]:
    """Call MCP Files server if configured. Returns None to use fallback."""
    if not MCP_FILES_URL:
        return None
    try:
        import httpx
        r = httpx.post(MCP_FILES_URL, json={"action": "list", "path": path}, timeout=10)
        if r.status_code == 200:
            return r.json().get("files", [])
    except Exception:
        pass
    return None


def mcp_memory_get(key: str) -> Optional[str]:
    """Call MCP Memory server if configured. Returns None to use fallback."""
    if not MCP_MEMORY_URL:
        return None
    try:
        import httpx
        r = httpx.post(MCP_MEMORY_URL, json={"action": "get", "key": key}, timeout=5)
        if r.status_code == 200:
            data = r.json()
            return data.get("value")
    except Exception:
        pass
    return None


def mcp_memory_set(key: str, value: str) -> bool:
    """Call MCP Memory server if configured. Returns False to use fallback."""
    if not MCP_MEMORY_URL:
        return False
    try:
        import httpx
        r = httpx.post(MCP_MEMORY_URL, json={"action": "set", "key": key, "value": value}, timeout=5)
        return r.status_code == 200
    except Exception:
        return False


def use_mcp_search() -> bool:
    return bool(MCP_SEARCH_URL)


def use_mcp_files() -> bool:
    return bool(MCP_FILES_URL)


def use_mcp_memory() -> bool:
    return bool(MCP_MEMORY_URL)
