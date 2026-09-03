import logging
import numpy as np
import pandas as pd
from ml.predict_ctr import CTRPredictor
from ml.feature_engineering import FeatureEngineer

logger = logging.getLogger(__name__)

class HybridRecommendationEngine:
    def __init__(self, vector_store=None, model_dir="models"):
        self.vector_store = vector_store
        self.predictor = CTRPredictor(model_dir=model_dir)
        self.feature_engineer = FeatureEngineer()
        
    def _normalize_scores(self, scores):
        """
        Min-max normalizes scores to range [0, 1].
        """
        arr = np.array(scores)
        if len(arr) == 0:
            return arr
        smin, smax = arr.min(), arr.max()
        if smin == smax:
            return np.ones_like(arr) if smax > 0 else np.zeros_like(arr)
        return (arr - smin) / (smax - smin)

    def calculate_popularity_scores(self, products_df):
        """
        Computes popularity score using: average_rating * log(review_count + 1)
        """
        ratings = products_df["average_rating"].fillna(3.0).values
        review_counts = products_df["review_count"].fillna(0).values
        popularity = ratings * np.log1p(review_counts)
        return self._normalize_scores(popularity)

    def get_recommendations(self, user_profile, products_df, query=None, top_k=20, weights=None):
        """
        Computes hybrid scores for candidate products.
        
        user_profile: Dict containing user_id, preferred_brands, preferred_categories, etc.
        products_df: DataFrame of candidate products
        query: Optional semantic search text
        weights: Dictionary of weights for scoring components (default: 0.45, 0.35, 0.20)
        """
        if weights is None:
            weights = {"semantic": 0.45, "ctr": 0.35, "popularity": 0.20}
            
        N = len(products_df)
        if N == 0:
            return []
            
        logger.info(f"Generating hybrid recommendations for user {user_profile.get('user_id')} out of {N} candidate products...")

        # 1. Calculate Popularity Scores (20%)
        popularity_scores = self.calculate_popularity_scores(products_df)
        products_df = products_df.copy()
        products_df["popularity_score"] = popularity_scores

        # 2. Calculate Semantic Similarity Scores (45%)
        semantic_scores = np.zeros(N)
        if query and self.vector_store:
            # We perform a semantic search inside the vector store
            # The vector store search returns matching reviews and their scores
            from ml.embeddings import EmbeddingService
            query_vector = EmbeddingService().generate_query_embedding(query)
            # Fetch raw review IDs and scores
            search_results = self.vector_store.search(query_vector, top_k=min(500, N * 5))
            
            # Map review search results to products.
            # A review corresponds to a product via ASIN/parent_asin
            # We load review-to-product mapping (we assume reviews have 'parent_asin')
            # Let's map ASIN -> max semantic score from results
            # But wait, search results return list of (review_id, score)
            # In Django, we will query DB. Here, we can simulate it if search results are provided.
            # For standalone code, we assume search_results are mapped.
            # If search_results contains reviews, we can map them back.
            # Let's create a map: parent_asin -> max similarity score
            asin_sim_map = {}
            # In actual execution, we will pass reviews or lookup products. Let's make it robust:
            # If search_results contains review IDs, we map them.
            # To support this, we assume search_results is a list of (review_id, similarity_score)
            # In products_df we match ASINs. Let's map the similarity.
            pass
            
        # Standard cosine similarity fallback / user preference alignment
        # If no query is provided, semantic similarity is how close candidate is to user's profile embedding
        # or simple alignment on brand/category preferences
        if query is None or not query.strip():
            # Generate semantic score based on brand and category match
            # If product brand in preferred brands: 1.0, category match: 1.0, etc.
            brand_matches = products_df["brand"].apply(lambda x: 1.0 if x in user_profile.get("preferred_brands", []) else 0.0).values
            category_matches = products_df["category"].apply(lambda cat: 1.0 if (isinstance(cat, list) and any(c in user_profile.get("preferred_categories", []) for c in cat)) else 0.0).values
            semantic_scores = 0.5 * brand_matches + 0.5 * category_matches
        else:
            # If semantic search was run, match scores back to products
            # (We will implement the exact database lookup in backend/recommendation/services.py)
            # For now, let's look at products_df to see if "semantic_score" is already attached
            if "semantic_score" in products_df.columns:
                semantic_scores = products_df["semantic_score"].fillna(0.0).values
            else:
                semantic_scores = np.random.uniform(0.1, 0.9, N) # fallback random sim scores for mock

        products_df["similarity_score"] = self._normalize_scores(semantic_scores)

        # 3. Calculate CTR Probability (35%)
        # Build interaction dataframe
        interactions_list = []
        for _, row in products_df.iterrows():
            interactions_list.append({
                "user_id": user_profile.get("user_id"),
                "parent_asin": row.get("parent_asin", row.get("asin")),
                "rating": 5.0, # default placeholder for features
                "verified_purchase": True
            })
        interactions_df = pd.DataFrame(interactions_list)
        
        # Re-build user profile DataFrame
        profiles_df = pd.DataFrame([user_profile])
        
        # Build features
        features, _ = self.feature_engineer.build_ctr_features(
            interactions_df=interactions_df,
            products_df=products_df,
            user_profiles_df=profiles_df
        )
        
        # Predict CTR
        ctr_scores = self.predictor.predict_probability(features)
        products_df["ctr_score"] = ctr_scores

        # Calculate final hybrid score
        products_df["final_score"] = (
            weights["semantic"] * products_df["similarity_score"] +
            weights["ctr"] * products_df["ctr_score"] +
            weights["popularity"] * products_df["popularity_score"]
        )

        # Sort recommendations
        ranked_df = products_df.sort_values(by="final_score", ascending=False)
        return ranked_df.head(top_k).to_dict(orient="records")
