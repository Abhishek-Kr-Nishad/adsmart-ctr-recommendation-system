import logging
from django.conf import settings
from ml.vector_store import FAISSVectorStore
from ml.embeddings import EmbeddingService
from products.models import Product
from reviews.models import Review

logger = logging.getLogger(__name__)

class VectorSearchService:
    def __init__(self):
        self.vector_store = FAISSVectorStore(
            index_path=settings.FAISS_INDEX_PATH,
            dimension=settings.FAISS_DIMENSION
        )
        self.embedding_service = EmbeddingService()

    def search_products(self, query: str, top_k: int = 20) -> list:
        """
        Runs semantic search on reviews, aggregates by product parent_asin,
        and returns a list of matching Product records with attached similarity_score.
        """
        if not query or not query.strip():
            return []
            
        logger.info(f"Performing semantic product search for query: '{query}'")
        
        # 1. Embed query
        query_vector = self.embedding_service.generate_query_embedding(query)
        
        # 2. Search FAISS for matching reviews (get top_k * 5 to allow product aggregation)
        search_results = self.vector_store.search(query_vector, top_k=top_k * 5)
        if not search_results:
            logger.info("No matching reviews found in FAISS index.")
            return []
            
        review_ids = [idx for idx, _ in search_results]
        scores_map = {idx: score for idx, score in search_results}
        
        # 3. Retrieve Review DB records
        reviews = Review.objects.filter(id__in=review_ids).select_related("product")
        
        # 4. Group by Product parent_asin and assign max/average similarity score
        product_scores = {}
        for r in reviews:
            asin = r.product.asin
            review_score = scores_map.get(r.id, 0.0)
            
            if asin not in product_scores:
                product_scores[asin] = {
                    "product": r.product,
                    "max_score": review_score,
                    "reviews": []
                }
            else:
                if review_score > product_scores[asin]["max_score"]:
                    product_scores[asin]["max_score"] = review_score
                    
            product_scores[asin]["reviews"].append({
                "review_text": r.review_text,
                "rating": r.rating,
                "sentiment": r.sentiment,
                "sentiment_score": r.sentiment_score
            })
            
        # 5. Sort products by max score descending
        sorted_products = sorted(product_scores.values(), key=lambda x: x["max_score"], reverse=True)
        
        # 6. Format output (keep top_k)
        results = []
        for item in sorted_products[:top_k]:
            prod = item["product"]
            # Attach temporary attributes for serialization / hybrid engine
            prod.similarity_score = item["max_score"]
            prod.matched_reviews = item["reviews"][:3] # keep top 3 matching reviews as context
            results.append(prod)
            
        logger.info(f"Semantic search returned {len(results)} products.")
        return results
