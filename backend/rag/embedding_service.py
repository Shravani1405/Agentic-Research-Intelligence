
from fastembed import TextEmbedding


class EmbeddingService:
    def __init__(self):
        self.model = TextEmbedding(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )

    def generate_embeddings(
        self, texts: list[str]
    ) -> list[list[float]]:
        """
        Convert text into numerical embedding vectors.
        """

        if not texts:
            return []

        embeddings = self.model.embed(texts)

        return [
            embedding.tolist()
            for embedding in embeddings
        ]
