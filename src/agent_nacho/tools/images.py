import os
from typing import Annotated

import httpx
from langchain_core.tools import tool


@tool
def search_images(
    query: Annotated[str, "The search query for finding relevant images"],
    max_results: Annotated[int, "Maximum number of image results to return"] = 5,
) -> list[dict]:
    """Search for images using SerpAPI Google Images. Returns a list of {title, original, thumbnail, source, link, width, height}."""
    api_key = os.environ.get("SERPAPI_API_KEY", "")
    if not api_key:
        return [{"title": "SerpAPI key not configured", "original": "", "thumbnail": "", "source": "", "link": "", "width": 0, "height": 0}]

    max_results = max(1, min(max_results, 10))

    try:
        with httpx.Client(timeout=10.0) as client:
            response = client.get(
                "https://serpapi.com/search.json",
                params={
                    "q": query,
                    "engine": "google_images",
                    "ijn": "0",
                    "api_key": api_key,
                },
            )
            response.raise_for_status()
            data = response.json()
            results = data.get("images_results", [])[:max_results]
            return [
                {
                    "title": r.get("title", ""),
                    "original": r.get("original", ""),
                    "thumbnail": r.get("thumbnail", ""),
                    "source": r.get("source", ""),
                    "link": r.get("link", ""),
                    "width": r.get("original_width", 0),
                    "height": r.get("original_height", 0),
                }
                for r in results
            ]
    except Exception as e:
        return [{"title": "Image search error", "original": "", "thumbnail": "", "source": str(e), "link": "", "width": 0, "height": 0}]
