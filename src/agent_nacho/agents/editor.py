import json

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage

from agent_nacho.config import MAX_TOOL_ITERATIONS, TEMPERATURE_EDITOR
from agent_nacho.llm import extract_text, get_model
from agent_nacho.prompts.editor import EDITOR_SYSTEM_PROMPT
from agent_nacho.state import AgentState
from agent_nacho.tools.fetch import fetch_url

# Map tool names to their functions
_TOOL_MAP = {
    "fetch_url": fetch_url,
}


def editor_node(state: AgentState) -> dict:
    """Editor agent: reviews the draft and decides approve/revision.
    Can use fetch_url to verify sources from the original pages."""
    model = get_model(temperature=TEMPERATURE_EDITOR)

    llm_with_tools = model.bind_tools([fetch_url])

    prompt = f"""Tema: {state['topic']}
Requisitos solicitados: {state['requirements']}

BORRADOR A REVISAR (version {state.get('draft_version', 1)}):
---
{state['draft']}
---

FUENTES DE INVESTIGACION:
{chr(10).join(f"- {s['title']}: {s['url']}" for s in state.get('sources', []))}

Si necesitas verificar una fuente, usa fetch_url para leer la página original y comprobar la información.
"""

    messages = [
        SystemMessage(content=EDITOR_SYSTEM_PROMPT),
        HumanMessage(content=prompt),
    ]

    # Tool-calling loop — editor can use fetch_url to verify sources
    for _iteration in range(MAX_TOOL_ITERATIONS):
        response = llm_with_tools.invoke(messages)
        messages.append(response)

        tool_calls = getattr(response, "tool_calls", None)
        if not tool_calls:
            break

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
            else:
                result = f"Unknown tool: {tool_name}"

            messages.append(ToolMessage(content=json.dumps(result), tool_call_id=tool_id))

    # Extract text with retry for thinking-only responses
    try:
        content = extract_text(response)
    except RuntimeError:
        messages.append(
            HumanMessage(content="AHORA produce el resultado final. No pienses más, solo escribe la respuesta en formato JSON.")
        )
        response = llm_with_tools.invoke(messages)
        try:
            content = extract_text(response)
        except RuntimeError:
            content = '{"status": "approved", "feedback": "", "issues": ["Error: modelo no generó texto"]}'

    # Parse JSON from response (handle possible markdown code fences)
    content = content.strip()
    if content.startswith("```"):
        lines = content.split("\n")
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        content = "\n".join(lines)

    try:
        result = json.loads(content)
    except json.JSONDecodeError:
        result = {
            "status": "approved",
            "feedback": "",
            "issues": ["Editor JSON parse error, defaulting to approved"],
        }

    return {
        "status": result.get("status", "approved"),
        "edit_feedback": result.get("feedback", ""),
        "iteration_count": state.get("iteration_count", 0) + 1,
        "messages": messages + [response],
    }
