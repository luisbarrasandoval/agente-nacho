from unittest.mock import MagicMock, patch

from langchain_core.messages import AIMessage

from agent_nacho.state import AgentState
from agent_nacho.graph import create_graph


def _base_state(**overrides) -> AgentState:
    """Return a minimal valid AgentState with defaults."""
    defaults: AgentState = {
        "topic": "energía solar",
        "requirements": "artículo corto divulgativo",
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


def test_graph_runs_end_to_end():
    """Graph should flow through all nodes and return final state."""
    state = _base_state()

    mock_llm_response = AIMessage(content="Mocked response content")
    mock_llm_response.tool_calls = None  # No tool calls → skip tool loop
    mock_editor_response = AIMessage(
        content='{"status": "approved", "feedback": "", "issues": []}'
    )

    # Researcher: get_model() → model.bind_tools(...) → invoke
    mock_researcher_model = MagicMock()
    mock_researcher_model.bind_tools.return_value = MagicMock()
    mock_researcher_model.bind_tools.return_value.invoke.return_value = mock_llm_response

    # News fetcher
    mock_news_model = MagicMock()
    mock_news_model.bind_tools.return_value = MagicMock()
    mock_news_model.bind_tools.return_value.invoke.return_value = mock_llm_response

    # Image finder
    mock_image_model = MagicMock()
    mock_image_model.bind_tools.return_value = MagicMock()
    mock_image_model.bind_tools.return_value.invoke.return_value = mock_llm_response

    # Writer: get_model() → model.invoke(...)
    mock_writer_model = MagicMock()
    mock_writer_model.invoke.return_value = mock_llm_response

    # Editor: get_model() → model.bind_tools(...) → invoke
    mock_editor_model = MagicMock()
    mock_editor_model.bind_tools.return_value = MagicMock()
    mock_editor_model.bind_tools.return_value.invoke.return_value = mock_editor_response

    with patch(
        "agent_nacho.agents.researcher.get_model",
        return_value=mock_researcher_model,
    ), patch(
        "agent_nacho.agents.news_fetcher.get_model",
        return_value=mock_news_model,
    ), patch(
        "agent_nacho.agents.image_finder.get_model",
        return_value=mock_image_model,
    ), patch(
        "agent_nacho.agents.writer.get_model",
        return_value=mock_writer_model,
    ), patch(
        "agent_nacho.agents.editor.get_model",
        return_value=mock_editor_model,
    ):
        graph = create_graph()
        result = graph.invoke(state)

    assert result is not None
    assert result.get("status") == "approved"


def test_graph_needs_revision_then_approves():
    """Graph should handle revision cycle: draft → revise → approve."""
    state = _base_state(topic="test", requirements="test requirements")

    mock_research_response = AIMessage(content="Research notes")
    mock_research_response.tool_calls = None
    mock_draft_response = AIMessage(content="Draft content")

    editor_call_count = [0]

    def editor_side_effect(*args, **kwargs):
        editor_call_count[0] += 1
        if editor_call_count[0] == 1:
            return AIMessage(
                content='{"status": "needs_revision", "feedback": "Improve intro", "issues": ["weak intro"]}'
            )
        return AIMessage(content='{"status": "approved", "feedback": "", "issues": []}')

    # Researcher
    mock_researcher_model = MagicMock()
    mock_researcher_model.bind_tools.return_value = MagicMock()
    mock_researcher_model.bind_tools.return_value.invoke.return_value = mock_research_response

    # News fetcher
    mock_news_model = MagicMock()
    mock_news_model.bind_tools.return_value = MagicMock()
    mock_news_model.bind_tools.return_value.invoke.return_value = mock_research_response

    # Image finder
    mock_image_model = MagicMock()
    mock_image_model.bind_tools.return_value = MagicMock()
    mock_image_model.bind_tools.return_value.invoke.return_value = mock_research_response

    # Writer
    mock_writer_model = MagicMock()
    mock_writer_model.invoke.return_value = mock_draft_response

    # Editor with side_effect for revision then approve
    mock_editor_model = MagicMock()
    mock_editor_model.bind_tools.return_value = MagicMock()
    mock_editor_model.bind_tools.return_value.invoke = MagicMock(
        side_effect=editor_side_effect
    )

    with patch(
        "agent_nacho.agents.researcher.get_model",
        return_value=mock_researcher_model,
    ), patch(
        "agent_nacho.agents.news_fetcher.get_model",
        return_value=mock_news_model,
    ), patch(
        "agent_nacho.agents.image_finder.get_model",
        return_value=mock_image_model,
    ), patch(
        "agent_nacho.agents.writer.get_model",
        return_value=mock_writer_model,
    ), patch(
        "agent_nacho.agents.editor.get_model",
        return_value=mock_editor_model,
    ):
        graph = create_graph()
        result = graph.invoke(state)

    assert result["status"] == "approved"
    assert editor_call_count[0] >= 1
