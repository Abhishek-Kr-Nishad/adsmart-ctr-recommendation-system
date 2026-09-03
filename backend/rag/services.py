import logging
from django.conf import settings
from django.contrib.auth.models import User
from vector_search.services import VectorSearchService
from ml.rag_pipeline import RAGPipeline, get_llm_client
from products.serializers import ProductSerializer

logger = logging.getLogger(__name__)

class RAGService:
    def __init__(self):
        self.search_service = VectorSearchService()
        
        # Initialize LLM client from django settings
        self.llm_client = get_llm_client(
            provider=settings.LLM_PROVIDER,
            model_name=settings.LLM_MODEL,
            api_key=settings.LLM_API_KEY,
            api_url=settings.LLM_API_URL
        )
        self.pipeline = RAGPipeline(llm_client=self.llm_client)

    def generate_chat_recommendation(self, query: str, user: User) -> dict:
        """
        Executes RAG by running semantic search, grabbing the top matching product,
        passing details and reviews to the LLM client, and returning the structured response.
        """
        if not query or not query.strip():
            return {
                "answer": "Hello! I can help you find products semantically. Ask me questions like 'I need a charger that doesn't overheat'.",
                "product": None,
                "context_reviews": []
            }
            
        logger.info(f"Generating RAG chat recommendation for query: '{query}'")
        
        # 1. Semantic search to get top products + matching reviews
        products = self.search_service.search_products(query, top_k=3)
        
        if not products:
            return {
                "answer": "I couldn't find any products semantically matching your query in our catalog.",
                "product": None,
                "context_reviews": []
            }
            
        # Select the best matching product (top 1)
        best_product = products[0]
        
        # Convert product metadata
        product_metadata = {
            "title": best_product.title,
            "brand": best_product.brand,
            "description": best_product.description,
            "average_rating": best_product.average_rating,
            "price": float(best_product.price),
            "review_count": best_product.review_count
        }
        
        # Context reviews from product
        context_reviews = getattr(best_product, "matched_reviews", [])
        
        # 2. Run LLM explanation generation
        answer = self.pipeline.generate_explanation(
            query=query,
            product_metadata=product_metadata,
            reviews=context_reviews
        )
        
        # 3. Format output
        return {
            "answer": answer,
            "product": ProductSerializer(best_product).data,
            "context_reviews": context_reviews
        }
