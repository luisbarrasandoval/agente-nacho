from unittest.mock import MagicMock, patch

from agent_nacho.state import AgentState


def _base_state(**overrides) -> AgentState:
    """Return a minimal valid AgentState with defaults."""
    defaults: AgentState = {
        "topic": "",
        "requirements": "",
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
    defaults.update(overrides)
    return defaults


def test_researcher_node_returns_notes_and_sources():
    """Researcher should populate research_notes and sources in state."""
    from agent_nacho.agents.researcher import researcher_node

    state = _base_state(
        topic="energía solar",
        requirements="artículo divulgativo",
    )

    mock_llm_response = MagicMock()
    content_text = (
        "## Investigación: Energía Solar\n\n"
        "La energía solar fotovoltaica ha crecido un 40% anual...\n\n"
        "Fuentes consultadas:\n"
        "- https://example.com/solar - Datos del mercado solar"
    )
    mock_llm_response.content = content_text
    mock_llm_response.text = content_text
    # No tool_calls → loop exits after first response
    mock_llm_response.tool_calls = None

    mock_model = MagicMock()
    mock_model.bind_tools.return_value = MagicMock()
    mock_model.bind_tools.return_value.invoke.return_value = mock_llm_response

    with patch(
        "agent_nacho.agents.researcher.get_model",
        return_value=mock_model,
    ):
        result = researcher_node(state)

    assert result["research_notes"] != ""
    assert "energía solar" in result["research_notes"].lower()
    assert isinstance(result["sources"], list)
    assert len(result["sources"]) > 0


def test_writer_node_produces_draft():
    """Writer should produce a draft based on research notes."""
    from agent_nacho.agents.writer import writer_node

    state = _base_state(
        topic="energía solar",
        requirements="artículo de 200 palabras, tono divulgativo",
        research_notes="## Investigación\nLa energía solar crece rápido.\n\nFuente: https://example.com/solar",
        sources=[{"title": "Datos solares", "url": "https://example.com/solar", "snippet": ""}],
    )

    mock_response = MagicMock()
    mock_response.content = "# Energía Solar\n\nLa energía solar está transformando..."
    mock_response.text = "# Energía Solar\n\nLa energía solar está transformando..."

    with patch(
        "agent_nacho.agents.writer.get_model",
        return_value=MagicMock(invoke=MagicMock(return_value=mock_response)),
    ):
        result = writer_node(state)

    assert result["draft"] != ""
    assert result["draft_version"] == 1
    assert "energía" in result["draft"].lower()


def test_writer_node_detects_missing_info():
    """Writer should flag [NEED_MORE_INFO] when research is insufficient."""
    from agent_nacho.agents.writer import writer_node

    state = _base_state(
        topic="tema complejo",
        requirements="artículo profundo",
        research_notes="Poca información disponible.",
        sources=[],
    )

    mock_response = MagicMock()
    mock_response.content = "[NEED_MORE_INFO: faltan datos de costos actuales]"
    mock_response.text = "[NEED_MORE_INFO: faltan datos de costos actuales]"

    with patch(
        "agent_nacho.agents.writer.get_model",
        return_value=MagicMock(invoke=MagicMock(return_value=mock_response)),
    ):
        result = writer_node(state)

    assert "[NEED_MORE_INFO:" in result["draft"]


def test_editor_node_approves_good_draft():
    """Editor should approve a well-written draft."""
    from agent_nacho.agents.editor import editor_node

    state = _base_state(
        topic="energía solar",
        requirements="artículo divulgativo",
        sources=[{"title": "Fuente", "url": "https://example.com", "snippet": ""}],
        draft="# Excelente artículo\n\nContenido de alta calidad bien estructurado.",
        draft_version=1,
    )

    mock_response = MagicMock()
    mock_response.content = '{"status": "approved", "feedback": "", "issues": []}'
    mock_response.text = '{"status": "approved", "feedback": "", "issues": []}'
    mock_response.tool_calls = None  # No tool calls → skip tool loop

    mock_model = MagicMock()
    mock_model.bind_tools.return_value = MagicMock()
    mock_model.bind_tools.return_value.invoke.return_value = mock_response

    with patch(
        "agent_nacho.agents.editor.get_model",
        return_value=mock_model,
    ):
        result = editor_node(state)

    assert result["status"] == "approved"
    assert result["iteration_count"] == 1


def test_editor_node_requests_revision():
    """Editor should return needs_revision for subpar drafts."""
    from agent_nacho.agents.editor import editor_node

    state = _base_state(
        topic="tema",
        requirements="artículo serio y formal",
        sources=[],
        draft="Un artículo muy informal con slang y sin estructura... lol",
        draft_version=1,
    )

    mock_response = MagicMock()
    mock_response.content = '{"status": "needs_revision", "feedback": "El tono es demasiado informal. Usa lenguaje más serio.", "issues": ["tono informal", "falta estructura"]}'
    mock_response.text = '{"status": "needs_revision", "feedback": "El tono es demasiado informal. Usa lenguaje más serio.", "issues": ["tono informal", "falta estructura"]}'
    mock_response.tool_calls = None  # No tool calls → skip tool loop

    mock_model = MagicMock()
    mock_model.bind_tools.return_value = MagicMock()
    mock_model.bind_tools.return_value.invoke.return_value = mock_response

    with patch(
        "agent_nacho.agents.editor.get_model",
        return_value=mock_model,
    ):
        result = editor_node(state)

    assert result["status"] == "needs_revision"
    assert result["edit_feedback"] != ""
