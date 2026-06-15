from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from agent_nacho.repository import (
    CATEGORIES,
    create_article,
    delete_article,
    get_article,
    get_trending,
    list_articles,
)

router = APIRouter(prefix="/api/news", tags=["news"])


class ArticleCreate(BaseModel):
    title: str = ""
    content: str = ""
    summary: str = ""
    category: str = "General"
    image_url: str = ""
    author: str = "Agente Nacho"
    published_at: Optional[str] = None
    is_featured: int = 0
    sources: list[str] = Field(default_factory=list)


class ArticleResponse(BaseModel):
    id: int
    title: str
    content: str = ""
    summary: str = ""
    category: str
    image_url: str = ""
    author: str
    published_at: str
    read_time: int
    is_featured: int
    sources: list = Field(default_factory=list)
    created_at: str = ""


@router.get("")
def list_news(
    category: Optional[str] = Query(None, description="Filter by category"),
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(12, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(None, description="Search in title and content"),
):
    articles, total = list_articles(
        category=category, page=page, per_page=per_page, search=search
    )
    total_pages = max(1, (total + per_page - 1) // per_page)
    return {
        "articles": articles,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": total_pages,
    }


@router.get("/trending")
def trending_news(limit: int = Query(5, ge=1, le=50)):
    return get_trending(limit=limit)


@router.get("/{article_id}")
def get_single_article(article_id: int):
    article = get_article(article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    return article


@router.post("", status_code=201)
def create_new_article(data: ArticleCreate):
    if data.category not in CATEGORIES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid category '{data.category}'. Must be one of: {', '.join(CATEGORIES)}",
        )
    payload = data.model_dump()
    # Auto-compute read_time: len(content) // 1000 chars per minute
    if data.content:
        payload["read_time"] = max(1, len(data.content) // 1000)
    article = create_article(payload)
    return article


@router.delete("/{article_id}", status_code=204)
def delete_single_article(article_id: int):
    deleted = delete_article(article_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Article not found")
    return None
