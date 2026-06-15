import json
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

from agent_nacho.repository import (
    CATEGORIES,
    create_article,
    delete_article,
    get_article,
    get_trending,
    init_db,
    list_articles,
)


@pytest.fixture(autouse=True)
def temp_db():
    """Redirect DB_PATH to a temporary file for each test."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        temp_path = Path(f.name)
    with tempfile.TemporaryDirectory() as temp_dir:
        # Patch DB_DIR so the database goes in the temp directory
        with patch("agent_nacho.repository.DB_DIR", Path(temp_dir)):
            with patch("agent_nacho.repository.DB_PATH", Path(temp_dir) / "test.db"):
                init_db()
                yield
    # Cleanup the temp db file
    if temp_path.exists():
        temp_path.unlink()


def test_init_db_creates_table():
    """Verify init_db creates the articles table."""
    from agent_nacho.repository import get_db
    conn = get_db()
    tables = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='articles'"
    ).fetchall()
    conn.close()
    assert len(tables) == 1
    assert tables[0]["name"] == "articles"


def test_create_and_get_article():
    """Create an article and retrieve it by ID."""
    article = create_article({
        "title": "Test Article",
        "content": "# Hello World\n\nThis is test content.",
        "summary": "A test summary",
        "category": "Tecnología",
    })
    assert article["id"] is not None
    assert article["title"] == "Test Article"
    assert article["category"] == "Tecnología"
    assert article["author"] == "Agente Nacho"

    fetched = get_article(article["id"])
    assert fetched is not None
    assert fetched["id"] == article["id"]
    assert fetched["title"] == "Test Article"
    assert fetched["content"] == "# Hello World\n\nThis is test content."
    assert fetched["sources"] == []


def test_get_article_not_found():
    """Getting a non-existent article returns None."""
    article = get_article(99999)
    assert article is None


def test_list_articles_empty():
    """Listing articles when none exist returns empty list."""
    articles, total = list_articles()
    assert articles == []
    assert total == 0


def test_list_articles_with_data():
    """Create multiple articles and verify list returns them."""
    for i in range(5):
        create_article({
            "title": f"Article {i}",
            "content": f"Content {i}",
            "category": "General",
        })
    articles, total = list_articles()
    assert total == 5
    assert len(articles) == 5


def test_list_articles_category_filter():
    """Filter articles by category."""
    create_article({"title": "Política One", "content": "x", "category": "Política"})
    create_article({"title": "Tech One", "content": "y", "category": "Tecnología"})
    create_article({"title": "Tech Two", "content": "z", "category": "Tecnología"})

    articles, total = list_articles(category="Tecnología")
    assert total == 2
    assert all(a["category"] == "Tecnología" for a in articles)

    articles, total = list_articles(category="Política")
    assert total == 1

    # Invalid category returns all (no filter applied)
    articles, total = list_articles(category="Invalid")
    assert total == 3


def test_list_articles_search():
    """Search articles by title or content."""
    create_article({"title": "Breaking News", "content": "Something happened"})
    create_article({"title": "Sports Update", "content": "Game results"})

    articles, total = list_articles(search="Breaking")
    assert total == 1
    assert articles[0]["title"] == "Breaking News"

    articles, total = list_articles(search="results")
    assert total == 1

    articles, total = list_articles(search="Nothing")
    assert total == 0


def test_list_articles_pagination():
    """Verify pagination works correctly."""
    for i in range(25):
        create_article({"title": f"Article {i}", "content": f"Content {i}"})

    # Page 1 with 10 per page
    articles, total = list_articles(page=1, per_page=10)
    assert total == 25
    assert len(articles) == 10

    # Page 3 with 10 per page should have 5
    articles, total = list_articles(page=3, per_page=10)
    assert len(articles) == 5


def test_delete_article():
    """Delete an article and verify it's gone."""
    article = create_article({"title": "To Delete", "content": "Delete me"})
    article_id = article["id"]

    assert get_article(article_id) is not None
    result = delete_article(article_id)
    assert result is True
    assert get_article(article_id) is None


def test_delete_article_not_found():
    """Deleting a non-existent article returns False."""
    result = delete_article(99999)
    assert result is False


def test_get_trending():
    """Get trending articles from last 3 days."""
    create_article({"title": "Recent", "content": "x"})
    create_article({"title": "Recent 2", "content": "y"})

    trending = get_trending(limit=5)
    assert len(trending) >= 2
    assert all("id" in a and "title" in a for a in trending)


def test_get_trending_limit():
    """Verify trending limit parameter works."""
    for i in range(10):
        create_article({"title": f"Trend {i}", "content": f"Content {i}"})

    trending = get_trending(limit=3)
    assert len(trending) <= 3


def test_article_with_sources():
    """Create an article with sources and verify they're parsed on retrieval."""
    sources = ["https://example.com/1", "https://example.com/2"]
    article = create_article({
        "title": "Sourced Article",
        "content": "With sources",
        "sources": sources,
    })
    fetched = get_article(article["id"])
    assert fetched["sources"] == sources


def test_article_default_values():
    """Verify default values are set correctly."""
    article = create_article({"title": "Defaults", "content": "Test"})
    assert article["category"] == "General"
    assert article["author"] == "Agente Nacho"
    assert article["is_featured"] == 0
    assert article["sources"] == []
