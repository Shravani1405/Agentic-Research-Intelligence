
from types import SimpleNamespace

import pytest

from backend.rag import rag_service


class FakeEmbeddingService:
    def generate_embeddings(self, texts):
        return [[0.1] * 384 for _ in texts]


class FakeVectorStore:
    def __init__(self, results=None):
        self.results = results or []
        self.added_chunks = []

    def add_chunks(self, chunks, embeddings, source, document_id):
        self.added_chunks = chunks
        return len(chunks)

    def delete_document(self, document_id):
        self.deleted_document_id = document_id
        return True

    def search(self, query_embedding, limit=3, document_id=None):
        return self.results

    def close(self):
        pass


class FakeGeminiService:
    def generate_response(self, prompt):
        return "The system uses a retrieval pipeline [1]."


def make_service(results=None):
    """Create a RAG service without real external connections."""

    service = rag_service.RAGService.__new__(
        rag_service.RAGService
    )

    service.embedding_service = FakeEmbeddingService()
    service.vector_store = FakeVectorStore(results)
    service.gemini_service = FakeGeminiService()

    return service


def test_ingest_pdf_success(monkeypatch):
    service = make_service()

    monkeypatch.setattr(
        rag_service,
        "extract_text_from_pdf",
        lambda file_path: [
            {
                "page_number": 1,
                "text": "Research system introduction."
            }
        ]
    )

    result = service.ingest_pdf(
        file_path="sample.pdf",
        source="research.pdf",
        document_id="test-doc"
    )

    assert result["document_id"] == "test-doc"
    assert result["filename"] == "research.pdf"
    assert result["total_pages"] == 1
    assert result["total_chunks"] == 1
    assert result["stored_chunks"] == 1


def test_ingest_pdf_rejects_empty_document(monkeypatch):
    service = make_service()

    monkeypatch.setattr(
        rag_service,
        "extract_text_from_pdf",
        lambda file_path: []
    )

    with pytest.raises(ValueError, match="No readable text"):
        service.ingest_pdf(
            file_path="empty.pdf",
            source="empty.pdf"
        )


def test_answer_question_rejects_empty_question():
    service = make_service()

    with pytest.raises(ValueError, match="Question cannot be empty"):
        service.answer_question("   ")


def test_answer_question_without_retrieved_results():
    service = make_service(results=[])

    result = service.answer_question(
        "Explain the research system."
    )

    assert "could not find relevant information" in (
        result["answer"].lower()
    )
    assert result["sources"] == []


def test_answer_question_returns_answer_and_sources():
    sources = [
        {
            "document_id": "doc-1",
            "source": "research.pdf",
            "page_number": 2,
            "chunk_id": 5,
            "score": 0.92,
            "text": "The system uses a retrieval pipeline."
        }
    ]

    service = make_service(results=sources)

    result = service.answer_question(
        "Explain the research system.",
        document_id="doc-1"
    )

    assert result["answer"] == (
        "The system uses a retrieval pipeline [1]."
    )

    assert len(result["sources"]) == 1
    assert result["sources"][0]["document_id"] == "doc-1"
    assert result["sources"][0]["source"] == "research.pdf"
    assert result["sources"][0]["page_number"] == 2
    assert result["sources"][0]["chunk_id"] == 5


def test_answer_question_uses_retrieved_context():
    sources = [
        {
            "document_id": "doc-1",
            "source": "research.pdf",
            "page_number": 3,
            "chunk_id": 8,
            "score": 0.88,
            "text": "The architecture contains an embedding component."
        }
    ]

    service = make_service(results=sources)

    captured = {}

    def fake_generate_response(prompt):
        captured["prompt"] = prompt
        return "The architecture uses embeddings [1]."

    service.gemini_service.generate_response = (
        fake_generate_response
    )

    service.answer_question(
        "What does the architecture contain?"
    )

    assert "embedding component" in captured["prompt"]
    assert "What does the architecture contain?" in (
        captured["prompt"]
    )
    assert "[Source 1]" in captured["prompt"]

def test_ingest_pdf_rolls_back_when_storage_fails(monkeypatch):
    service = make_service()

    monkeypatch.setattr(
        rag_service,
        "extract_text_from_pdf",
        lambda file_path: [
            {
                "page_number": 1,
                "text": "Research system introduction."
            }
        ]
    )

    def failing_add_chunks(*args, **kwargs):
        raise RuntimeError("Simulated Qdrant storage failure")

    service.vector_store.add_chunks = failing_add_chunks

    with pytest.raises(
        RuntimeError,
        match="Simulated Qdrant storage failure"
    ):
        service.ingest_pdf(
            file_path="sample.pdf",
            source="research.pdf",
            document_id="rollback-test"
        )

    assert service.vector_store.deleted_document_id == "rollback-test"