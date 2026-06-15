import json
import logging
from datetime import datetime, timezone
from typing import Any

from langchain_core.callbacks import BaseCallbackHandler

logger = logging.getLogger("agent_nacho")


class SSECallbackHandler(BaseCallbackHandler):
    """LangChain callback that collects SSE-formatted strings for each event."""

    def __init__(self):
        self.queue: list[str] = []
        self._node_start: dict[str, datetime] = {}

    def _emit(self, event_type: str, data: Any) -> str:
        """Format and return an SSE event string."""
        payload = json.dumps({"type": event_type, "data": data}, ensure_ascii=False)
        sse_line = f"data: {payload}\n\n"
        self.queue.append(sse_line)
        return sse_line

    def _safe_str(self, val: Any) -> str:
        """Safely convert input to string for display."""
        if isinstance(val, str):
            return val[:100]
        if isinstance(val, dict):
            # Show first key-value for dict inputs (tool args)
            items = list(val.items())[:1]
            return ", ".join(f"{k}={v}" for k, v in items)[:100]
        return str(val)[:100]

    def on_tool_start(self, serialized, input_str, **kwargs):
        tool_name = serialized.get("name", "tool")
        if "search" in tool_name.lower():
            return self._emit("status", f"🔍 Buscando: {self._safe_str(input_str)}")
        elif "fetch" in tool_name.lower():
            return self._emit("status", f"📎 Leyendo página...")
        return self._emit("status", f"🔧 Usando herramienta: {tool_name}")

    def on_tool_end(self, output, **kwargs):
        output_str = self._safe_str(output)
        if isinstance(output, list):
            for item in output:
                if isinstance(item, dict) and item.get("url"):
                    self._emit("source", {"title": item.get("title", ""), "url": item.get("url", "")})

    def on_llm_start(self, serialized, prompts, **kwargs):
        # prompts may be a list of lists — flatten and check first one
        flat = []
        for p in prompts:
            if isinstance(p, list):
                flat.extend(p)
            elif isinstance(p, str):
                flat.append(p)
        for prompt_text in flat[:1]:
            pt = str(prompt_text).lower()
            if "investigador" in pt or "investiga" in pt:
                self._node_start["investigate"] = datetime.now(timezone.utc)
                logger.info("  🔍 investigate — buscando información...")
                self._emit("status", "🔍 Investigando...")
            elif "buscador de noticias" in pt or "noticias recientes" in pt:
                self._node_start["news_fetcher"] = datetime.now(timezone.utc)
                logger.info("  📰 news_fetcher — buscando noticias...")
                self._emit("status", "📰 Buscando noticias...")
            elif "editor visual" in pt or "imagen" in pt:
                self._node_start["image_finder"] = datetime.now(timezone.utc)
                logger.info("  🖼️  image_finder — buscando imagen...")
                self._emit("status", "🖼️ Buscando imagen...")
            elif "redactor" in pt or "redacta" in pt or "artículo" in pt:
                self._node_start["write"] = datetime.now(timezone.utc)
                logger.info("  ✍️  write — redactando borrador...")
                self._emit("status", "✍️ Redactando...")
            elif "editor" in pt or "revisa" in pt:
                self._node_start["edit"] = datetime.now(timezone.utc)
                logger.info("  📝 edit — revisando borrador...")
                self._emit("status", "📝 Editando...")

    def on_llm_new_token(self, token, **kwargs):
        """Stream tokens as partial content."""
        self._emit("partial", self._safe_str(token))

    def on_llm_end(self, response, **kwargs):
        # Log timing for each node
        now = datetime.now(timezone.utc)
        for node, start in list(self._node_start.items()):
            if node not in getattr(self, '_logged_nodes', set()):
                if not hasattr(self, '_logged_nodes'):
                    self._logged_nodes = set()
                elapsed_ms = (now - start).total_seconds() * 1000
                logger.debug("    └─ %s completado en %.0fms", node, elapsed_ms)
                self._logged_nodes.add(node)

        try:
            generations = getattr(response, "generations", [])
            for gen_list in generations:
                for gen in gen_list:
                    msg = getattr(gen, "message", None)
                    if msg and hasattr(msg, "content"):
                        content = str(msg.content)
                        if "needs_revision" in content:
                            logger.info("  🔄 edit — pidió cambios")
                            self._emit("status", "🔄 El editor pidió cambios, reescribiendo...")
                        elif "approved" in content and "edit" in self._node_start:
                            logger.info("  ✅ edit — artículo aprobado")
        except Exception:
            pass  # Don't crash on unexpected response structures

    def get_events(self) -> str:
        """Return accumulated SSE events as a single string."""
        return "".join(self.queue)
