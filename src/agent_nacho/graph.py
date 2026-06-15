import logging

import re

from langgraph.graph import END, START, StateGraph

from agent_nacho.agents.editor import editor_node
from agent_nacho.agents.image_finder import image_finder_node
from agent_nacho.agents.news_fetcher import news_fetcher_node
from agent_nacho.agents.researcher import researcher_node
from agent_nacho.agents.writer import writer_node
from agent_nacho.state import AgentState

logger = logging.getLogger("agent_nacho")

MAX_REINVESTIGATIONS = 2


def route_after_write(state: AgentState) -> str:
    """Decide where to go after the writer. If draft signals missing info, go back to research.

    Re-investigation is capped at MAX_REINVESTIGATIONS. On re-investigation, fan-out
    nodes (news_fetcher, image_finder) are skipped via the is_reinvestigation flag.
    """
    draft = state.get("draft", "")
    if "[NEED_MORE_INFO:" in draft:
        current_count = state.get("reinvestigation_count", 0)
        if current_count >= MAX_REINVESTIGATIONS:
            logger.warning(
                "reinvestigation_count=%d >= MAX_REINVESTIGATIONS=%d — forcing edit with available info",
                current_count, MAX_REINVESTIGATIONS,
            )
            state["knowledge_gaps"] = ""
            return "edit"

        match = re.search(r'\[NEED_MORE_INFO:\s*(.*?)\]', draft)
        if match:
            state["knowledge_gaps"] = match.group(1).strip()
        state["reinvestigation_count"] = current_count + 1
        logger.info(
            "reinvestigation_count incremented to %d — routing to investigate",
            state["reinvestigation_count"],
        )
        return "investigate"

    state["knowledge_gaps"] = ""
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
    """Build and compile the agent graph.

    Flow: START -> investigate -> (news_fetcher | image_finder) -> write <-> edit -> END
    news_fetcher and image_finder run in parallel fan-out after investigate.
    """
    builder = StateGraph(AgentState)

    builder.add_node("investigate", researcher_node)
    builder.add_node("news_fetcher", news_fetcher_node)
    builder.add_node("image_finder", image_finder_node)
    builder.add_node("write", writer_node)
    builder.add_node("edit", editor_node)

    builder.add_edge(START, "investigate")

    # Fan-out: both run in parallel after investigate
    builder.add_edge("investigate", "news_fetcher")
    builder.add_edge("investigate", "image_finder")

    # Both must complete before write
    builder.add_edge("news_fetcher", "write")
    builder.add_edge("image_finder", "write")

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
