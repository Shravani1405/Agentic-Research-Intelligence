
import json
import re
from typing import Any

from backend.config import settings
from backend.gemini_service import get_gemini_service
from backend.rag.embedding_service import EmbeddingService


# --------------------------------------------------
# SHARED HELPERS
# --------------------------------------------------

def get_services():
    """
    Reuse the application RAG service and its existing clients.
    Avoid creating duplicate Qdrant and Gemini connections.
    """
    from backend.main import get_rag_service

    rag_service = get_rag_service()

    return (
        rag_service,
        rag_service.embedding_service,
        rag_service.gemini_service
    )


def parse_json_response(response: str) -> dict:
    """Extract a JSON object safely from an AI response."""

    if not isinstance(response, str) or not response.strip():
        raise ValueError("Gemini returned an empty response.")

    cleaned = response.strip()

    # Remove Markdown code fences.
    cleaned = re.sub(
        r"^\s*```(?:json)?\s*|\s*```\s*$",
        "",
        cleaned,
        flags=re.IGNORECASE
    ).strip()

    # Try parsing the complete response first.
    try:
        result = json.loads(cleaned)
        if isinstance(result, dict):
            return result
    except json.JSONDecodeError:
        pass

    # Find and parse the first valid JSON object.
    decoder = json.JSONDecoder()

    for index, character in enumerate(cleaned):
        if character == "{":
            try:
                result, _ = decoder.raw_decode(cleaned[index:])

                if isinstance(result, dict):
                    return result

            except json.JSONDecodeError:
                continue

    raise ValueError("Gemini did not return valid JSON.")


# --------------------------------------------------
# NODE 1: PLANNER
# --------------------------------------------------

def planner_node(state: dict) -> dict:
    """Understand the question and create a research plan."""

    _, _, gemini = get_services()

    question = state["question"]

    prompt = f"""
You are a research planning assistant.

Analyze the user's research question and create a concise
retrieval plan for searching technical and research documents.

Return ONLY valid JSON in this format:

{{
    "plan": [
        "First research step",
        "Second research step"
    ],
    "search_queries": [
        "First focused search query",
        "Second focused search query"
    ]
}}

Rules:
1. Create 2 to 4 meaningful research steps.
2. Generate 2 to 4 focused search queries.
3. Preserve the meaning of the original question.
4. Avoid unrelated or overly broad queries.

USER QUESTION:
{question}
"""

    response = gemini.generate_response(prompt)
    result = parse_json_response(response)

    plan = result.get("plan", [])
    queries = result.get("search_queries", [])

    if not isinstance(plan, list):
        plan = []
    
    if not isinstance(queries, list):
        queries = []
    
    plan = [
        str(item).strip()
        for item in plan
        if isinstance(item, str) and item.strip()
    ][:4]
    
    queries = [
        str(item).strip()
        for item in queries
        if isinstance(item, str) and item.strip()
    ][:4]
    
    if not plan:
        plan = [
            "Retrieve relevant passages",
            "Analyze the evidence"
        ]
    
    if not queries:
        queries = [question]

    return {
        "plan": plan,
        "search_queries": queries
    }


# --------------------------------------------------
# NODE 2: RETRIEVER
# --------------------------------------------------


def retriever_node(state: dict) -> dict:
    """Retrieve relevant passages and preserve evidence across iterations."""

    rag_service, embedding_service, _ = get_services()

    queries = state.get("search_queries") or [state["question"]]
    document_id = state.get("document_id")

    # Start with evidence collected in previous iterations.
    collected = {}

    for item in state.get("retrieved_context", []):
        key = (
            item.get("document_id"),
            item.get("chunk_id")
        )

        collected[key] = {
            "document_id": item.get("document_id"),
            "source": item.get("source") or item.get("document"),
            "page_number": item.get("page_number"),
            "chunk_id": item.get("chunk_id"),
            "score": item.get("score", 0.0),
            "text": item.get("text", "")
        }

    # Retrieve additional evidence using the current queries.
    for query in queries:
        embedding = embedding_service.generate_embeddings(
            [query]
        )[0]

        results = rag_service.vector_store.search(
            query_embedding=embedding,
            limit=3,
            document_id=document_id
        )

        for result in results:
            key = (
                result.get("document_id"),
                result.get("chunk_id")
            )

            if key not in collected:
                collected[key] = result

            elif result.get("score", 0.0) > collected[key].get("score", 0.0):
                collected[key] = result

    # Rank all evidence and keep the best eight passages.
    retrieved = sorted(
        collected.values(),
        key=lambda item: item.get("score", 0.0),
        reverse=True
    )[:8]

    # Rebuild sequential source numbers for citation consistency.
    context = [
        {
            "source_number": index,
            "document_id": item.get("document_id"),
            "document": item.get("source") or item.get("document"),
            "page_number": item.get("page_number"),
            "chunk_id": item.get("chunk_id"),
            "score": item.get("score", 0.0),
            "text": item.get("text", "")
        }
        for index, item in enumerate(retrieved, start=1)
    ]

    return {
        "retrieved_context": context,
        "sources": [
            {
                "document_id": item["document_id"],
                "source": item["document"],
                "page_number": item["page_number"],
                "chunk_id": item["chunk_id"],
                "score": item["score"]
            }
            for item in context
        ],
        "iteration_count": state.get("iteration_count", 0) + 1
    }


# --------------------------------------------------
# NODE 3: ANALYZER
# --------------------------------------------------

def analyzer_node(state: dict) -> dict:
    """Generate a research answer using retrieved evidence."""

    _, _, gemini = get_services()

    context = state.get("retrieved_context", [])

    if not context:
        return {
            "draft_answer": (
                "No relevant evidence was found in the selected documents."
            )
        }

    passages = []

    for item in context:
        passages.append(
            f"""
[Source {item['source_number']}]
Document: {item['document']}
Page: {item['page_number']}
Chunk: {item['chunk_id']}
Content:
{item['text']}
"""
        )

    prompt = f"""
You are an AI research analyst.

Answer the research question using ONLY the evidence below.

Research plan:
{state.get("plan", [])}

Rules:
1. Do not invent facts.
2. Do not use outside knowledge.
3. Cite supporting claims using [1], [2], etc.
4. Distinguish facts from interpretations.
5. If evidence is insufficient, clearly state what is missing.
6. Write in clear, structured language.

DOCUMENT EVIDENCE:
{"".join(passages)}

RESEARCH QUESTION:
{state["question"]}

DRAFT ANSWER:
"""

    answer = gemini.generate_response(prompt)

    return {
        "draft_answer": answer
    }


# --------------------------------------------------
# NODE 4: VERIFIER
# --------------------------------------------------

def verifier_node(state: dict) -> dict:
    """Evaluate whether the answer is supported by evidence."""

    _, _, gemini = get_services()

    context = state.get("retrieved_context", [])
    answer = state.get("draft_answer", "")

    valid_numbers = {
        str(item["source_number"])
        for item in context
    }

    cited_numbers = set(
        re.findall(r"\[(\d+)\]", answer)
    )

    invalid_citations = sorted(
        cited_numbers - valid_numbers
    )

    if not context:
        return {
            "verification": {
                "supported": False,
                "reason": "No document evidence was retrieved.",
                "invalid_citations": invalid_citations
            },
            "needs_retrieval": False
        }

    evidence = "\n".join(
        f"[{item['source_number']}] {item['text']}"
        for item in context
    )

    prompt = f"""
You are an evidence verification assistant.

Evaluate whether the draft answer is supported by the
provided document passages.

Return ONLY valid JSON:

{{
    "supported": true,
    "reason": "Brief explanation",
    "refined_queries": []
}}

Rules:
1. Check whether the main factual claims are supported.
2. Check whether the answer introduces unsupported facts.
3. If evidence is insufficient, set supported to false.
4. If more evidence could help, provide 1 or 2 refined queries.
5. Do not mark an answer supported merely because it sounds plausible.

QUESTION:
{state["question"]}

DRAFT ANSWER:
{answer}

DOCUMENT EVIDENCE:
{evidence}
"""

    try:
        result = parse_json_response(
            gemini.generate_response(prompt)
        )

        supported = result.get("supported") is True

        reason = str(
            result.get("reason", "Verification completed.")
        )

        refined_queries = result.get("refined_queries", [])

        if not isinstance(refined_queries, list):
            refined_queries = []

        refined_queries = [
            query.strip()
            for query in refined_queries
            if isinstance(query, str) and query.strip()
        ][:2]

    except (ValueError, TypeError):
        supported = False
        reason = "Verification response could not be interpreted."
        refined_queries = []

    # Missing citations must never be accepted.
    if not cited_numbers:
        supported = False
        reason += " The answer does not contain any source citations."

    # Invalid citations must never be accepted.
    if invalid_citations:
        supported = False
        reason += (
            f" Invalid source references detected: "
            f"{', '.join(invalid_citations)}."
        )

    max_iterations = 2

    needs_retrieval = (
        not supported
        and state.get("iteration_count", 0) < max_iterations
        and bool(refined_queries)
    )

    return {
        "verification": {
            "supported": supported,
            "reason": reason,
            "invalid_citations": invalid_citations
        },
        "search_queries": [
            str(query) for query in refined_queries[:2]
        ] if needs_retrieval else state.get("search_queries", []),
        "needs_retrieval": needs_retrieval
    }


# --------------------------------------------------
# NODE 5: FINALIZER
# --------------------------------------------------

def finalizer_node(state: dict) -> dict:
    """Prepare the final research response."""

    answer = state.get("draft_answer", "")
    verification = state.get("verification", {})

    if not answer:
        answer = (
            "I could not generate an answer because no relevant "
            "document evidence was retrieved."
        )

    if verification and not verification.get("supported", False):
        reason = verification.get(
            "reason",
            "The available evidence was insufficient."
        )

        answer += (
            "\n\n**Evidence verification note:** "
            + reason
        )

    return {
        "final_answer": answer,
        "sources": state.get("sources", [])
    }
