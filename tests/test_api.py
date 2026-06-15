import json
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from agent_nacho.main import app
from agent_nacho.repository import init_db

client = TestClient(app)


@pytest.fixture(autouse=True)
def temp_db():
    """Redirect DB_PATH to a temporary database for API tests."""
    with tempfile.TemporaryDirectory() as temp_dir:
        with patch("agent_nacho.repository.DB_DIR", Path(temp_dir)):
            with patch("agent_nacho.repository.DB_PATH", Path(temp_dir) / "test.db"):
                init_db()
                yield


class TestCategories:
    def test_get_categories(self):
        response = client.get("/api/categories")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert "Tecnología" in data
        assert "Política" in data
        assert "General" in data

    def test_categories_count(self):
        response = client.get("/api/categories")
        assert response.status_code == 200
        assert len(response.json()) == 6


class TestNewsCRUD:
    def test_create_and_get_article(self):
        # Create
        resp = client.post(
            "/api/news",
            json={"title": "Test", "content": "# Hello", "category": "Tecnología"},
        )
        assert resp.status_code == 201
        article = resp.json()
        assert article["title"] == "Test"
        assert article["category"] == "Tecnología"
        article_id = article["id"]

        # Get
        resp2 = client.get(f"/api/news/{article_id}")
        assert resp2.status_code == 200
        assert resp2.json()["title"] == "Test"

        # List
        resp3 = client.get("/api/news")
        assert resp3.status_code == 200
        assert resp3.json()["total"] >= 1

        # Delete
        resp4 = client.delete(f"/api/news/{article_id}")
        assert resp4.status_code == 204

        # Verify deleted
        resp5 = client.get(f"/api/news/{article_id}")
        assert resp5.status_code == 404

    def test_create_article_auto_read_time(self):
        content = "A" * 2500  # ~2.5 min read
        resp = client.post(
            "/api/news",
            json={"title": "Long Article", "content": content, "category": "General"},
        )
        assert resp.status_code == 201
        assert resp.json()["read_time"] == 2  # 2500 // 1000 = 2

    def test_create_article_short_content(self):
        content = "Short"
        resp = client.post(
            "/api/news",
            json={"title": "Short", "content": content, "category": "General"},
        )
        assert resp.status_code == 201
        # 5 // 1000 = 0, but max(1, 0) should be 1
        # Wait, let me check the implementation: max(1, len(content) // 1000)
        assert resp.json()["read_time"] == 1

    def test_create_article_invalid_category(self):
        resp = client.post(
            "/api/news",
            json={"title": "Bad", "content": "x", "category": "InvalidCategory"},
        )
        assert resp.status_code == 400
        assert "Invalid category" in resp.json()["detail"]


class TestNewsPagination:
    def setup_articles(self, count=25):
        for i in range(count):
            client.post(
                "/api/news",
                json={"title": f"Article {i}", "content": f"Content {i}"},
            )

    def test_news_pagination(self):
        self.setup_articles()

        resp = client.get("/api/news?page=1&per_page=10")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 25
        assert len(data["articles"]) == 10
        assert data["page"] == 1
        assert data["per_page"] == 10
        assert data["total_pages"] == 3

    def test_news_second_page(self):
        self.setup_articles()
        resp = client.get("/api/news?page=3&per_page=10")
        assert resp.status_code == 200
        assert len(resp.json()["articles"]) == 5


class TestNewsCategoryFilter:
    def test_news_category_filter(self):
        client.post("/api/news", json={"title": "Política 1", "content": "x", "category": "Política"})
        client.post("/api/news", json={"title": "Tech 1", "content": "y", "category": "Tecnología"})
        client.post("/api/news", json={"title": "Tech 2", "content": "z", "category": "Tecnología"})

        resp = client.get("/api/news?category=Tecnología")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 2
        assert all(a["category"] == "Tecnología" for a in data["articles"])


class TestNewsSearch:
    def test_news_search(self):
        client.post("/api/news", json={"title": "Breaking News", "content": "Major event"})
        client.post("/api/news", json={"title": "Sports", "content": "Game highlights"})

        resp = client.get("/api/news?search=Breaking")
        assert resp.status_code == 200
        assert resp.json()["total"] == 1
        assert resp.json()["articles"][0]["title"] == "Breaking News"

    def test_news_search_content(self):
        client.post("/api/news", json={"title": "Other", "content": "Something important happened today"})
        resp = client.get("/api/news?search=important")
        assert resp.status_code == 200
        assert resp.json()["total"] == 1

    def test_news_search_no_results(self):
        resp = client.get("/api/news?search=zzzznotfound")
        assert resp.status_code == 200
        assert resp.json()["total"] == 0
        assert resp.json()["articles"] == []


class TestTrending:
    def test_trending_empty(self):
        resp = client.get("/api/news/trending")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_trending_with_articles(self):
        client.post("/api/news", json={"title": "Recent 1", "content": "x"})
        client.post("/api/news", json={"title": "Recent 2", "content": "y"})

        resp = client.get("/api/news/trending?limit=5")
        assert resp.status_code == 200
        assert len(resp.json()) >= 2


class TestErrors:
    def test_get_article_404(self):
        resp = client.get("/api/news/99999")
        assert resp.status_code == 404
        assert resp.json()["detail"] == "Article not found"

    def test_delete_article_404(self):
        resp = client.delete("/api/news/99999")
        assert resp.status_code == 404
        assert resp.json()["detail"] == "Article not found"

    def test_create_article_empty_body(self):
        resp = client.post("/api/news", json={})
        assert resp.status_code == 201  # all defaults
        assert resp.json()["title"] == ""

    def test_negative_page(self):
        resp = client.get("/api/news?page=0")
        assert resp.status_code == 422  # validation error

    def test_large_per_page(self):
        resp = client.get("/api/news?per_page=200")
        assert resp.status_code == 422  # validation error (> 100)
