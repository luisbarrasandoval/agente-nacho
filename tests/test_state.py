from agent_nacho.state import AgentState


def test_agent_state_fields():
    state = AgentState(
        topic="energía solar",
        requirements="500 palabras, tono divulgativo",
        messages=[],
        research_notes="",
        sources=[],
        news_articles=[],
        draft="",
        draft_version=0,
        edit_feedback="",
        status="",
        iteration_count=0,
        MAX_ITERATIONS=5,
        knowledge_gaps="",
        reinvestigation_count=0,
        is_reinvestigation=False,
    )
    assert state["topic"] == "energía solar"
    assert state["requirements"] == "500 palabras, tono divulgativo"
    assert state["sources"] == []
    assert state["news_articles"] == []
    assert state["draft_version"] == 0
    assert state["MAX_ITERATIONS"] == 5
    assert state["knowledge_gaps"] == ""
    assert state["reinvestigation_count"] == 0
    assert state["is_reinvestigation"] is False
    assert isinstance(state["messages"], list)


def test_agent_state_defaults():
    state: AgentState = {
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
    assert state["status"] == ""
    assert state["knowledge_gaps"] == ""
    assert state["reinvestigation_count"] == 0
    assert state["is_reinvestigation"] is False
