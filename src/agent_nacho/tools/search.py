# src/agent_nacho/tools/search.py
from typing import Annotated

from ddgs import DDGS
from langchain_core.tools import tool


@tool
def search_web(
    query: Annotated[str, "The search query to look up on DuckDuckGo"],
    max_results: Annotated[int, "Maximum number of results to return"] = 5,
) -> list[dict]:
    """Search the web using DuckDuckGo. Returns a list of results with title, url, and snippet."""
    if not query.strip():
        return [{"title": "Invalid query", "url": "", "snippet": "Query must not be empty."}]
    max_results = max(1, min(max_results, 20))
    results = []
    try:
        with DDGS(timeout=10) as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                results.append({
                    "title": r.get("title", ""),
                    "url": r.get("href", ""),
                    "snippet": r.get("body", ""),
                })
    except Exception as e:
        return [{"title": "Search error", "url": "", "snippet": str(e)}]
    return results if results else [{"title": "No results", "url": "", "snippet": "No results found."}]
