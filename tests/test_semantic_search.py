
from backend.rag.embedding_service import EmbeddingService
from backend.rag.vector_store import VectorStore


def main():
    embedding_service = EmbeddingService()
    vector_store = VectorStore()

    try:
        # Ask a question about the research paper
        question = "What is the architecture of the DocuMind AI system?"

        print("\nQuestion:", question)

        # Convert the question into an embedding
        query_embedding = embedding_service.generate_embeddings(
            [question]
        )[0]

        # Search Qdrant for the most relevant chunks
        results = vector_store.search(
            query_embedding=query_embedding,
            limit=3
        )

        print("\nMost relevant passages:\n")

        if not results:
            print("No matching passages found.")
            return

        for index, result in enumerate(results, start=1):
            print(f"Result {index}")
            print("-" * 50)
            print("Similarity score:", round(result["score"], 4))
            print("Source:", result["source"])
            print("Page:", result["page_number"])
            print("Text:")
            print(result["text"][:700])
            print()

    finally:
        vector_store.close()


if __name__ == "__main__":
    main()
