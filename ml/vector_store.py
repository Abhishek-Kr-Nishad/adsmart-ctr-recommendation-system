import os
import logging
import numpy as np
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)

class BaseVectorStore(ABC):
    @abstractmethod
    def add_vectors(self, ids, vectors):
        """Add vectors with custom IDs."""
        pass

    @abstractmethod
    def search(self, query_vector, top_k=20):
        """Search similar vectors. Returns list of (id, score)."""
        pass

    @abstractmethod
    def save(self):
        """Save index to disk."""
        pass

    @abstractmethod
    def load(self):
        """Load index from disk."""
        pass

    @abstractmethod
    def clear(self):
        """Clear all vectors from the index."""
        pass


class FAISSVectorStore(BaseVectorStore):
    def __init__(self, index_path="data/faiss_index.bin", dimension=384):
        self.index_path = index_path
        self.dimension = dimension
        self.index = None
        os.makedirs(os.path.dirname(self.index_path), exist_ok=True)
        self.load()

    def _normalize_vectors(self, vectors):
        # L2 normalization for Cosine Similarity when using Inner Product
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        # Avoid division by zero
        norms[norms == 0] = 1.0
        return vectors / norms

    def add_vectors(self, ids, vectors):
        if len(ids) != len(vectors):
            raise ValueError("Size mismatch between IDs and vectors.")
        
        import faiss
        
        # Ensure correct shapes & types
        ids_arr = np.array(ids, dtype=np.int64)
        vectors_arr = np.array(vectors, dtype=np.float32)
        
        if len(vectors_arr.shape) == 1:
            vectors_arr = vectors_arr.reshape(1, -1)
            
        vectors_arr = self._normalize_vectors(vectors_arr)
        
        self.index.add_with_ids(vectors_arr, ids_arr)
        logger.info(f"Added {len(ids)} vectors to FAISS index. Total count: {self.index.ntotal}")
        self.save()

    def search(self, query_vector, top_k=20):
        import faiss
        
        if self.index.ntotal == 0:
            return []
            
        query_arr = np.array(query_vector, dtype=np.float32)
        if len(query_arr.shape) == 1:
            query_arr = query_arr.reshape(1, -1)
            
        query_arr = self._normalize_vectors(query_arr)
        
        # Search FAISS index
        scores, indices = self.index.search(query_arr, top_k)
        
        results = []
        for score, idx in zip(scores[0], indices[0]):
            # -1 is returned by FAISS IndexIDMap if not enough matches are found
            if idx != -1:
                results.append((int(idx), float(score)))
        return results

    def save(self):
        import faiss
        try:
            faiss.write_index(self.index, self.index_path)
            logger.info(f"FAISS index successfully saved to {self.index_path}")
        except Exception as e:
            logger.error(f"Failed to save FAISS index: {e}")

    def load(self):
        import faiss
        if os.path.exists(self.index_path):
            try:
                self.index = faiss.read_index(self.index_path)
                logger.info(f"FAISS index loaded from {self.index_path}. Total vectors: {self.index.ntotal}")
            except Exception as e:
                logger.error(f"Failed to read FAISS index: {e}. Creating a new one.")
                self._create_new_index()
        else:
            logger.info("FAISS index file not found. Creating a new index.")
            self._create_new_index()

    def _create_new_index(self):
        import faiss
        # IndexFlatIP uses Inner Product (Cosine similarity for L2 normalized vectors)
        # IndexIDMap2 supports adding custom ID maps and full rebuilds/deletes
        quantizer = faiss.IndexFlatIP(self.dimension)
        self.index = faiss.IndexIDMap2(quantizer)

    def clear(self):
        self._create_new_index()
        self.save()
        logger.info("FAISS index cleared.")
