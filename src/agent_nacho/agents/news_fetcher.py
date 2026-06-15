import json

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage

from agent_nacho.config import TEMPERATURE_NEWS_FETCHER
from agent_nacho.llm import extract_text, get_model
from agent_nacho.state import AgentState
from agent_nacho.tools.news import search_news

NEWS_FETCHER_SYSTEM_PROMPT = """Eres un buscador de noticias recientes. Tu tarea:

1. Usa la herramienta search_news para buscar noticias actuales sobre el tema
2. Resume las noticias más relevantes encontradas
3. Incluye titulares, fechas, fuentes y URLs
4. Destaca hechos y datos concretos de las noticias

Responde con un resumen de noticias en markdown, incluyendo enlaces a los artículos originales."""


def news_fetcher_node(state: AgentState) -> dict:
    """News agent: searches for recent news and compiles a summary with sources.

    During re-investigation cycles this node is a no-op — the flag
    is_reinvestigation is set by route_after_write so that already-fetched
    news is preserved without re-triggering the tool call.
    """
    if state.get("reinvestigation_count", 0) > 0:
        return {"news_articles": state.get("news_articles", [])}

    model = get_model(temperature=TEMPERATURE_NEWS_FETCHER)

    llm_with_tools = model.bind_tools([search_news])

    prompt = f"""Tema: {state['topic']}
Requisitos: {state['requirements']}

Busca noticias recientes sobre este tema usando search_news.
Proporciona un resumen de las noticias encontradas con sus fuentes y URLs."""

    messages = [
        SystemMessage(content=NEWS_FETCHER_SYSTEM_PROMPT),
        HumanMessage(content=prompt),
    ]

    # Tool-calling loop (single iteration — news search is one-shot)
    response = llm_with_tools.invoke(messages)
    messages.append(response)

    # Execute any tool calls
    tool_calls = getattr(response, "tool_calls", None) or []
    news_sources = []

    for tc in tool_calls:
        tool_name = tc.get("name", "")
        tool_args = tc.get("args", {})
        tool_id = tc.get("id", "")

        if tool_name == "search_news":
            try:
                result = search_news.invoke(tool_args)
                if isinstance(result, list):
                    news_sources = result
            except Exception:
                result = "Error searching news"

            messages.append(ToolMessage(content=json.dumps(result), tool_call_id=tool_id))

    # Get final summary
    if tool_calls:
        response = llm_with_tools.invoke(messages)

    # Extract text with retry for thinking-only responses
    try:
        news_summary = extract_text(response)
    except RuntimeError:
        messages.append(
            HumanMessage(content="AHORA produce el resultado final. No pienses más, solo escribe la respuesta.")
        )
        response = llm_with_tools.invoke(messages)
        try:
            news_summary = extract_text(response)
        except RuntimeError:
            news_summary = "Error: el modelo no generó texto después de reintentar. Intenta con un tema más específico."

    # Merge news articles into sources
    existing_sources = state.get("sources", [])
    seen_urls = {s.get("url") for s in existing_sources}
    new_sources = []
    for article in news_sources:
        url = article.get("url", "")
        if url and url not in seen_urls:
            seen_urls.add(url)
            new_sources.append({
                "title": article.get("title", ""),
                "url": url,
                "snippet": article.get("description", ""),
            })

    return {
        "news_articles": news_sources,
        "sources": existing_sources + new_sources,
        "messages": messages,
    }
