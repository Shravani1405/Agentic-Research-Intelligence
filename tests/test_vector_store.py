
import pytest

from backend.rag.vector_store import VectorStore


@pytest.fixture
def vector_store(tmp_path):
    """Create an isolated Qdrant database for each test."""

    store = VectorStore(
        collection_name="test_documents",
        storage_path=str(tmp_path / "test_qdrant"),
        vector_size=384
    )

    yield store

    store.close()


def make_embedding(index=0):
    """Create a simple 384-dimensional test vector."""

    embedding = [0.0] * 384
    embedding[index] = 1.0
    return embedding


def make_chunk(chunk_id, page_number, text):
    return {
        "chunk_id": chunk_id,
        "page_number": page_number,
        "text": text
    }


def test_add_and_search_chunks(vector_store):
    chunks = [
        make_chunk(0, 1, "Introduction to the research system."),
        make_chunk(1, 2, "The system uses a retrieval pipeline.")
    ]

    embeddings = [
        make_embedding(0),
        make_embedding(1)
    ]

    stored = vector_store.add_chunks(
        chunks=chunks,
        embeddings=embeddings,
        source="research.pdf",
        document_id="doc-1"
    )

    assert stored == 2

    results = vector_store.search(
        query_embedding=make_embedding(0),
        limit=3
    )

    assert len(results) == 2
    assert results[0]["text"] == (
        "Introduction to the research system."
    )
    assert results[0]["document_id"] == "doc-1"


def test_search_filters_by_document_id(vector_store):
    vector_store.add_chunks(
        chunks=[make_chunk(0, 1, "Document one content.")],
        embeddings=[make_embedding(0)],
        source="document_one.pdf",
        document_id="doc-1"
    )

    vector_store.add_chunks(
        chunks=[make_chunk(0, 1, "Document two content.")],
        embeddings=[make_embedding(0)],
        source="document_two.pdf",
        document_id="doc-2"
    )

    results = vector_store.search(
        query_embedding=make_embedding(0),
        limit=5,
        document_id="doc-1"
    )

    assert len(results) == 1
    assert results[0]["document_id"] == "doc-1"


def test_list_documents(vector_store):
    vector_store.add_chunks(
        chunks=[
            make_chunk(0, 1, "First passage."),
            make_chunk(1, 2, "Second passage."),
            make_chunk(2, 2, "Third passage.")
        ],
        embeddings=[
            make_embedding(0),
            make_embedding(1),
            make_embedding(2)
        ],
        source="research.pdf",
        document_id="doc-1"
    )

    documents = vector_store.list_documents()

    assert len(documents) == 1
    assert documents[0]["document_id"] == "doc-1"
    assert documents[0]["filename"] == "research.pdf"
    assert documents[0]["total_chunks"] == 3
    assert documents[0]["total_pages"] == 2


def test_delete_document(vector_store):
    vector_store.add_chunks(
        chunks=[make_chunk(0, 1, "Content to delete.")],
        embeddings=[make_embedding(0)],
        source="delete_me.pdf",
        document_id="doc-delete"
    )

    assert len(vector_store.list_documents()) == 1

    deleted = vector_store.delete_document("doc-delete")

    assert deleted is True
    assert vector_store.list_documents() == []


def test_add_chunks_rejects_mismatched_counts(vector_store):
    chunks = [
        make_chunk(0, 1, "First passage."),
        make_chunk(1, 2, "Second passage.")
    ]

    embeddings = [make_embedding(0)]

    with pytest.raises(ValueError, match="must match"):
        vector_store.add_chunks(
            chunks=chunks,
            embeddings=embeddings,
            source="research.pdf"
        )


def test_add_chunks_rejects_wrong_vector_dimension(vector_store):
    chunks = [make_chunk(0, 1, "Test passage.")]

    with pytest.raises(ValueError, match="dimensions"):
        vector_store.add_chunks(
            chunks=chunks,
            embeddings=[[0.1, 0.2]],
            source="research.pdf"
        )


def test_search_rejects_wrong_vector_dimension(vector_store):
    with pytest.raises(ValueError, match="dimensions"):
        vector_store.search(
            query_embedding=[0.1, 0.2]
        )
