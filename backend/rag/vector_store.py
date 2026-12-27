
from pathlib import Path
from uuid import uuid4

from qdrant_client import QdrantClient, models


class VectorStore:

    def __init__(
        self,
        collection_name: str = "research_documents",
        storage_path: str = "local_qdrant",
        vector_size: int = 384
    ):
        self.collection_name = collection_name
        self.vector_size = vector_size

        self.client = QdrantClient(
            path=str(Path(storage_path))
        )

        if not self.client.collection_exists(
            collection_name=self.collection_name
        ):
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(
                    size=self.vector_size,
                    distance=models.Distance.COSINE
                )
            )

    def add_chunks(
        self,
        chunks: list[dict],
        embeddings: list[list[float]],
        source: str,
        document_id: str | None = None
    ):
        """Store chunks with their document ID and embeddings."""

        if len(chunks) != len(embeddings):
            raise ValueError(
                "Number of chunks and embeddings must match."
            )

        if not chunks:
            return 0

        # Generate one ID for this document if none was supplied.
        document_id = document_id or str(uuid4())

        points = []

        for chunk, embedding in zip(chunks, embeddings):

            if len(embedding) != self.vector_size:
                raise ValueError(
                    f"Expected {self.vector_size} dimensions."
                )

            points.append(
                models.PointStruct(
                    id=str(uuid4()),
                    vector=embedding,
                    payload={
                        "document_id": document_id,
                        "chunk_id": chunk["chunk_id"],
                        "page_number": chunk["page_number"],
                        "text": chunk["text"],
                        "source": source
                    }
                )
            )

        self.client.upsert(
            collection_name=self.collection_name,
            points=points,
            wait=True
        )

        return len(points)

    def search(
        self,
        query_embedding: list[float],
        limit: int = 3,
        document_id: str | None = None
    ):
        """Find relevant chunks, optionally from one document only."""

        if len(query_embedding) != self.vector_size:
            raise ValueError(
                f"Expected {self.vector_size} dimensions."
            )

        # Restrict retrieval to the selected document when requested.
        query_filter = None

        if document_id:
            query_filter = models.Filter(
                must=[
                    models.FieldCondition(
                        key="document_id",
                        match=models.MatchValue(
                            value=document_id
                        )
                    )
                ]
            )

        results = self.client.query_points(
            collection_name=self.collection_name,
            query=query_embedding,
            query_filter=query_filter,
            limit=limit,
            with_payload=True
        )

        return [
            {
                "document_id": point.payload.get("document_id"),
                "score": point.score,
                "chunk_id": point.payload["chunk_id"],
                "page_number": point.payload["page_number"],
                "text": point.payload["text"],
                "source": point.payload["source"]
            }
            for point in results.points
        ]

    
    def list_documents(self):
        """Return uploaded documents and their storage details."""

        documents = {}
        offset = None

        while True:
            points, next_offset = self.client.scroll(
                collection_name=self.collection_name,
                limit=256,
                offset=offset,
                with_payload=True,
                with_vectors=False
            )

            for point in points:
                payload = point.payload or {}
                document_id = payload.get("document_id")

                # Ignore older records without a document ID.
                if not document_id:
                    continue

                if document_id not in documents:
                    documents[document_id] = {
                        "document_id": document_id,
                        "filename": payload.get("source", "Unknown"),
                        "total_chunks": 0,
                        "pages": set()
                    }

                documents[document_id]["total_chunks"] += 1
                documents[document_id]["pages"].add(
                    payload.get("page_number")
                )

            if next_offset is None:
                break

            offset = next_offset

        result = []

        for document in documents.values():
            pages = document.pop("pages")
            document["total_pages"] = len(pages)
            result.append(document)

        return sorted(
            result,
            key=lambda item: item["filename"].lower()
        )

    def delete_document(self, document_id: str):
        """Delete all chunks belonging to a document."""

        self.client.delete(
            collection_name=self.collection_name,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="document_id",
                            match=models.MatchValue(value=document_id)
                        )
                    ]
                )
            ),
            wait=True
        )

        return True

    def close(self):
        self.client.close()
