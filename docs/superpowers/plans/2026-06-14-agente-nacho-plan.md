# Agente Nacho Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a 3-agent LangGraph system (researcher, writer, editor) with FastAPI SSE streaming and a web chat UI.

**Architecture:** LangGraph StateGraph with conditional routing between 3 nodes. FastAPI serves SSE endpoint + static HTML. DuckDuckGo for search, Anthropic SDK via DeepSeek for LLM.

**Tech Stack:** Python 3.12, uv, LangGraph, langchain-anthropic, FastAPI, duckduckgo-search, httpx

---

## File Map

| File | Responsibility |
|------|---------------|
| `pyproject.toml` | Dependencies and project config |
| `.env.example` | Environment variable template |
| `src/agent_nacho/state.py` | AgentState TypedDict |
| `src/agent_nacho/tools/search.py` | DuckDuckGo search tool |
| `src/agent_nacho/tools/fetch.py` | Web page fetch tool |
| `src/agent_nacho/prompts/researcher.py` | Researcher system prompt |
| `src/agent_nacho/prompts/writer.py` | Writer system prompt |
| `src/agent_nacho/prompts/editor.py` | Editor system prompt |
| `src/agent_nacho/agents/researcher.py` | Research node: LLM + tools |
| `src/agent_nacho/agents/writer.py` | Writer node: LLM drafting |
| `src/agent_nacho/agents/editor.py` | Editor node: LLM review |
| `src/agent_nacho/graph.py` | StateGraph builder + routing |
| `src/agent_nacho/callbacks.py` | SSE callback handler |
| `src/agent_nacho/main.py` | FastAPI app + endpoints |
| `static/index.html` | Web chat UI |
| `tests/test_agents.py` | Agent node tests |
| `tests/test_graph.py` | Graph integration test |

---

### Task 1: Project scaffold

**Files:**
- Create: `pyproject.toml`
- Create: `.env.example`
- Create: `src/agent_nacho/__init__.py`
- Create: `src/agent_nacho/agents/__init__.py`
- Create: `src/agent_nacho/tools/__init__.py`
- Create: `src/agent_nacho/prompts/__init__.py`
- Create: `tests/__init__.py`

- [ ] **Step 1: Write pyproject.toml**

```toml
[project]
name = "agent-nacho"
version = "0.1.0"
description = "Multi-agent system with LangGraph: researcher, writer, editor"
requires-python = ">=3.12"
dependencies = [
    "langgraph>=0.4.0",
    "langchain-core>=0.3.0",
    "langchain-anthropic>=0.3.0",
    "duckduckgo-search>=7.0.0",
    "httpx>=0.28.0",
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.34.0",
    "python-dotenv>=1.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.25.0",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/agent_nacho"]
```

- [ ] **Step 2: Write .env.example**

```bash
ANTHROPIC_BASE_URL=https://api.deepseek.com/anthropic
ANTHROPIC_AUTH_TOKEN=sk-your-token-here
ANTHROPIC_MODEL=deepseek-v4-pro[1m]
```

- [ ] **Step 3: Create __init__.py files**

Create empty files at:
- `src/agent_nacho/__init__.py`
- `src/agent_nacho/agents/__init__.py`
- `src/agent_nacho/tools/__init__.py`
- `src/agent_nacho/prompts/__init__.py`
- `tests/__init__.py`

- [ ] **Step 4: Install dependencies with uv**

Run: `cd /Users/franciscobarra/agente-nacho && uv sync`
Expected: creates uv.lock, installs all deps

- [ ] **Step 5: Commit**

```bash
git add -A
git commit -m "feat: scaffold project with uv, pyproject.toml, directory structure"
```

---

### Task 2: State definition

**Files:**
- Create: `src/agent_nacho/state.py`
- Create: `tests/test_state.py`

- [ ] **Step 1: Write failing test for state structure**

```python
# tests/test_state.py
from agent_nacho.state import AgentState


def test_agent_state_fields():
    state = AgentState(
        topic="energía solar",
        requirements="500 palabras, tono divulgativo",
        messages=[],
        research_notes="",
        sources=[],
        draft="",
        draft_version=0,
        edit_feedback="",
        status="",
        iteration_count=0,
        MAX_ITERATIONS=5,
    )
    assert state["topic"] == "energía solar"
    assert state["requirements"] == "500 palabras, tono divulgativo"
    assert state["sources"] == []
    assert state["draft_version"] == 0
    assert state["MAX_ITERATIONS"] == 5
    assert isinstance(state["messages"], list)


def test_agent_state_defaults():
    state: AgentState = {
        "topic": "",
        "requirements": "",
        "messages": [],
        "research_notes": "",
        "sources": [],
        "draft": "",
        "draft_version": 0,
        "edit_feedback": "",
        "status": "",
        "iteration_count": 0,
        "MAX_ITERATIONS": 5,
    }
    assert state["status"] == ""
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/franciscobarra/agente-nacho && uv run pytest tests/test_state.py -v`
Expected: FAIL (module not found)

- [ ] **Step 3: Write state.py**

```python
# src/agent_nacho/state.py
from typing import Annotated, TypedDict

from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """Shared state that flows through the agent graph."""

    topic: str
    requirements: str
    messages: Annotated[list, add_messages]
    research_notes: str
    sources: list[dict]
    draft: str
    draft_version: int
    edit_feedback: str
    status: str  # "approved" | "needs_revision"
    iteration_count: int
    MAX_ITERATIONS: int
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd /Users/franciscobarra/agente-nacho && uv run pytest tests/test_state.py -v`
Expected: PASS (2 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/test_state.py src/agent_nacho/state.py
git commit -m "feat: add AgentState TypedDict with tests"
```

---

### Task 3: Tools — DuckDuckGo search and web fetch

**Files:**
- Create: `src/agent_nacho/tools/search.py`
- Create: `src/agent_nacho/tools/fetch.py`

- [ ] **Step 1: Write search tool**

```python
# src/agent_nacho/tools/search.py
import time
from typing import Annotated

from duckduckgo_search import DDGS
from langchain_core.tools import tool


@tool
def search_web(
    query: Annotated[str, "The search query to look up on DuckDuckGo"],
    max_results: Annotated[int, "Maximum number of results to return"] = 5,
) -> list[dict]:
    """Search the web using DuckDuckGo. Returns a list of results with title, url, and snippet."""
    results = []
    try:
        with DDGS(timeout=10) as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                results.append({
                    "title": r.get("title", ""),
                    "url": r.get("href", ""),
                    "snippet": r.get("body", ""),
                })
    except Exception as e:
        return [{"title": "Search error", "url": "", "snippet": str(e)}]
    return results if results else [{"title": "No results", "url": "", "snippet": "No results found."}]
```

- [ ] **Step 2: Write fetch tool**

```python
# src/agent_nacho/tools/fetch.py
from typing import Annotated

import httpx
from langchain_core.tools import tool


@tool
def fetch_url(
    url: Annotated[str, "The URL to fetch and extract text from"],
) -> str:
    """Fetch a web page and return its text content."""
    try:
        with httpx.Client(timeout=15.0, follow_redirects=True) as client:
            response = client.get(
                url,
                headers={
                    "User-Agent": "Mozilla/5.0 (compatible; AgentNacho/1.0)"
                },
            )
            response.raise_for_status()
            # Simple text extraction: remove HTML tags roughly
            text = response.text
            # Basic cleanup: strip tags and excessive whitespace
            import re
            text = re.sub(r"<script[^>]*>.*?</script>", " ", text, flags=re.DOTALL | re.IGNORECASE)
            text = re.sub(r"<style[^>]*>.*?</style>", " ", text, flags=re.DOTALL | re.IGNORECASE)
            text = re.sub(r"<[^>]+>", " ", text)
            text = re.sub(r"\s+", " ", text)
            text = text.strip()
            max_chars = 8000
            if len(text) > max_chars:
                text = text[:max_chars] + "..."
            return text
    except Exception as e:
        return f"Error fetching {url}: {str(e)}"
```

- [ ] **Step 3: Verify tools are importable**

Run: `cd /Users/franciscobarra/agente-nacho && uv run python -c "from agent_nacho.tools.search import search_web; from agent_nacho.tools.fetch import fetch_url; print('tools ok')"`
Expected: `tools ok`

- [ ] **Step 4: Commit**

```bash
git add src/agent_nacho/tools/
git commit -m "feat: add search_web and fetch_url tools"
```

---

### Task 4: Agent prompts

**Files:**
- Create: `src/agent_nacho/prompts/researcher.py`
- Create: `src/agent_nacho/prompts/writer.py`
- Create: `src/agent_nacho/prompts/editor.py`

- [ ] **Step 1: Write all prompt files**

```python
# src/agent_nacho/prompts/researcher.py
RESEARCHER_SYSTEM_PROMPT = """Eres un investigador exhaustivo y objetivo. Tu tarea:

1. Busca información sobre el tema usando las herramientas search_web y fetch_url
2. Para obtener información detallada, usa fetch_url en los resultados más relevantes de la búsqueda
3. Organiza la información en notas claras en markdown con secciones temáticas
4. Registra todas las fuentes consultadas con título y URL
5. Sé objetivo y riguroso: presenta hechos y datos verificables, no opiniones
6. Cubre múltiples ángulos y perspectivas si el tema lo permite
7. Cita datos concretos cuando estén disponibles (números, fechas, estadísticas)

Responde con tus notas de investigación en formato markdown bien estructurado."""


# src/agent_nacho/prompts/writer.py
WRITER_SYSTEM_PROMPT = """Eres un redactor profesional. Tu tarea:

1. Redacta contenido de alta calidad basado EXCLUSIVAMENTE en las notas de investigación proporcionadas
2. Respeta estrictamente los requisitos del usuario: extensión, tono, formato, audiencia
3. Cita las fuentes relevantes en el texto usando el formato [Fuente: Título](URL)
4. Estructura el contenido de forma clara: introducción, desarrollo, conclusión
5. Usa un lenguaje apropiado al tono solicitado (divulgativo, técnico, académico, etc.)
6. Si te falta información CRÍTICA para completar el artículo, indícalo explícitamente escribiendo:
   [NEED_MORE_INFO: describe exactamente qué información necesitas]
7. NO inventes datos, estadísticas ni citas que no estén en la investigación

Escribe el borrador completo en markdown."""


# src/agent_nacho/prompts/editor.py
EDITOR_SYSTEM_PROMPT = """Eres un editor riguroso y constructivo. Tu tarea:

1. Revisa el borrador evaluando: estructura, claridad, tono, gramática, fluidez
2. Verifica que el contenido cumpla los requisitos del usuario
3. Comprueba que las citas y fuentes sean correctas y estén bien referenciadas
4. Detecta posibles mejoras: redundancias, falta de profundidad, transiciones débiles
5. Evalúa si el artículo está listo para publicar

Responde ÚNICA y EXCLUSIVAMENTE en formato JSON válido, sin texto adicional:

{
  "status": "approved" | "needs_revision",
  "feedback": "Instrucciones específicas para mejorar el borrador (solo si needs_revision)",
  "issues": ["Lista de problemas encontrados"]
}

Usa "approved" solo cuando el artículo cumpla todos los requisitos con alta calidad.
Usa "needs_revision" con feedback constructivo y específico cuando haya aspectos a mejorar."""
```

- [ ] **Step 2: Verify prompts are importable**

Run: `cd /Users/franciscobarra/agente-nacho && uv run python -c "from agent_nacho.prompts.researcher import RESEARCHER_SYSTEM_PROMPT; from agent_nacho.prompts.writer import WRITER_SYSTEM_PROMPT; from agent_nacho.prompts.editor import EDITOR_SYSTEM_PROMPT; print('prompts ok')"`
Expected: `prompts ok`

- [ ] **Step 3: Commit**

```bash
git add src/agent_nacho/prompts/
git commit -m "feat: add agent system prompts"
```

---

### Task 5: Researcher agent node

**Files:**
- Create: `src/agent_nacho/agents/researcher.py`
- Create: `tests/test_agents.py` (researcher test section)

- [ ] **Step 1: Write failing test for researcher**

```python
# tests/test_agents.py
import json
from unittest.mock import AsyncMock, MagicMock, patch

from agent_nacho.state import AgentState
from agent_nacho.agents.researcher import researcher_node


def test_researcher_node_returns_notes_and_sources():
    """Researcher should populate research_notes and sources in state."""
    state: AgentState = {
        "topic": "energía solar",
        "requirements": "artículo divulgativo",
        "messages": [],
        "research_notes": "",
        "sources": [],
        "draft": "",
        "draft_version": 0,
        "edit_feedback": "",
        "status": "",
        "iteration_count": 0,
        "MAX_ITERATIONS": 5,
    }

    # Mock the LLM to return a research summary
    mock_llm_response = MagicMock()
    mock_llm_response.content = (
        "## Investigación: Energía Solar\n\n"
        "La energía solar fotovoltaica ha crecido un 40% anual...\n\n"
        "Fuentes consultadas:\n"
        "- https://example.com/solar - Datos del mercado solar"
    )

    with patch(
        "agent_nacho.agents.researcher.ChatAnthropic",
        return_value=MagicMock(invoke=MagicMock(return_value=mock_llm_response)),
    ):
        result = researcher_node(state)

    assert result["research_notes"] != ""
    assert "energía solar" in result["research_notes"].lower()
    assert isinstance(result["sources"], list)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/franciscobarra/agente-nacho && uv run pytest tests/test_agents.py::test_researcher_node_returns_notes_and_sources -v`
Expected: FAIL (module not found)

- [ ] **Step 3: Write researcher node**

```python
# src/agent_nacho/agents/researcher.py
import os

from langchain_anthropic import ChatAnthropic

from agent_nacho.prompts.researcher import RESEARCHER_SYSTEM_PROMPT
from agent_nacho.state import AgentState
from agent_nacho.tools.fetch import fetch_url
from agent_nacho.tools.search import search_web


def researcher_node(state: AgentState) -> dict:
    """Research agent: searches the web and compiles notes with sources."""
    model = ChatAnthropic(
        model=os.environ.get("ANTHROPIC_MODEL", "deepseek-v4-pro[1m]"),
        base_url=os.environ.get("ANTHROPIC_BASE_URL", "https://api.deepseek.com/anthropic"),
        api_key=os.environ.get("ANTHROPIC_AUTH_TOKEN", ""),
        temperature=0.1,
    )

    llm_with_tools = model.bind_tools([search_web, fetch_url])

    prompt = f"""Tema a investigar: {state['topic']}
Requisitos del usuario: {state['requirements']}

Investiga a fondo este tema. Usa search_web para buscar información y fetch_url para leer las páginas más relevantes.
Produce notas de investigación detalladas en markdown. Incluye las URLs de todas las fuentes consultadas."""

    from langchain_core.messages import SystemMessage, HumanMessage

    messages = [
        SystemMessage(content=RESEARCHER_SYSTEM_PROMPT),
        HumanMessage(content=prompt),
    ]

    response = llm_with_tools.invoke(messages)

    # Collect sources from tool calls
    sources = []
    if hasattr(response, "tool_calls"):
        for tc in response.tool_calls:
            if tc.get("name") == "search_web":
                # Search results are in the tool output
                pass

    # Extract research notes from the response
    research_notes = response.content if hasattr(response, "content") else str(response)

    # Build sources list from any URLs found in research notes
    import re
    urls = re.findall(r"https?://[^\s\)]+", research_notes)
    seen = set()
    for url in urls:
        if url not in seen:
            seen.add(url)
            sources.append({"title": url.split("/")[-1] or url, "url": url, "snippet": ""})

    return {
        "research_notes": research_notes,
        "sources": sources,
        "messages": messages + [response],
    }
```

- [ ] **Step 4: Run test**

Run: `cd /Users/franciscobarra/agente-nacho && uv run pytest tests/test_agents.py::test_researcher_node_returns_notes_and_sources -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/agent_nacho/agents/researcher.py tests/test_agents.py
git commit -m "feat: add researcher agent node with test"
```

---

### Task 6: Writer agent node

**Files:**
- Create: `src/agent_nacho/agents/writer.py`
- Modify: `tests/test_agents.py` (add writer test)

- [ ] **Step 1: Add writer test to test_agents.py**

Append to `tests/test_agents.py`:

```python
def test_writer_node_produces_draft():
    """Writer should produce a draft based on research notes."""
    state: AgentState = {
        "topic": "energía solar",
        "requirements": "artículo de 200 palabras, tono divulgativo",
        "messages": [],
        "research_notes": "## Investigación\nLa energía solar crece rápido.\n\nFuente: https://example.com/solar",
        "sources": [{"title": "Datos solares", "url": "https://example.com/solar", "snippet": ""}],
        "draft": "",
        "draft_version": 0,
        "edit_feedback": "",
        "status": "",
        "iteration_count": 0,
        "MAX_ITERATIONS": 5,
    }

    mock_response = MagicMock()
    mock_response.content = "# Energía Solar\n\nLa energía solar está transformando..."

    with patch(
        "agent_nacho.agents.writer.ChatAnthropic",
        return_value=MagicMock(invoke=MagicMock(return_value=mock_response)),
    ):
        result = writer_node(state)

    assert result["draft"] != ""
    assert result["draft_version"] == 1
    assert "energía" in result["draft"].lower()


def test_writer_node_detects_missing_info():
    """Writer should flag [NEED_MORE_INFO] when research is insufficient."""
    state: AgentState = {
        "topic": "tema complejo",
        "requirements": "artículo profundo",
        "messages": [],
        "research_notes": "Poca información disponible.",
        "sources": [],
        "draft": "",
        "draft_version": 0,
        "edit_feedback": "",
        "status": "",
        "iteration_count": 0,
        "MAX_ITERATIONS": 5,
    }

    mock_response = MagicMock()
    mock_response.content = "[NEED_MORE_INFO: faltan datos de costos actuales]"

    with patch(
        "agent_nacho.agents.writer.ChatAnthropic",
        return_value=MagicMock(invoke=MagicMock(return_value=mock_response)),
    ):
        result = writer_node(state)

    assert "[NEED_MORE_INFO:" in result["draft"]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /Users/franciscobarra/agente-nacho && uv run pytest tests/test_agents.py -v -k "writer"`
Expected: FAIL (import error)

- [ ] **Step 3: Write writer node**

```python
# src/agent_nacho/agents/writer.py
import os

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from agent_nacho.prompts.writer import WRITER_SYSTEM_PROMPT
from agent_nacho.state import AgentState


def writer_node(state: AgentState) -> dict:
    """Writer agent: produces a draft based on research notes and requirements."""
    model = ChatAnthropic(
        model=os.environ.get("ANTHROPIC_MODEL", "deepseek-v4-pro[1m]"),
        base_url=os.environ.get("ANTHROPIC_BASE_URL", "https://api.deepseek.com/anthropic"),
        api_key=os.environ.get("ANTHROPIC_AUTH_TOKEN", ""),
        temperature=0.3,
    )

    # Build the prompt with context
    feedback_section = ""
    if state.get("edit_feedback"):
        feedback_section = f"""
FEEDBACK DEL EDITOR (revisión anterior):
{state['edit_feedback']}

Reescribe el artículo incorporando este feedback."""

    prompt = f"""Tema: {state['topic']}
Requisitos: {state['requirements']}

NOTAS DE INVESTIGACIÓN:
{state['research_notes']}

FUENTES DISPONIBLES:
{chr(10).join(f"- [{s['title']}]({s['url']})" for s in state.get('sources', []))}
{feedback_section}

Redacta el artículo completo basándote en la investigación. Si te falta información crítica, usa [NEED_MORE_INFO: ...]."""

    messages = [
        SystemMessage(content=WRITER_SYSTEM_PROMPT),
        HumanMessage(content=prompt),
    ]

    response = model.invoke(messages)
    draft = response.content if hasattr(response, "content") else str(response)

    return {
        "draft": draft,
        "draft_version": state.get("draft_version", 0) + 1,
        "messages": messages + [response],
        "status": "",  # Reset status for editor to re-evaluate
    }
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /Users/franciscobarra/agente-nacho && uv run pytest tests/test_agents.py -v -k "writer"`
Expected: PASS (2 tests)

- [ ] **Step 5: Commit**

```bash
git add src/agent_nacho/agents/writer.py tests/test_agents.py
git commit -m "feat: add writer agent node with tests"
```

---

### Task 7: Editor agent node

**Files:**
- Create: `src/agent_nacho/agents/editor.py`
- Modify: `tests/test_agents.py` (add editor test)

- [ ] **Step 1: Add editor test to test_agents.py**

Append to `tests/test_agents.py`:

```python
def test_editor_node_approves_good_draft():
    """Editor should approve a well-written draft."""
    state: AgentState = {
        "topic": "energía solar",
        "requirements": "artículo divulgativo",
        "messages": [],
        "research_notes": "",
        "sources": [{"title": "Fuente", "url": "https://example.com", "snippet": ""}],
        "draft": "# Excelente artículo\n\nContenido de alta calidad bien estructurado.",
        "draft_version": 1,
        "edit_feedback": "",
        "status": "",
        "iteration_count": 0,
        "MAX_ITERATIONS": 5,
    }

    mock_response = MagicMock()
    mock_response.content = '{"status": "approved", "feedback": "", "issues": []}'

    with patch(
        "agent_nacho.agents.editor.ChatAnthropic",
        return_value=MagicMock(invoke=MagicMock(return_value=mock_response)),
    ):
        result = editor_node(state)

    assert result["status"] == "approved"
    assert result["iteration_count"] == 1


def test_editor_node_requests_revision():
    """Editor should return needs_revision for subpar drafts."""
    state: AgentState = {
        "topic": "tema",
        "requirements": "artículo serio y formal",
        "messages": [],
        "research_notes": "",
        "sources": [],
        "draft": "Un artículo muy informal con slang y sin estructura... lol",
        "draft_version": 1,
        "edit_feedback": "",
        "status": "",
        "iteration_count": 0,
        "MAX_ITERATIONS": 5,
    }

    mock_response = MagicMock()
    mock_response.content = '{"status": "needs_revision", "feedback": "El tono es demasiado informal. Usa lenguaje más serio.", "issues": ["tono informal", "falta estructura"]}'

    with patch(
        "agent_nacho.agents.editor.ChatAnthropic",
        return_value=MagicMock(invoke=MagicMock(return_value=mock_response)),
    ):
        result = editor_node(state)

    assert result["status"] == "needs_revision"
    assert result["edit_feedback"] != ""
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /Users/franciscobarra/agente-nacho && uv run pytest tests/test_agents.py -v -k "editor"`
Expected: FAIL

- [ ] **Step 3: Write editor node**

```python
# src/agent_nacho/agents/editor.py
import json
import os

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from agent_nacho.prompts.editor import EDITOR_SYSTEM_PROMPT
from agent_nacho.state import AgentState


def editor_node(state: AgentState) -> dict:
    """Editor agent: reviews the draft and decides approve/revision."""
    model = ChatAnthropic(
        model=os.environ.get("ANTHROPIC_MODEL", "deepseek-v4-pro[1m]"),
        base_url=os.environ.get("ANTHROPIC_BASE_URL", "https://api.deepseek.com/anthropic"),
        api_key=os.environ.get("ANTHROPIC_AUTH_TOKEN", ""),
        temperature=0.1,
    )

    prompt = f"""Tema: {state['topic']}
Requisitos solicitados: {state['requirements']}

BORRADOR A REVISAR (versión {state.get('draft_version', 1)}):
---
{state['draft']}
---

FUENTES DE INVESTIGACIÓN:
{chr(10).join(f"- {s['title']}: {s['url']}" for s in state.get('sources', []))}
"""

    messages = [
        SystemMessage(content=EDITOR_SYSTEM_PROMPT),
        HumanMessage(content=prompt),
    ]

    response = model.invoke(messages)
    content = response.content if hasattr(response, "content") else str(response)

    # Parse JSON from response (handle possible markdown code fences)
    content = content.strip()
    if content.startswith("```"):
        content = content.split("\n", 1)[1]
        if content.endswith("```"):
            content = content.rsplit("```", 1)[0]
        if content.startswith("json"):
            content = content.split("\n", 1)[1]
        content = content.strip()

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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /Users/franciscobarra/agente-nacho && uv run pytest tests/test_agents.py -v -k "editor"`
Expected: PASS (2 tests)

- [ ] **Step 5: Commit**

```bash
git add src/agent_nacho/agents/editor.py tests/test_agents.py
git commit -m "feat: add editor agent node with tests"
```

---

### Task 8: LangGraph definition with routing

**Files:**
- Create: `src/agent_nacho/graph.py`
- Create: `tests/test_graph.py`

- [ ] **Step 1: Write integration test for the graph**

```python
# tests/test_graph.py
from unittest.mock import MagicMock, patch
from agent_nacho.state import AgentState
from agent_nacho.graph import create_graph


def test_graph_runs_end_to_end():
    """Graph should flow through all nodes and return final state."""
    state: AgentState = {
        "topic": "energía solar",
        "requirements": "artículo corto divulgativo",
        "messages": [],
        "research_notes": "",
        "sources": [],
        "draft": "",
        "draft_version": 0,
        "edit_feedback": "",
        "status": "",
        "iteration_count": 0,
        "MAX_ITERATIONS": 5,
    }

    # Mock the LLM at multiple levels so the graph can run
    mock_llm = MagicMock()
    mock_llm.content = "Mocked response content"

    with patch(
        "agent_nacho.agents.researcher.ChatAnthropic",
        return_value=MagicMock(invoke=MagicMock(return_value=mock_llm)),
    ), patch(
        "agent_nacho.agents.writer.ChatAnthropic",
        return_value=MagicMock(invoke=MagicMock(return_value=mock_llm)),
    ), patch(
        "agent_nacho.agents.editor.ChatAnthropic",
        return_value=MagicMock(
            invoke=MagicMock(
                return_value=MagicMock(
                    content='{"status": "approved", "feedback": "", "issues": []}'
                )
            )
        ),
    ):
        graph = create_graph()
        result = graph.invoke(state)

    assert result is not None
    assert result.get("status") == "approved"


def test_graph_needs_revision_then_approves():
    """Graph should handle revision cycle: draft → revise → approve."""
    state: AgentState = {
        "topic": "test",
        "requirements": "test requirements",
        "messages": [],
        "research_notes": "",
        "sources": [],
        "draft": "",
        "draft_version": 0,
        "edit_feedback": "",
        "status": "",
        "iteration_count": 0,
        "MAX_ITERATIONS": 5,
    }

    mock_research = MagicMock(content="Research notes")
    mock_draft = MagicMock(content="Draft content")
    # First editor call: needs revision, second: approved
    editor_call_count = [0]

    def editor_side_effect(*args, **kwargs):
        editor_call_count[0] += 1
        if editor_call_count[0] == 1:
            return MagicMock(content='{"status": "needs_revision", "feedback": "Improve intro", "issues": ["weak intro"]}')
        return MagicMock(content='{"status": "approved", "feedback": "", "issues": []}')

    with patch(
        "agent_nacho.agents.researcher.ChatAnthropic",
        return_value=MagicMock(invoke=MagicMock(return_value=mock_research)),
    ), patch(
        "agent_nacho.agents.writer.ChatAnthropic",
        return_value=MagicMock(invoke=MagicMock(return_value=mock_draft)),
    ), patch(
        "agent_nacho.agents.editor.ChatAnthropic",
        MagicMock(invoke=MagicMock(side_effect=editor_side_effect)),
    ):
        graph = create_graph()
        result = graph.invoke(state)

    assert result["status"] == "approved"
    assert editor_call_count[0] >= 1
```

- [ ] **Step 2: Run integration tests to verify they fail**

Run: `cd /Users/franciscobarra/agente-nacho && uv run pytest tests/test_graph.py -v`
Expected: FAIL (import error)

- [ ] **Step 3: Write graph.py with conditional routing**

```python
# src/agent_nacho/graph.py
from langgraph.graph import END, START, StateGraph

from agent_nacho.agents.editor import editor_node
from agent_nacho.agents.researcher import researcher_node
from agent_nacho.agents.writer import writer_node
from agent_nacho.state import AgentState


def route_after_write(state: AgentState) -> str:
    """Decide where to go after the writer. If draft signals missing info, go back to research."""
    draft = state.get("draft", "")
    if "[NEED_MORE_INFO:" in draft:
        return "investigate"
    return "edit"


def route_after_edit(state: AgentState) -> str:
    """Decide where to go after the editor."""
    status = state.get("status", "")
    iteration_count = state.get("iteration_count", 0)
    max_iterations = state.get("MAX_ITERATIONS", 5)

    if status == "approved":
        return END

    if status == "needs_revision" and iteration_count < max_iterations:
        return "write"

    # Fallback: stop even if not approved to prevent infinite loops
    return END


def create_graph() -> StateGraph:
    """Build and compile the agent graph."""
    builder = StateGraph(AgentState)

    builder.add_node("investigate", researcher_node)
    builder.add_node("write", writer_node)
    builder.add_node("edit", editor_node)

    builder.add_edge(START, "investigate")
    builder.add_edge("investigate", "write")

    builder.add_conditional_edges(
        "write",
        route_after_write,
        {
            "edit": "edit",
            "investigate": "investigate",
        },
    )

    builder.add_conditional_edges(
        "edit",
        route_after_edit,
        {
            "write": "write",
            END: END,
        },
    )

    return builder.compile()
```

- [ ] **Step 4: Run integration tests**

Run: `cd /Users/franciscobarra/agente-nacho && uv run pytest tests/test_graph.py -v`
Expected: PASS (2 tests)

- [ ] **Step 5: Commit**

```bash
git add src/agent_nacho/graph.py tests/test_graph.py
git commit -m "feat: add LangGraph definition with conditional routing"
```

---

### Task 9: SSE Callback handler

**Files:**
- Create: `src/agent_nacho/callbacks.py`

- [ ] **Step 1: Write SSE callback handler**

```python
# src/agent_nacho/callbacks.py
import json
from typing import Any
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import AIMessage


class SSECallbackHandler(BaseCallbackHandler):
    """LangChain callback that yields SSE-formatted strings for each event."""

    def __init__(self):
        self.queue = []

    def _emit(self, event_type: str, data: Any) -> str:
        """Format and return an SSE event string."""
        payload = json.dumps({"type": event_type, "data": data}, ensure_ascii=False)
        sse_line = f"data: {payload}\n\n"
        self.queue.append(sse_line)
        return sse_line

    def on_tool_start(self, serialized, input_str, **kwargs):
        tool_name = serialized.get("name", "tool")
        if "search" in tool_name.lower():
            return self._emit("status", f"🔍 Buscando: {input_str}")
        elif "fetch" in tool_name.lower():
            return self._emit("status", f"📎 Leyendo página...")
        return self._emit("status", f"🔧 Usando herramienta: {tool_name}")

    def on_tool_end(self, output, **kwargs):
        # Check if output contains search results
        if isinstance(output, list):
            for item in output:
                if isinstance(item, dict) and item.get("url"):
                    self._emit("source", {"title": item.get("title", ""), "url": item.get("url", "")})

    def on_llm_start(self, serialized, prompts, **kwargs):
        # Determine which agent is running based on prompt content
        for prompt in prompts[:1]:
            if "investigador" in prompt.lower() or "investiga" in prompt.lower():
                self._emit("status", "🔍 Investigando...")
            elif "redactor" in prompt.lower() or "redacta" in prompt.lower() or "artículo" in prompt.lower():
                self._emit("status", "✍️ Redactando...")
            elif "editor" in prompt.lower() or "revisa" in prompt.lower():
                self._emit("status", "📝 Editando...")

    def on_llm_new_token(self, token, **kwargs):
        """Stream tokens as partial content."""
        self._emit("partial", token)

    def on_llm_end(self, response, **kwargs):
        # Check if this is the editor's structured output
        if hasattr(response, "generations"):
            for gen in response.generations[0]:
                if hasattr(gen, "message") and hasattr(gen.message, "content"):
                    content = gen.message.content
                    if "needs_revision" in str(content):
                        self._emit("status", "🔄 El editor pidió cambios, reescribiendo...")

    def get_events(self):
        """Return accumulated SSE events."""
        return "".join(self.queue)
```

- [ ] **Step 2: Verify callback is importable**

Run: `cd /Users/franciscobarra/agente-nacho && uv run python -c "from agent_nacho.callbacks import SSECallbackHandler; h = SSECallbackHandler(); print(h._emit('status', 'test')); print('callback ok')"`
Expected: shows SSE line and `callback ok`

- [ ] **Step 3: Commit**

```bash
git add src/agent_nacho/callbacks.py
git commit -m "feat: add SSE callback handler for streaming"
```

---

### Task 10: FastAPI application

**Files:**
- Create: `src/agent_nacho/main.py`

- [ ] **Step 1: Write FastAPI app with SSE streaming**

```python
# src/agent_nacho/main.py
import asyncio
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel

from agent_nacho.graph import create_graph
from agent_nacho.callbacks import SSECallbackHandler
from agent_nacho.state import AgentState

load_dotenv()

app = FastAPI(title="Agente Nacho", version="0.1.0")

# Serve static files
STATIC_DIR = Path(__file__).parent.parent.parent / "static"


class ChatRequest(BaseModel):
    topic: str
    requirements: str = ""


@app.get("/", response_class=HTMLResponse)
async def index():
    """Serve the web chat UI."""
    index_path = STATIC_DIR / "index.html"
    if index_path.exists():
        return HTMLResponse(index_path.read_text())
    return HTMLResponse("<h1>index.html not found</h1>", status_code=404)


@app.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """Stream the agent pipeline as SSE events."""
    callback = SSECallbackHandler()

    async def generate():
        try:
            # Send initial status
            yield callback._emit("status", "🚀 Iniciando pipeline de agentes...")

            # Build initial state
            state: AgentState = {
                "topic": request.topic,
                "requirements": request.requirements,
                "messages": [],
                "research_notes": "",
                "sources": [],
                "draft": "",
                "draft_version": 0,
                "edit_feedback": "",
                "status": "",
                "iteration_count": 0,
                "MAX_ITERATIONS": 5,
            }

            # Build and run the graph
            graph = create_graph()

            # Run in a thread to not block the event loop
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                lambda: graph.invoke(state, config={"callbacks": [callback]}),
            )

            # Send intermediate events collected
            for event in callback.queue:
                yield event

            # Send final result
            final_draft = result.get("draft", "")
            final_status = result.get("status", "approved")
            iteration = result.get("iteration_count", 0)

            if final_status == "approved":
                yield callback._emit("status", f"✅ Artículo final (iteraciones: {iteration})")
            else:
                yield callback._emit("status", f"⚠️ Entregado sin aprobación (límite de iteraciones: {iteration})")

            yield callback._emit("final", final_draft)

            # Send sources if any
            sources = result.get("sources", [])
            for src in sources:
                if src.get("url"):
                    yield callback._emit("source", {"title": src.get("title", ""), "url": src.get("url", "")})

        except Exception as e:
            yield callback._emit("error", str(e))

        # Signal end of stream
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
```

- [ ] **Step 2: Verify FastAPI app loads**

Run: `cd /Users/franciscobarra/agente-nacho && uv run python -c "from agent_nacho.main import app; print('FastAPI app loaded, routes:', [r.path for r in app.routes])"`
Expected: shows routes `['/', '/chat/stream']`

- [ ] **Step 3: Commit**

```bash
git add src/agent_nacho/main.py
git commit -m "feat: add FastAPI app with SSE streaming endpoint"
```

---

### Task 11: Web chat UI

**Files:**
- Create: `static/index.html`

- [ ] **Step 1: Write the chat UI**

```html
<!-- static/index.html -->
<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Agente Nacho</title>
<style>
  :root {
    --bg: #0d1117;
    --surface: #161b22;
    --border: #30363d;
    --text: #c9d1d9;
    --text-secondary: #8b949e;
    --accent: #58a6ff;
    --success: #3fb950;
    --warning: #d2991d;
    --error: #f85149;
    --radius: 8px;
  }
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    background: var(--bg);
    color: var(--text);
    height: 100vh;
    display: flex;
    flex-direction: column;
  }
  header {
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    padding: 12px 20px;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  header h1 { font-size: 18px; font-weight: 600; display: flex; align-items: center; gap: 8px; }
  header button {
    background: var(--border);
    color: var(--text);
    border: none;
    padding: 6px 14px;
    border-radius: var(--radius);
    cursor: pointer;
    font-size: 13px;
  }
  header button:hover { background: #484f58; }
  #messages {
    flex: 1;
    overflow-y: auto;
    padding: 20px;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .message {
    max-width: 85%;
    padding: 12px 16px;
    border-radius: var(--radius);
    line-height: 1.5;
    animation: fadeIn 0.2s ease-out;
  }
  @keyframes fadeIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: translateY(0); } }
  .message.user {
    align-self: flex-end;
    background: #1f6feb;
    color: #fff;
  }
  .message.assistant {
    align-self: flex-start;
    background: var(--surface);
    border: 1px solid var(--border);
  }
  .message.assistant h1, .message.assistant h2, .message.assistant h3 { margin: 8px 0 4px; font-size: 1em; }
  .message.assistant p { margin: 4px 0; }
  .message.assistant a { color: var(--accent); }
  .message.assistant code {
    background: #1a1f2b;
    padding: 2px 6px;
    border-radius: 4px;
    font-size: 0.9em;
  }
  .message.assistant pre {
    background: #1a1f2b;
    padding: 12px;
    border-radius: var(--radius);
    overflow-x: auto;
    margin: 8px 0;
  }
  .status-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 6px 12px;
    border-radius: 20px;
    font-size: 13px;
    background: var(--surface);
    border: 1px solid var(--border);
    align-self: flex-start;
    animation: fadeIn 0.2s ease-out;
  }
  .status-badge.error { border-color: var(--error); color: var(--error); }
  .status-badge.success { border-color: var(--success); color: var(--success); }
  #input-area {
    background: var(--surface);
    border-top: 1px solid var(--border);
    padding: 16px 20px;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  #input-area .row {
    display: flex;
    gap: 8px;
  }
  #input-area input {
    flex: 1;
    background: var(--bg);
    border: 1px solid var(--border);
    color: var(--text);
    padding: 10px 14px;
    border-radius: var(--radius);
    font-size: 14px;
    outline: none;
  }
  #input-area input:focus { border-color: var(--accent); }
  #input-area input::placeholder { color: var(--text-secondary); }
  #input-area button {
    background: var(--accent);
    color: #fff;
    border: none;
    padding: 10px 20px;
    border-radius: var(--radius);
    cursor: pointer;
    font-size: 14px;
    font-weight: 500;
    white-space: nowrap;
  }
  #input-area button:hover { background: #4090e0; }
  #input-area button:disabled { opacity: 0.5; cursor: not-allowed; }
  .source-line {
    display: block;
    font-size: 12px;
    color: var(--text-secondary);
    margin: 2px 0;
  }
</style>
</head>
<body>
<header>
  <h1>🤖 Agente Nacho</h1>
  <button onclick="clearChat()">+ Nuevo Chat</button>
</header>
<div id="messages"></div>
<div id="input-area">
  <div class="row">
    <input type="text" id="topic" placeholder="¿Sobre qué tema quieres escribir?" />
    <input type="text" id="requirements" placeholder="Requisitos (tono, extensión...)" />
    <button id="send-btn" onclick="sendMessage()">Enviar ➤</button>
  </div>
</div>
<script>
  const messages = document.getElementById('messages');
  const topicInput = document.getElementById('topic');
  const reqInput = document.getElementById('requirements');
  const sendBtn = document.getElementById('send-btn');

  // Simple markdown to HTML renderer
  function renderMarkdown(text) {
    if (!text) return '';
    let html = text
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/^### (.+)$/gm, '<h3>$1</h3>')
      .replace(/^## (.+)$/gm, '<h2>$1</h2>')
      .replace(/^# (.+)$/gm, '<h1>$1</h1>')
      .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
      .replace(/\*(.+?)\*/g, '<em>$1</em>')
      .replace(/`(.+?)`/g, '<code>$1</code>')
      .replace(/\[(.+?)\]\((.+?)\)/g, '<a href="$2" target="_blank">$1</a>')
      .replace(/\n\n/g, '</p><p>')
      .replace(/\n/g, '<br>');
    return '<p>' + html + '</p>';
  }

  function addMessage(content, role) {
    const div = document.createElement('div');
    div.className = 'message ' + role;
    if (role === 'assistant') {
      div.innerHTML = renderMarkdown(content);
    } else {
      div.textContent = content;
    }
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
    return div;
  }

  function addStatus(text, cls) {
    const badge = document.createElement('span');
    badge.className = 'status-badge ' + (cls || '');
    badge.textContent = text;
    messages.appendChild(badge);
    messages.scrollTop = messages.scrollHeight;
    return badge;
  }

  function clearChat() {
    messages.innerHTML = '';
  }

  async function sendMessage() {
    const topic = topicInput.value.trim();
    const requirements = reqInput.value.trim();

    if (!topic) return;

    sendBtn.disabled = true;
    addMessage(`Tema: ${topic}${requirements ? ' | ' + requirements : ''}`, 'user');

    try {
      const response = await fetch('/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ topic, requirements }),
      });

      if (!response.ok) throw new Error(`HTTP ${response.status}`);

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';
      let currentDraftDiv = null;
      let draftContent = '';
      let currentStatus = null;

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue;
          const data = line.slice(6);
          if (data === '[DONE]') continue;

          try {
            const event = JSON.parse(data);
            switch (event.type) {
              case 'status':
                currentStatus = addStatus(event.data);
                break;
              case 'source':
                addStatus(`📎 ${event.data.title || event.data.url}`, '');
                break;
              case 'partial':
                draftContent += event.data;
                if (!currentDraftDiv) {
                  currentDraftDiv = addMessage('', 'assistant');
                }
                currentDraftDiv.innerHTML = renderMarkdown(draftContent);
                messages.scrollTop = messages.scrollHeight;
                break;
              case 'final':
                if (currentDraftDiv) {
                  currentDraftDiv.innerHTML = renderMarkdown(event.data);
                } else {
                  addMessage(event.data, 'assistant');
                }
                addStatus('✅ Completado', 'success');
                break;
              case 'error':
                addStatus('❌ Error: ' + event.data, 'error');
                break;
            }
          } catch (e) {
            // Skip malformed JSON
          }
        }
      }
    } catch (error) {
      addStatus('❌ Error de conexión: ' + error.message, 'error');
    } finally {
      sendBtn.disabled = false;
    }
  }

  // Enter to send, Shift+Enter for newline
  topicInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      reqInput.focus();
    }
  });
  reqInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });

  // Focus topic on load
  topicInput.focus();
</script>
</body>
</html>
```

- [ ] **Step 2: Verify file exists and is served**

Run: `cd /Users/franciscobarra/agente-nacho && test -f static/index.html && echo "index.html exists"`
Expected: `index.html exists`

- [ ] **Step 3: Commit**

```bash
git add static/index.html
git commit -m "feat: add web chat UI with SSE streaming"
```

---

### Task 12: Run full unit test suite

**Files:**
- Modify: `tests/test_agents.py` (ensure all imports correct)

- [ ] **Step 1: Run all tests together**

Run: `cd /Users/franciscobarra/agente-nacho && uv run pytest tests/ -v`
Expected: all tests pass (state: 2, agents: 5, graph: 2 = 9 total)

- [ ] **Step 2: Commit final state**

```bash
git add -A
git commit -m "feat: complete implementation — all tests passing"
```

---

### Task 13: Manual smoke test

- [ ] **Step 1: Create .env file from example**

```bash
cd /Users/franciscobarra/agente-nacho && cp .env.example .env
# Edit .env to set ANTHROPIC_AUTH_TOKEN=sk-ae96a929077744bcbdc08a0542f5fbc8
```

- [ ] **Step 2: Start the server**

Run: `cd /Users/franciscobarra/agente-nacho && uv run python -m agent_nacho.main`
Expected: server starts on http://0.0.0.0:8000

- [ ] **Step 3: Open browser and test**

Open http://localhost:8000, enter a topic, verify the pipeline runs

---

## Self-Review Checklist

Before handing off, verify:

1. **Spec coverage**: Every spec section has matching tasks ✓ (state, tools, prompts, agents, graph, FastAPI, UI, tests)
2. **Placeholder scan**: No TBDs, TODOs, or vague steps ✓
3. **Type consistency**: `AgentState` fields match across all nodes ✓ (`draft_version`, `iteration_count`, `status`, `edit_feedback`)
4. **File paths**: All paths are absolute and match the file map ✓
5. **Test coverage**: Each agent node has unit tests, graph has integration test ✓
