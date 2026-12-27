import logging

from uuid import uuid4
from backend.rag.embedding_service import EmbeddingService
from backend.rag.vector_store import VectorStore
from backend.rag.pdf_processor import (
    extract_text_from_pdf,
    split_text_into_chunks
)
from backend.gemini_service import get_gemini_service

logger = logging.getLogger(__name__)

class RAGService:

    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStore()
        self.gemini_service = get_gemini_service()

    def ingest_pdf(
        self,
        file_path: str,
        source: str,
        document_id: str | None = None
    ) -> dict:
        """Extract, chunk, embed, and store an uploaded PDF."""

        document_id = document_id or str(uuid4())

        # Step 1: Extract text from the PDF.
        pages = extract_text_from_pdf(file_path)

        if not pages:
            raise ValueError(
                "No readable text was found in this PDF. "
                "It may be a scanned document."
            )

        # Step 2: Split extracted text into chunks.
        chunks = split_text_into_chunks(
            pages,
            chunk_size=1000,
            overlap=200
        )

        if not chunks:
            raise ValueError("No text chunks could be created.")

        # Step 3: Generate embeddings.
        texts = [chunk["text"] for chunk in chunks]

        embeddings = self.embedding_service.generate_embeddings(
            texts
        )

        # Step 4: Store chunks and embeddings in Qdrant.
        try:
            stored_count = self.vector_store.add_chunks(
                chunks=chunks,
                embeddings=embeddings,
                source=source,
                document_id=document_id
            )

        except Exception:
            try:
                self.vector_store.delete_document(document_id)
            except Exception:
                logger.exception(
                    "Failed to clean up partially ingested document: %s",
                    document_id
                )

            raise

        return {
            "document_id": document_id,
            "filename": source,
            "total_pages": len(pages),
            "total_chunks": len(chunks),
            "stored_chunks": stored_count
        }

    def answer_question(
        self,
        question: str,
        document_id: str | None = None
    ) -> dict:

        if not question.strip():
            raise ValueError("Question cannot be empty.")

        query_embedding = (
            self.embedding_service.generate_embeddings(
                [question]
            )[0]
        )

        results = self.vector_store.search(
            query_embedding=query_embedding,
            limit=3,
            document_id=document_id
        )

        if not results:
            return {
                "answer": (
                    "I could not find relevant information "
                    "in the selected document."
                    if document_id
                    else
                    "I could not find relevant information "
                    "in the uploaded documents."
                ),
                "sources": []
            }

        context_parts = []

        for index, result in enumerate(results, start=1):
            context_parts.append(f"""
[Source {index}]
Document: {result['source']}
Page: {result['page_number']}
Content:
{result['text']}
""")

        context = "\n".join(context_parts)

        prompt = f"""
You are an AI research assistant.

Answer the user's question using ONLY the document passages
provided below.

Rules:
1. Do not invent facts or use outside knowledge.
2. If the passages do not contain enough information,
   clearly say that the answer is not available
   in the retrieved passages.
3. Cite supporting statements using [1], [2], or [3],
   matching the source numbers below.
4. Keep the answer clear and understandable.

DOCUMENT PASSAGES:
{context}

USER QUESTION:
{question}

ANSWER:
"""

        answer = self.gemini_service.generate_response(prompt)

        sources = [
            {
                "document_id": result["document_id"],
                "source": result["source"],
                "page_number": result["page_number"],
                "chunk_id": result["chunk_id"],
                "score": result["score"]
            }
            for result in results
        ]

        return {
            "answer": answer,
            "sources": sources
        }

    def close(self):
        self.vector_store.close()
