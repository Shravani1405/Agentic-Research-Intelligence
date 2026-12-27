from typing import TypedDict, Any


class ResearchState(TypedDict):
    # User input
    question: str
    document_id: str | None

    # Planning
    plan: list[str]
    search_queries: list[str]

    # Retrieval
    retrieved_context: list[dict[str, Any]]
    sources: list[dict[str, Any]]

    # Analysis
    draft_answer: str
    verification: dict[str, Any]

    # Agent control
    iteration_count: int
    needs_retrieval: bool

    # Final output
    final_answer: str