
import pytest
import backend.agent.graph as graph_module

from backend.agent import nodes
from backend.agent.graph import route_after_verification


class FakeEmbeddingService:
    def generate_embeddings(self, texts):
        return [[0.1] * 384 for _ in texts]


class FakeGeminiService:
    def __init__(self, response):
        self.response = response
        self.last_prompt = ""

    def generate_response(self, prompt):
        self.last_prompt = prompt
        return self.response


class FakeVectorStore:
    def __init__(self, results):
        self.results = results
        self.search_calls = []

    def search(self, query_embedding, limit=3, document_id=None):
        self.search_calls.append(document_id)
        return self.results


class FakeRAGService:
    def __init__(self, results):
        self.vector_store = FakeVectorStore(results)


def make_context(
    source_number=1,
    chunk_id=10,
    score=0.9,
    text="The system uses retrieval augmented generation."
):
    return {
        "document_id": "doc-1",
        "source": "research.pdf",
        "document": "research.pdf",
        "source_number": source_number,
        "page_number": 2,
        "chunk_id": chunk_id,
        "score": score,
        "text": text
    }


def test_planner_generates_research_plan(monkeypatch):
    gemini = FakeGeminiService(
        '{"plan": ["Study architecture", "Analyze components"], '
        '"search_queries": ["system architecture", "core components"]}'
    )

    monkeypatch.setattr(
        nodes,
        "get_services",
        lambda: (None, None, gemini)
    )

    result = nodes.planner_node({
        "question": "Explain the system architecture."
    })

    assert len(result["plan"]) == 2
    assert len(result["search_queries"]) == 2
    assert "architecture" in result["search_queries"][0]


def test_planner_uses_fallback_for_invalid_plan(monkeypatch):
    gemini = FakeGeminiService(
        '{"plan": [], "search_queries": []}'
    )

    monkeypatch.setattr(
        nodes,
        "get_services",
        lambda: (None, None, gemini)
    )

    result = nodes.planner_node({
        "question": "Explain the system."
    })

    assert result["plan"]
    assert result["search_queries"] == ["Explain the system."]


def test_retriever_returns_ranked_evidence(monkeypatch):
    first = make_context(chunk_id=1, score=0.7)
    second = make_context(chunk_id=2, score=0.95)

    rag = FakeRAGService([first, second])

    monkeypatch.setattr(
        nodes,
        "get_services",
        lambda: (rag, FakeEmbeddingService(), None)
    )

    result = nodes.retriever_node({
        "question": "Explain the system.",
        "search_queries": ["system architecture"],
        "document_id": "doc-1",
        "iteration_count": 0
    })

    assert len(result["retrieved_context"]) == 2
    assert result["retrieved_context"][0]["score"] == 0.95
    assert result["iteration_count"] == 1
    assert result["sources"][0]["chunk_id"] == 2


def test_retriever_removes_duplicate_chunks(monkeypatch):
    first = make_context(chunk_id=1, score=0.7)
    duplicate = make_context(chunk_id=1, score=0.95)

    rag = FakeRAGService([first, duplicate])

    monkeypatch.setattr(
        nodes,
        "get_services",
        lambda: (rag, FakeEmbeddingService(), None)
    )

    result = nodes.retriever_node({
        "question": "Explain the system.",
        "search_queries": ["query one", "query two"],
        "document_id": "doc-1",
        "iteration_count": 0
    })

    assert len(result["retrieved_context"]) == 1
    assert result["retrieved_context"][0]["score"] == 0.95


def test_retriever_preserves_previous_evidence(monkeypatch):
    class FakeEmbeddingService:
        def generate_embeddings(self, texts):
            return [[0.1] * 384 for _ in texts]

    class FakeVectorStore:
        def search(self, query_embedding, limit, document_id):
            return [
                {
                    "document_id": "doc-1",
                    "source": "research.pdf",
                    "page_number": 3,
                    "chunk_id": 11,
                    "score": 0.95,
                    "text": "Additional evidence from the second search."
                }
            ]

    class FakeRAGService:
        vector_store = FakeVectorStore()

    monkeypatch.setattr(
        nodes,
        "get_services",
        lambda: (
            FakeRAGService(),
            FakeEmbeddingService(),
            None
        )
    )

    result = nodes.retriever_node({
        "question": "Explain the system.",
        "document_id": "doc-1",
        "search_queries": ["additional implementation details"],
        "retrieved_context": [make_context(chunk_id=10, score=0.80)],
        "iteration_count": 1
    })

    context = result["retrieved_context"]

    assert len(context) == 2
    assert {item["chunk_id"] for item in context} == {10, 11}
    assert [item["source_number"] for item in context] == [1, 2]
    assert result["iteration_count"] == 2

def test_analyzer_uses_retrieved_evidence(monkeypatch):
    gemini = FakeGeminiService(
        "The system uses RAG [1]."
    )

    monkeypatch.setattr(
        nodes,
        "get_services",
        lambda: (None, None, gemini)
    )

    result = nodes.analyzer_node({
        "question": "Explain RAG.",
        "plan": ["Study the architecture"],
        "retrieved_context": [make_context()]
    })

    assert result["draft_answer"] == (
        "The system uses RAG [1]."
    )
    assert "retrieval augmented generation" in (
        gemini.last_prompt.lower()
    )


def test_verifier_accepts_supported_citation(monkeypatch):
    gemini = FakeGeminiService(
        '{"supported": true, '
        '"reason": "Claims are supported.", '
        '"refined_queries": []}'
    )

    monkeypatch.setattr(
        nodes,
        "get_services",
        lambda: (None, None, gemini)
    )

    result = nodes.verifier_node({
        "question": "Explain the system.",
        "draft_answer": "The system uses RAG [1].",
        "retrieved_context": [make_context()],
        "iteration_count": 1,
        "search_queries": ["system"]
    })

    assert result["verification"]["supported"] is True
    assert result["verification"]["invalid_citations"] == []
    assert result["needs_retrieval"] is False

def test_verifier_rejects_answer_without_citations(monkeypatch):
    gemini = FakeGeminiService(
        '{"supported": true, '
        '"reason": "Claims are supported.", '
        '"refined_queries": ["system architecture"]}'
    )

    monkeypatch.setattr(
        nodes,
        "get_services",
        lambda: (None, None, gemini)
    )

    result = nodes.verifier_node({
        "question": "Explain the system.",
        "draft_answer": "The system uses retrieval augmented generation.",
        "retrieved_context": [make_context()],
        "iteration_count": 1,
        "search_queries": ["system"]
    })

    assert result["verification"]["supported"] is False
    assert result["needs_retrieval"] is True

def test_verifier_rejects_invalid_citation(monkeypatch):
    gemini = FakeGeminiService(
        '{"supported": true, '
        '"reason": "Claims are supported.", '
        '"refined_queries": []}'
    )

    monkeypatch.setattr(
        nodes,
        "get_services",
        lambda: (None, None, gemini)
    )

    result = nodes.verifier_node({
        "question": "Explain the system.",
        "draft_answer": "The system uses RAG [5].",
        "retrieved_context": [make_context()],
        "iteration_count": 1,
        "search_queries": ["system"]
    })

    assert result["verification"]["supported"] is False
    assert "5" in result["verification"]["invalid_citations"]


def test_verifier_requests_more_retrieval(monkeypatch):
    gemini = FakeGeminiService(
        '{"supported": false, '
        '"reason": "More evidence is needed.", '
        '"refined_queries": ["system implementation details"]}'
    )

    monkeypatch.setattr(
        nodes,
        "get_services",
        lambda: (None, None, gemini)
    )

    result = nodes.verifier_node({
        "question": "Explain the system.",
        "draft_answer": "Insufficient evidence [1].",
        "retrieved_context": [make_context()],
        "iteration_count": 1,
        "search_queries": ["system"]
    })

    assert result["verification"]["supported"] is False
    assert result["needs_retrieval"] is True
    assert result["search_queries"] == [
        "system implementation details"
    ]


def test_verifier_stops_after_maximum_iterations(monkeypatch):
    gemini = FakeGeminiService(
        '{"supported": false, '
        '"reason": "Evidence remains insufficient.", '
        '"refined_queries": ["another search"]}'
    )

    monkeypatch.setattr(
        nodes,
        "get_services",
        lambda: (None, None, gemini)
    )

    result = nodes.verifier_node({
        "question": "Explain the system.",
        "draft_answer": "Insufficient evidence [1].",
        "retrieved_context": [make_context()],
        "iteration_count": 2,
        "search_queries": ["system"]
    })

    assert result["needs_retrieval"] is False


def test_verifier_handles_missing_evidence(monkeypatch):
    result = nodes.verifier_node({
        "question": "Explain the system.",
        "draft_answer": "No evidence found.",
        "retrieved_context": [],
        "iteration_count": 1,
        "search_queries": ["system"]
    })

    assert result["verification"]["supported"] is False
    assert result["needs_retrieval"] is False


def test_finalizer_adds_verification_warning():
    result = nodes.finalizer_node({
        "draft_answer": "The system uses RAG.",
        "verification": {
            "supported": False,
            "reason": "Evidence is insufficient."
        },
        "sources": []
    })

    assert "The system uses RAG." in result["final_answer"]
    assert "Evidence verification note" in result["final_answer"]


def test_graph_routes_to_retriever_when_needed():
    assert route_after_verification({
        "needs_retrieval": True
    }) == "retrieve"


def test_graph_routes_to_finalizer_when_complete():
    assert route_after_verification({
        "needs_retrieval": False
    }) == "finalize"


def test_graph_completes_retrieval_retry_cycle(monkeypatch):

    retrieval_calls = []
    verification_calls = []

    def fake_planner(state):
        return {
            "plan": ["Retrieve evidence", "Analyze evidence"],
            "search_queries": ["initial query"]
        }

    def fake_retriever(state):
        retrieval_calls.append(state.get("iteration_count", 0))

        return {
            "retrieved_context": [
                {
                    "source_number": 1,
                    "document_id": "doc-1",
                    "document": "research.pdf",
                    "page_number": 2,
                    "chunk_id": 10,
                    "score": 0.95,
                    "text": "The system uses retrieval augmented generation."
                }
            ],
            "sources": [
                {
                    "document_id": "doc-1",
                    "source": "research.pdf",
                    "page_number": 2,
                    "chunk_id": 10,
                    "score": 0.95
                }
            ],
            "iteration_count": state.get("iteration_count", 0) + 1
        }

    def fake_analyzer(state):
        return {
            "draft_answer": "The system uses RAG [1]."
        }

    def fake_verifier(state):
        verification_calls.append(state["iteration_count"])

        if len(verification_calls) == 1:
            return {
                "verification": {
                    "supported": False,
                    "reason": "More evidence is required.",
                    "invalid_citations": []
                },
                "search_queries": ["additional evidence query"],
                "needs_retrieval": True
            }

        return {
            "verification": {
                "supported": True,
                "reason": "The answer is supported by the evidence.",
                "invalid_citations": []
            },
            "needs_retrieval": False
        }

    def fake_finalizer(state):
        return {
            "final_answer": state["draft_answer"]
        }

    monkeypatch.setattr(graph_module, "planner_node", fake_planner)
    monkeypatch.setattr(graph_module, "retriever_node", fake_retriever)
    monkeypatch.setattr(graph_module, "analyzer_node", fake_analyzer)
    monkeypatch.setattr(graph_module, "verifier_node", fake_verifier)
    monkeypatch.setattr(graph_module, "finalizer_node", fake_finalizer)

    test_graph = graph_module.build_research_graph()

    result = test_graph.invoke({
        "question": "Explain the system.",
        "document_id": None,
        "plan": [],
        "search_queries": [],
        "retrieved_context": [],
        "sources": [],
        "draft_answer": "",
        "verification": {},
        "iteration_count": 0,
        "needs_retrieval": False,
        "final_answer": ""
    })

    assert len(retrieval_calls) == 2
    assert len(verification_calls) == 2
    assert result["iteration_count"] == 2
    assert result["verification"]["supported"] is True
    assert result["final_answer"] == "The system uses RAG [1]."