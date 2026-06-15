from typing import Annotated, Literal, TypedDict

from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """Shared state that flows through the agent graph."""

    topic: str
    requirements: str
    messages: Annotated[list, add_messages]
    research_notes: str
    sources: list[dict]
    news_articles: list[dict]  # [{title, description, url, source, published_at}]
    image_url: str
    draft: str
    draft_version: int
    edit_feedback: str
    status: Literal["approved", "needs_revision", ""]  # "" is initial state
    iteration_count: int
    MAX_ITERATIONS: int
    knowledge_gaps: str  # What specific information is missing (for re-investigation)
    reinvestigation_count: int  # How many times we've re-investigated (capped at MAX_REINVESTIGATIONS)
    is_reinvestigation: bool  # Flag: true during re-investigation cycles so fan-out nodes skip
