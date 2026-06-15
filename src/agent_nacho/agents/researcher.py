import json
import re

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage

from agent_nacho.config import MAX_TOOL_ITERATIONS, TEMPERATURE_RESEARCHER
from agent_nacho.llm import extract_text, get_model
from agent_nacho.prompts.researcher import RESEARCHER_SYSTEM_PROMPT
from agent_nacho.state import AgentState
from agent_nacho.tools.fetch import fetch_url
from agent_nacho.tools.search import search_web

# Map tool names to their functions
_TOOL_MAP = {
    "search_web": search_web,
    "fetch_url": fetch_url,
}


def researcher_node(state: AgentState) -> dict:
    """Research agent: searches the web with real tool calls and compiles notes with sources."""
    model = get_model(temperature=TEMPERATURE_RESEARCHER)

    llm_with_tools = model.bind_tools([search_web, fetch_url])

    gap_info = ""
    if state.get("knowledge_gaps"):
        gap_info = (
            f"\n\nFalta información sobre: {state['knowledge_gaps']}. "
            f"Busca específicamente sobre esto."
        )

    prompt = f"""Tema a investigar: {state['topic']}
Requisitos del usuario: {state['requirements']}
{gap_info}

IMPORTANTE: Debes usar las herramientas search_web y fetch_url para obtener información REAL.
No inventes datos. Busca en la web y lee páginas reales. Cada vez que encuentres una URL
relevante en los resultados de búsqueda, usa fetch_url para leer su contenido.

Produce notas de investigación detalladas en markdown incluyendo las URLs de todas las fuentes consultadas."""

    messages = [
        SystemMessage(content=RESEARCHER_SYSTEM_PROMPT),
        HumanMessage(content=prompt),
    ]

    # Tool-calling loop: keep calling the LLM until it produces a text response
    collected_sources = []
    iteration = 0

    while iteration < MAX_TOOL_ITERATIONS:
        iteration += 1
        response = llm_with_tools.invoke(messages)
        messages.append(response)

        # Check for tool calls in the response
        tool_calls = getattr(response, "tool_calls", None)
        if not tool_calls:
            # No more tool calls — the model is done researching
            break

        # Execute each tool call and collect results
        for tc in tool_calls:
            tool_name = tc.get("name", "")
            tool_args = tc.get("args", {})
            tool_id = tc.get("id", "")

            tool_func = _TOOL_MAP.get(tool_name)
            if tool_func:
                try:
                    result = tool_func.invoke(tool_args)
                except Exception as e:
                    result = f"Tool error: {str(e)}"

                # Collect search results as sources
                if tool_name == "search_web" and isinstance(result, list):
                    for item in result:
                        if isinstance(item, dict) and item.get("url"):
                            collected_sources.append({
                                "title": item.get("title", ""),
                                "url": item.get("url", ""),
                                "snippet": item.get("snippet", ""),
                            })
            else:
                result = f"Unknown tool: {tool_name}"

            messages.append(ToolMessage(content=json.dumps(result), tool_call_id=tool_id))

    # Extract final research notes — retry once if only thinking (DeepSeek edge case)
    try:
        research_notes = extract_text(response)
    except RuntimeError:
        # Model only returned thinking — retry with explicit instruction to output text
        messages.append(HumanMessage(content="AHORA produce tus notas de investigación en markdown. No pienses más, solo escribe el resultado final."))
        response = llm_with_tools.invoke(messages)
        try:
            research_notes = extract_text(response)
        except RuntimeError:
            research_notes = "Error: el modelo no generó texto después de reintentar. Intenta con un tema más específico."

    # Fix #3: Validate research_notes isn't an error message
    if research_notes.startswith("Error:") or "no generó texto" in research_notes:
        research_notes = (
            f"## Investigación no disponible\n\n"
            f"No se pudo completar la investigación sobre '{state['topic']}'.\n"
            f"Se recomienda reintentar con un tema más específico."
        )

    # Deduplicate sources
    seen = set()
    sources = []
    for s in collected_sources:
        key = s.get("url", "")
        if key and key not in seen:
            seen.add(key)
            sources.append(s)

    # Also extract any URLs from research notes as fallback
    if isinstance(research_notes, str):
        raw_urls = re.findall(r"https?://[^\s\)\'\"]+", research_notes)
        for raw_url in raw_urls:
            # Strip trailing artifacts: '},  ,}  }  )  .  etc.
            url = re.sub(r"['\",;.\}\]\)]+$", "", raw_url)
            if url and url not in seen and url.startswith("http"):
                seen.add(url)
                sources.append({"title": url.split("/")[-1] or url, "url": url, "snippet": ""})

    return {
        "research_notes": str(research_notes),
        "sources": sources,
        "messages": messages,
    }
