import logging
import pandas as pd
from django.contrib.auth.models import User
from products.models import Product
from accounts.models import UserProfile
from accounts.services import AccountService
from vector_search.services import VectorSearchService
from ml.recommendation_engine import HybridRecommendationEngine
from ml.vector_store import FAISSVectorStore
from django.conf import settings
from .models import RecommendationHistory

logger = logging.getLogger(__name__)

class RecommendationService:
    def __init__(self):
        # Initialize engine with vector store
        self.vector_store = FAISSVectorStore(
            index_path=settings.FAISS_INDEX_PATH,
            dimension=settings.FAISS_DIMENSION
        )
        self.engine = HybridRecommendationEngine(vector_store=self.vector_store)
        self.search_service = VectorSearchService()

    def get_hybrid_recommendations(self, user: User, query: str = None, top_k: int = 20) -> list:
        # 1. Retrieve user profile details
        profile = AccountService.get_profile(user)
        user_profile_dict = {
            "user_id": user.id,
            "preferred_brands": profile.preferred_brands,
            "preferred_categories": profile.preferred_categories,
        }

        # 2. Get candidate products
        if query and query.strip():
            # If query exists, restrict candidates to semantically matched products
            candidate_products = self.search_service.search_products(query, top_k=50)
            if not candidate_products:
                # If search returned nothing, fallback to all products
                candidate_products = list(Product.objects.all()[:50])
        else:
            # Fallback candidates: products matching preferences or simply recent products
            candidate_products = list(Product.objects.all()[:50])
            
        if not candidate_products:
            logger.info("No candidate products available for recommendations.")
            return []

        # Convert Django products queryset/list to pandas DataFrame
        products_list = []
        for p in candidate_products:
            products_list.append({
                "id": p.id,
                "parent_asin": p.asin,
                "asin": p.asin,
                "title": p.title,
                "brand": p.brand,
                "category": p.category,
                "description": p.description,
                "image_url": p.image_url,
                "average_rating": p.average_rating,
                "review_count": p.review_count,
                "price": float(p.price),
                # If similarity_score was pre-calculated during vector search, pass it
                "semantic_score": getattr(p, "similarity_score", 0.0)
            })
        products_df = pd.DataFrame(products_list)

        # 3. Compute hybrid scores
        recommendations = self.engine.get_recommendations(
            user_profile=user_profile_dict,
            products_df=products_df,
            query=query,
            top_k=top_k
        )

        # 4. Save results to history and build output records
        output_results = []
        for rec in recommendations:
            try:
                product_obj = Product.objects.get(id=rec["id"])
                
                # Log to RecommendationHistory DB Table
                history_entry = RecommendationHistory.objects.create(
                    user=user,
                    product=product_obj,
                    ctr_score=float(rec["ctr_score"]),
                    similarity_score=float(rec["similarity_score"]),
                    popularity_score=float(rec["popularity_score"]),
                    final_score=float(rec["final_score"])
                )
                
                # Attach history ID to output
                rec["history_id"] = history_entry.id
                output_results.append(rec)
            except Product.DoesNotExist:
                pass
                
        return output_results
        
    @staticmethod
    def mark_clicked(history_id: int):
        """
        Record CTR engagement clicks.
        """
        try:
            entry = RecommendationHistory.objects.get(id=history_id)
            entry.clicked = True
            entry.save()
            
            # Log purchase or search simulation from click
            AccountService.log_purchase(entry.user, entry.product.asin)
            logger.info(f"Logged click engagement on recommendation history ID {history_id}")
            return True
        except RecommendationHistory.DoesNotExist:
            return False
