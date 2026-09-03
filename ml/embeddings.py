import logging
import numpy as np

logger = logging.getLogger(__name__)

class EmbeddingService:
    _instance = None
    _model = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(EmbeddingService, cls).__new__(cls, *args, **kwargs)
        return cls._instance

    @property
    def model(self):
        if self._model is None:
            logger.info("Initializing SentenceTransformer model 'all-MiniLM-L6-v2'...")
            from sentence_transformers import SentenceTransformer
            # Using CPU by default; sentence-transformers auto-detects CUDA if available
            self._model = SentenceTransformer("all-MiniLM-L6-v2")
            logger.info("SentenceTransformer model loaded successfully.")
        return self._model

    def generate_embeddings(self, texts, batch_size=128):
        """
        Generates dense vector embeddings for a list of text inputs.
        Returns a numpy array of shape (len(texts), 384).
        """
        if not texts:
            return np.empty((0, 384), dtype=np.float32)
            
        # Ensure it's a list of strings
        cleaned_texts = [str(t) if t is not None else "" for t in texts]
        
        try:
            embeddings = self.model.encode(
                cleaned_texts,
                batch_size=batch_size,
                show_progress_bar=False,
                convert_to_numpy=True
            )
            return embeddings.astype(np.float32)
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            raise e

    def generate_query_embedding(self, query):
        """
        Generates a 384-dimensional vector embedding for a single search query.
        """
        if not query or not isinstance(query, str):
            return np.zeros(384, dtype=np.float32)
        return self.generate_embeddings([query])[0]
