import asyncio
import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from agent_nacho.graph import create_graph
from agent_nacho.callbacks import SSECallbackHandler
from agent_nacho.llm import extract_text
from agent_nacho.repository import create_article
from agent_nacho.state import AgentState

# Setup structured logging
LOG_DIR = Path(__file__).parent.parent.parent / "logs"
LOG_DIR.mkdir(exist_ok=True)

logger = logging.getLogger("agent_nacho")
logger.setLevel(logging.DEBUG)

# Console handler — compact
console = logging.StreamHandler()
console.setLevel(logging.INFO)
console.setFormatter(logging.Formatter("%(asctime)s  %(message)s", datefmt="%H:%M:%S"))
logger.addHandler(console)

# File handler — full detail
file_handler = logging.FileHandler(LOG_DIR / "agent_nacho.log")
file_handler.setLevel(logging.DEBUG)
file_handler.setFormatter(logging.Formatter(
    "%(asctime)s  [%(levelname)-7s]  %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
))
logger.addHandler(file_handler)

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    from agent_nacho.repository import init_db
    init_db()
    yield


app = FastAPI(title="Agente Nacho", version="0.1.0", lifespan=lifespan)

# CORS for frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# REST API routers
from agent_nacho.router import categories_router, news_router  # noqa: E402
app.include_router(news_router)
app.include_router(categories_router)


def _infer_category(topic: str) -> str:
    lower = topic.lower()
    if any(w in lower for w in ["polit", "gobierno", "elección", "presidente", "ministro", "partido", "ley", "congreso", "senado", "diputado", "alcalde"]):
        return "Política"
    if any(w in lower for w in ["economía", "finanza", "mercado", "bolsa", "pib", "inflación", "banco", "dólar", "euro", "cripto", "empresa", "negocio"]):
        return "Economía"
    if any(w in lower for w in ["tech", "tecnología", "software", "hardware", "ia", "app", "startup", "internet", "digital", "robot", "apple", "google", "amazon", "microsoft"]):
        return "Tecnología"
    if any(w in lower for w in ["deporte", "fútbol", "tenis", "baloncesto", "liga", "campeón", "mundial", "olímpico", "nba", "fifa"]):
        return "Deportes"
    if any(w in lower for w in ["internacional", "onu", "eeuu", "china", "europa", "guerra", "conflicto", "tratado", "frontera"]):
        return "Internacional"
    return "General"


class ChatRequest(BaseModel):
    topic: str
    requirements: str = ""


@app.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """Stream the agent pipeline as SSE events."""
    callback = SSECallbackHandler()

    async def generate():
        started_at = datetime.now(timezone.utc)
        try:
            logger.info("══════════════════════════════════════════════")
            logger.info("🚀 GENERACIÓN INICIADA — topic: %s", request.topic)
            logger.info("   requirements: %s", request.requirements or "(none)")
            yield callback._emit("status", "🚀 Iniciando pipeline de agentes...")

            state: AgentState = {
                "topic": request.topic,
                "requirements": request.requirements,
                "messages": [],
                "research_notes": "",
                "sources": [],
                "news_articles": [],
                "image_url": "",
                "draft": "",
                "draft_version": 0,
                "edit_feedback": "",
                "status": "",
                "iteration_count": 0,
                "MAX_ITERATIONS": 5,
                "knowledge_gaps": "",
                "reinvestigation_count": 0,
                "is_reinvestigation": False,
            }

            graph = create_graph()

            result = await asyncio.to_thread(
                graph.invoke, state, config={"callbacks": [callback]}
            )

            elapsed = (datetime.now(timezone.utc) - started_at).total_seconds()

            for event in callback.queue:
                yield event

            final_draft = result.get("draft", "")
            final_status = result.get("status", "approved")
            iteration = result.get("iteration_count", 0)
            sources = result.get("sources", [])
            image_url = result.get("image_url", "")

            logger.info("✅ PIPELINE COMPLETADO — status: %s | iteraciones: %s | fuentes: %s | imagen: %s | %.1fs",
                        final_status, iteration, len(sources),
                        image_url[:60] + "..." if len(image_url) > 60 else image_url or "none",
                        elapsed)
            logger.info("   draft length: %s chars", len(final_draft))

            # ── Auto-save article with full metadata ──
            try:
                # Extract thinking from the message chain
                messages = result.get("messages", [])
                reasoning_parts = []
                for msg in messages:
                    content = getattr(msg, "content", None)
                    if isinstance(content, list):
                        for block in content:
                            if isinstance(block, dict) and block.get("type") == "thinking":
                                reasoning_parts.append(str(block.get("thinking", "")))

                # Parse title (first H1) and summary (first paragraph after title)
                lines = final_draft.strip().split("\n")
                title = request.topic
                summary = ""
                for line in lines:
                    if line.startswith("# ") and title == request.topic:
                        title = line.replace("# ", "").strip()
                    elif line.strip() and not line.startswith("#") and not summary:
                        summary = line.strip()[:300]

                # Infer category
                cat = _infer_category(request.topic)

                # Estimate read time (~1000 chars/min)
                read_time = max(1, len(final_draft) // 1000)

                article = create_article({
                    "title": title,
                    "content": final_draft,
                    "summary": summary,
                    "category": cat,
                    "image_url": image_url,
                    "read_time": read_time,
                    "sources": sources,
                    "reasoning": "\n\n".join(reasoning_parts),
                })

                article_id = article["id"]
                logger.info("   💾 auto-saved → article #%s | category: %s | read_time: %smin",
                            article_id, cat, read_time)
                yield callback._emit("saved", article_id)
            except Exception as save_err:
                logger.error("   ❌ auto-save failed: %s", save_err)

            logger.info("══════════════════════════════════════════════")

            if final_status == "approved":
                yield callback._emit("status", f"✅ Artículo final (iteraciones: {iteration})")
            else:
                yield callback._emit("status", f"⚠️ Entregado sin aprobación (límite de iteraciones: {iteration})")

            yield callback._emit("final", final_draft)

            if image_url:
                yield callback._emit("image", image_url)

            for src in sources:
                if src.get("url"):
                    yield callback._emit("source", {"title": src.get("title", ""), "url": src.get("url", "")})

        except Exception:
            elapsed = (datetime.now(timezone.utc) - started_at).total_seconds()
            logger.exception("❌ PIPELINE ERROR — topic: %s | %.1fs", request.topic, elapsed)
            yield callback._emit("error", "An internal error occurred. Please try again.")

        yield "data: [DONE]\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
