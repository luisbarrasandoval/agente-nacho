import json
import sqlite3
from pathlib import Path
from typing import Optional

CATEGORIES = ["Política", "Economía", "Tecnología", "Deportes", "Internacional", "General"]

DB_DIR = Path(__file__).parent.parent.parent / "data"
DB_PATH = DB_DIR / "agent_nacho.db"


def get_db() -> sqlite3.Connection:
    DB_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL DEFAULT '',
            content TEXT NOT NULL DEFAULT '',
            summary TEXT NOT NULL DEFAULT '',
            category TEXT NOT NULL DEFAULT 'General',
            image_url TEXT NOT NULL DEFAULT '',
            author TEXT NOT NULL DEFAULT 'Agente Nacho',
            published_at TEXT NOT NULL DEFAULT (datetime('now')),
            read_time INTEGER NOT NULL DEFAULT 0,
            is_featured INTEGER NOT NULL DEFAULT 0,
            sources TEXT NOT NULL DEFAULT '[]',
            reasoning TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)
    # Migration: add reasoning column if upgrading from older schema
    try:
        conn.execute("ALTER TABLE articles ADD COLUMN reasoning TEXT NOT NULL DEFAULT ''")
    except sqlite3.OperationalError:
        pass  # Column already exists
    conn.execute("CREATE INDEX IF NOT EXISTS idx_articles_category ON articles(category)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_articles_published ON articles(published_at DESC)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_articles_featured ON articles(is_featured)")
    conn.commit()
    conn.close()


def list_articles(
    category: Optional[str] = None,
    page: int = 1,
    per_page: int = 12,
    search: Optional[str] = None,
) -> tuple[list[dict], int]:
    conn = get_db()
    conditions = []
    params = []

    if category and category in CATEGORIES:
        conditions.append("category = ?")
        params.append(category)
    if search:
        conditions.append("(title LIKE ? OR content LIKE ?)")
        params.extend([f"%{search}%", f"%{search}%"])

    where = "WHERE " + " AND ".join(conditions) if conditions else ""

    # Get total count
    count_row = conn.execute(f"SELECT COUNT(*) FROM articles {where}", params).fetchone()
    total = count_row[0] if count_row else 0

    # Get page
    offset = (page - 1) * per_page
    rows = conn.execute(
        f"""SELECT id, title, summary, category, image_url, author, published_at, read_time, is_featured
            FROM articles {where}
            ORDER BY is_featured DESC, published_at DESC
            LIMIT ? OFFSET ?""",
        params + [per_page, offset],
    ).fetchall()

    conn.close()
    articles = [dict(r) for r in rows]
    return articles, total


def get_article(article_id: int) -> Optional[dict]:
    conn = get_db()
    row = conn.execute("SELECT * FROM articles WHERE id = ?", (article_id,)).fetchone()
    conn.close()
    if row:
        article = dict(row)
        article["sources"] = json.loads(article.get("sources", "[]"))
        return article
    return None


def create_article(data: dict) -> dict:
    conn = get_db()
    from datetime import datetime, timezone
    sources_json = json.dumps(data.get("sources", []), ensure_ascii=False)
    published_at = data.get("published_at")
    if not published_at:
        published_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    cur = conn.execute(
        """INSERT INTO articles (title, content, summary, category, image_url, author, published_at, read_time, is_featured, sources, reasoning)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            data.get("title", ""),
            data.get("content", ""),
            data.get("summary", ""),
            data.get("category", "General"),
            data.get("image_url", ""),
            data.get("author", "Agente Nacho"),
            published_at,
            data.get("read_time", 0),
            data.get("is_featured", 0),
            sources_json,
            data.get("reasoning", ""),
        ),
    )
    conn.commit()
    article_id = cur.lastrowid
    conn.close()
    return get_article(article_id)


def delete_article(article_id: int) -> bool:
    conn = get_db()
    cur = conn.execute("DELETE FROM articles WHERE id = ?", (article_id,))
    conn.commit()
    deleted = cur.rowcount > 0
    conn.close()
    return deleted


def get_trending(limit: int = 5) -> list[dict]:
    conn = get_db()
    rows = conn.execute(
        """SELECT id, title, read_time, published_at, category
           FROM articles
           WHERE published_at >= datetime('now', '-3 days')
           ORDER BY published_at DESC
           LIMIT ?""",
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
