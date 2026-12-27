
from langgraph.graph import StateGraph, START, END

from backend.agent.state import ResearchState
from backend.agent.nodes import (
    planner_node,
    retriever_node,
    analyzer_node,
    verifier_node,
    finalizer_node
)


# --------------------------------------------------
# CONDITIONAL ROUTING
# --------------------------------------------------

def route_after_verification(state: ResearchState) -> str:
    """
    Decide whether the agent should retrieve more evidence
    or proceed to the final answer.
    """

    if state.get("needs_retrieval", False):
        return "retrieve"

    return "finalize"


# --------------------------------------------------
# BUILD RESEARCH AGENT
# --------------------------------------------------

def build_research_graph():
    """Build and compile the LangGraph research workflow."""

    workflow = StateGraph(ResearchState)

    # Register nodes.
    workflow.add_node("planner", planner_node)
    workflow.add_node("retrieve", retriever_node)
    workflow.add_node("analyze", analyzer_node)
    workflow.add_node("verify", verifier_node)
    workflow.add_node("finalize", finalizer_node)

    # Define execution order.
    workflow.add_edge(START, "planner")
    workflow.add_edge("planner", "retrieve")
    workflow.add_edge("retrieve", "analyze")
    workflow.add_edge("analyze", "verify")

    # Conditional verification loop.
    workflow.add_conditional_edges(
        "verify",
        route_after_verification,
        {
            "retrieve": "retrieve",
            "finalize": "finalize"
        }
    )

    workflow.add_edge("finalize", END)

    return workflow.compile()


# --------------------------------------------------
# COMPILED AGENT
# --------------------------------------------------

research_agent = build_research_graph()


def run_research_agent(
    question: str,
    document_id: str | None = None
) -> dict:
    """Execute the complete research workflow."""

    initial_state: ResearchState = {
        "question": question,
        "document_id": document_id,
        "plan": [],
        "search_queries": [],
        "retrieved_context": [],
        "sources": [],
        "draft_answer": "",
        "verification": {},
        "iteration_count": 0,
        "needs_retrieval": False,
        "final_answer": ""
    }

    result = research_agent.invoke(initial_state)

    return {
        "answer": result["final_answer"],
        "sources": result.get("sources", []),
        "plan": result.get("plan", []),
        "verification": result.get("verification", {}),
        "iterations": result.get("iteration_count", 0)
    }
