
from backend.rag.rag_service import RAGService


def main():
    rag = RAGService()

    question = (
        "Explain the architecture of the DocuMind AI system."
    )

    try:
        print("\nQuestion:")
        print(question)

        result = rag.answer_question(question)

        print("\nAI GENERATED ANSWER:")
        print("=" * 60)
        print(result["answer"])

        print("\nSOURCE REFERENCES:")
        print("=" * 60)

        for source in result["sources"]:
            print(
                f"Document: {source['source']} | "
                f"Page: {source['page_number']} | "
                f"Chunk: {source['chunk_id']}"
            )

    finally:
        rag.close()


if __name__ == "__main__":
    main()
