# Diseño: Agente Nacho — Sistema Multi-Agente con LangGraph

## Fecha
2026-06-14

## Resumen

Sistema multi-agente con LangGraph que implementa un pipeline de investigación → redacción → edición con iteraciones condicionales. El usuario define tema y requisitos; tres agentes (investigador con acceso a internet, redactor, editor) colaboran para producir contenido de calidad. FastAPI sirve la API de streaming SSE y un chat web.

## Stack

- **Runtime**: Python 3.12+ (gestionado con `uv`)
- **Orquestación**: LangGraph (`langgraph`, `langchain-core`)
- **LLM**: `langchain-anthropic` apuntando a `https://api.deepseek.com/anthropic`
- **Modelos**: `deepseek-v4-pro[1m]` (agentes), `deepseek-v4-flash` (tareas ligeras)
- **Búsqueda**: `duckduckgo-search` (sin API key)
- **HTTP fetch**: `httpx`
- **Servidor**: FastAPI + uvicorn (SSE para streaming)
- **Frontend**: HTML/CSS vanilla servido como estático

## Arquitectura

### Pipeline con iteración (Enfoque B)

```
Usuario → Investigador → Redactor → Editor → Resultado
              ↑              ↑  ↓         │
              └── need_more? ┘  └─ revise?─┘
```

- LangGraph `StateGraph` con 3 nodos principales
- Condiciones de ruteo entre nodos (implementadas como funciones condicionales en `graph.py`):
  - `editor.status == "approved"` → `END`
  - `editor.status == "needs_revision"` AND `iteration_count < MAX_ITERATIONS` → `write`
  - `editor.status == "needs_revision"` AND `iteration_count >= MAX_ITERATIONS` → `END`
  - El router chequea si `writer.draft` contiene el string `[NEED_MORE_INFO:` → `investigate`
  - en caso normal → `edit`
- `MAX_ITERATIONS = 5` para evitar loops infinitos
- **Streaming SSE**: cada nodo del grafo usa `langchain.callbacks.BaseCallbackHandler` para emitir eventos (`on_tool_start`, `on_llm_start`, `on_llm_end`, `on_llm_new_token`). `main.py` envuelve estos callbacks y los traduce a eventos SSE para el frontend.

### State (LangGraph)

```python
class AgentState(TypedDict):
    topic: str
    requirements: str
    messages: Annotated[list, add_messages]
    research_notes: str
    sources: list[dict]          # [{title, url, snippet}]
    draft: str
    draft_version: int
    edit_feedback: str
    status: str                   # "approved" | "needs_revision"
    iteration_count: int
    MAX_ITERATIONS: int
```

### Agentes

#### 1. Investigador (researcher.py)
- **Prompt**: investigador exhaustivo, objetivo, sin opiniones
- **Herramientas**: `duckduckgo_search(query, max_results)`, `fetch_url(url)`
- **Input**: `topic` + `requirements`
- **Output**: `research_notes` (markdown) + `sources[]`
- **Modelo**: `deepseek-v4-pro[1m]`

#### 2. Redactor (writer.py)
- **Prompt**: redactor profesional que escribe basado en investigación
- **Herramientas**: ninguna (solo razonamiento)
- **Input**: `research_notes` + `sources` + `requirements` + `edit_feedback` (si hay)
- **Output**: `draft` (markdown) + `draft_version += 1`
- **Señal**: `[NEED_MORE_INFO: lo que falta]` si necesita más investigación
- **Modelo**: `deepseek-v4-pro[1m]`

#### 3. Editor (editor.py)
- **Prompt**: editor riguroso, revisa estructura/claridad/tono/gramática/citas
- **Herramientas**: ninguna
- **Input**: `draft` + `requirements` + `sources`
- **Output**: JSON con `status` ("approved" | "needs_revision") y `feedback`
- **Modelo**: `deepseek-v4-pro[1m]`
- **Responsable de**: decidir si aprobar o devolver al redactor

## FastAPI

### Endpoints

| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/` | Sirve `static/index.html` |
| `POST` | `/chat/stream` | SSE streaming endpoint |

### Eventos SSE

| Type | Data | Descripción |
|------|------|-------------|
| `status` | `string` | Mensaje de progreso (emojis + texto) |
| `source` | `{title, url}` | Fuente encontrada por el investigador |
| `partial` | `string` | Fragmento de texto en streaming |
| `final` | `string` | Artículo final completo en markdown |
| `error` | `string` | Mensaje de error |

### Post `/chat/stream`
- Request: `{topic: str, requirements: str}`
- Response: `text/event-stream`
- Ejecuta el grafo de LangGraph y emite eventos SSE en cada nodo vía callbacks

## Chat Web (`static/index.html`)

- Diseño oscuro, sin frameworks
- Área de mensajes con scroll automático
- Badges de estado en tiempo real (🔍 Investigando, ✍️ Redactando, 📝 Editando, ✅ Finalizado, 🔄 Iterando)
- Input box: tema + requisitos, Enter para enviar
- Botón "nueva chat" limpia historial
- Renderizado de markdown en las respuestas

## Estructura del proyecto

```
agente-nacho/
├── pyproject.toml
├── uv.lock
├── .env.example
├── src/
│   └── agent_nacho/
│       ├── __init__.py
│       ├── main.py
│       ├── graph.py
│       ├── state.py
│       ├── agents/
│       │   ├── __init__.py
│       │   ├── researcher.py
│       │   ├── writer.py
│       │   └── editor.py
│       ├── tools/
│       │   ├── __init__.py
│       │   ├── search.py
│       │   └── fetch.py
│       └── prompts/
│           ├── __init__.py
│           ├── researcher.py
│           ├── writer.py
│           └── editor.py
├── static/
│   └── index.html
└── tests/
    ├── test_researcher.py
    ├── test_writer.py
    └── test_editor.py
```

## Manejo de errores

- Timeout en búsquedas DuckDuckGo: 10s, fallback con lo disponible
- Timeout en web fetch: 15s por página
- Errores de LLM: reintento automático (máx 2) con backoff exponencial
- Límite de iteraciones: `MAX_ITERATIONS = 5`, si se alcanza se entrega el último draft
- Errores en SSE: el stream se cierra con `{"type": "error", "data": "..."}`

## Testing

- Tests unitarios para cada agente (mock de LLM y herramientas)
- Test de integración del grafo completo
- Sin tests de frontend (solo verificación manual)

## Variables de entorno

```
ANTHROPIC_BASE_URL=https://api.deepseek.com/anthropic
ANTHROPIC_AUTH_TOKEN=sk-xxx
ANTHROPIC_MODEL=deepseek-v4-pro[1m]
```
