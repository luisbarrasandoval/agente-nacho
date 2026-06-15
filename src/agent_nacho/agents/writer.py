from langchain_core.messages import HumanMessage, SystemMessage

from agent_nacho.config import TEMPERATURE_WRITER
from agent_nacho.llm import extract_text, get_model
from agent_nacho.prompts.writer import WRITER_SYSTEM_PROMPT
from agent_nacho.state import AgentState


def writer_node(state: AgentState) -> dict:
    """Writer agent: produces a draft based on research notes and requirements."""
    model = get_model(temperature=TEMPERATURE_WRITER)

    feedback_section = ""
    if state.get("edit_feedback"):
        feedback_section = f"""
FEEDBACK DEL EDITOR (revisión anterior):
{state['edit_feedback']}

Reescribe el artículo incorporando este feedback."""

    news_section = ""
    current_articles = state.get("news_articles", [])
    if current_articles:
        news_lines = [f"- {a.get('title', '')} — {a.get('url', '')}" for a in current_articles]
        news_section = f"""
NOTICIAS RECIENTES:
{chr(10).join(news_lines)}
"""

    prompt = f"""Tema: {state['topic']}
Requisitos: {state['requirements']}

NOTAS DE INVESTIGACIÓN:
{state['research_notes']}
{news_section}
FUENTES DISPONIBLES:
{chr(10).join(f"- [{s['title']}]({s['url']})" for s in state.get('sources', []))}
{feedback_section}

Redacta el artículo completo basándote en la investigación. Si te falta información crítica, usa [NEED_MORE_INFO: ...]."""

    messages = [
        SystemMessage(content=WRITER_SYSTEM_PROMPT),
        HumanMessage(content=prompt),
    ]

    response = model.invoke(messages)

    # Extract text with retry for thinking-only responses
    try:
        draft = extract_text(response)
    except RuntimeError:
        messages.append(
            HumanMessage(content="AHORA produce el resultado final. No pienses más, solo escribe la respuesta.")
        )
        response = model.invoke(messages)
        try:
            draft = extract_text(response)
        except RuntimeError:
            draft = "Error: el modelo no generó texto después de reintentar. Intenta con un prompt más específico."

    return {
        "draft": draft,
        "draft_version": state.get("draft_version", 0) + 1,
        "messages": messages + [response],
        "status": "",
    }
