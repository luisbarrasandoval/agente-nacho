import os
from typing import Annotated

import httpx
from langchain_core.tools import tool


@tool
def search_news(
    query: Annotated[str, "The search query for recent news"],
    max_results: Annotated[int, "Maximum number of article results"] = 5,
) -> list[dict]:
    """Search for recent news articles using GNews API.
    Returns a list of articles with title, description, url, source, and published_at."""
    api_key = os.environ.get("GNEWS_API_KEY", "")
    if not api_key:
        return [{"title": "GNews API key not configured", "url": "", "description": "Set GNEWS_API_KEY in .env"}]

    max_results = max(1, min(max_results, 10))

    try:
        with httpx.Client(timeout=10.0) as client:
            response = client.get(
                "https://gnews.io/api/v4/search",
                params={
                    "q": query,
                    "lang": "es",
                    "max": max_results,
                    "apikey": api_key,
                },
            )
            response.raise_for_status()
            data = response.json()
            articles = data.get("articles", [])
            return [
                {
                    "title": a.get("title", ""),
                    "description": a.get("description", ""),
                    "url": a.get("url", ""),
                    "source": a.get("source", {}).get("name", ""),
                    "published_at": a.get("publishedAt", ""),
                }
                for a in articles
            ]
    except Exception as e:
        return [{"title": "News search error", "url": "", "description": str(e)}]
