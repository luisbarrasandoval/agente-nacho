import json
import re

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage

from agent_nacho.config import TEMPERATURE_IMAGE_FINDER
from agent_nacho.llm import extract_text, get_model
from agent_nacho.state import AgentState
from agent_nacho.tools.images import search_images

IMAGE_FINDER_PROMPT = """Eres un editor visual. Tu tarea:

1. Busca imágenes de alta calidad relacionadas con el tema usando search_images
2. Evalúa las imágenes encontradas: relevancia, calidad, composición, fuente
3. Selecciona la MEJOR imagen para acompañar el artículo
4. Responde SOLO con un JSON: {"image_url": "url", "reason": "por qué elegiste esta imagen"}

Prioriza imágenes de fuentes confiables, bien compuestas, y que realmente ilustren el tema."""


def image_finder_node(state: AgentState) -> dict:
    """Image agent: searches for the best image to accompany the article.

    During re-investigation cycles this node is a no-op — the flag
    is_reinvestigation is set by route_after_write so that the already-selected
    image is preserved without re-triggering the tool call.
    """
    if state.get("reinvestigation_count", 0) > 0:
        return {"image_url": state.get("image_url", "")}

    model = get_model(temperature=TEMPERATURE_IMAGE_FINDER)

    llm_with_tools = model.bind_tools([search_images])

    prompt = f"""Tema del artículo: {state['topic']}

Busca una imagen de alta calidad para ilustrar este artículo.
Usa search_images para encontrar opciones y elige la mejor."""

    messages = [
        SystemMessage(content=IMAGE_FINDER_PROMPT),
        HumanMessage(content=prompt),
    ]

    # Tool-calling loop
    response = llm_with_tools.invoke(messages)
    messages.append(response)

    tool_calls = getattr(response, "tool_calls", None) or []
    for tc in tool_calls:
        tool_name = tc.get("name", "")
        tool_args = tc.get("args", {})
        tool_id = tc.get("id", "")

        if tool_name == "search_images":
            try:
                result = search_images.invoke(tool_args)
            except Exception as e:
                result = f"Error: {str(e)}"
            messages.append(ToolMessage(content=json.dumps(result), tool_call_id=tool_id))

    # Get final image selection
    if tool_calls:
        response = llm_with_tools.invoke(messages)

    # Extract text with retry for thinking-only responses
    try:
        content = extract_text(response)
    except RuntimeError:
        messages.append(
            HumanMessage(content="AHORA produce el resultado final. No pienses más, solo escribe la respuesta.")
        )
        response = llm_with_tools.invoke(messages)
        try:
            content = extract_text(response)
        except RuntimeError:
            content = '{"image_url": "", "reason": "Error generando respuesta"}'

    content = content.strip()

    # Parse JSON response
    if content.startswith("```"):
        lines = content.split("\n")
        lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        content = "\n".join(lines)

    image_url = ""
    try:
        data = json.loads(content)
        image_url = data.get("image_url", "")
    except json.JSONDecodeError:
        # Fallback: try to extract URL from response
        urls = re.findall(r'https?://[^\s"\'\)]+\.(?:jpg|jpeg|png|webp|gif)[^\s"\'\)]*', content)
        if urls:
            image_url = urls[0]

    return {
        "image_url": image_url,
        "messages": messages,
    }
