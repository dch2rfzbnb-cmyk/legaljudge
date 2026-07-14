import logging
from sentence_transformers import SentenceTransformer
from config import get_settings

logger = logging.getLogger(__name__)

_instance: SentenceTransformer | None = None


class Embedder:
    @classmethod
    def get_instance(cls) -> SentenceTransformer:
        global _instance
        if _instance is None:
            settings = get_settings()
            logger.info("Loading embedding model: %s", settings.embedding_model)
            _instance = SentenceTransformer(settings.embedding_model)
            logger.info("Embedding model loaded")
        return _instance

    @classmethod
    def encode(cls, text: str) -> list[float]:
        model = cls.get_instance()
        return model.encode(text, normalize_embeddings=True).tolist()

    @classmethod
    def encode_batch(cls, texts: list[str], batch_size: int = 64) -> list[list[float]]:
        model = cls.get_instance()
        embeddings = model.encode(
            texts,
            batch_size=batch_size,
            normalize_embeddings=True,
            show_progress_bar=True,
        )
        return embeddings.tolist()
