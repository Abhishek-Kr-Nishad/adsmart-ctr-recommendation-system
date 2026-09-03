import logging
import pandas as pd
from django.contrib.auth.models import User
from django.db.models import Avg
from products.models import Product
from reviews.models import Review
from accounts.models import UserProfile
from ml.feature_engineering import FeatureEngineer
from ml.predict_ctr import CTRPredictor
from ml.shap_analysis import SHAPExplainerService

logger = logging.getLogger(__name__)

class CTRPredictionService:
    def __init__(self):
        self.predictor = CTRPredictor()
        self.feature_engineer = FeatureEngineer()
        self.shap_service = SHAPExplainerService()

    def _get_aggregated_features(self, user: User, product: Product) -> pd.DataFrame:
        """
        Dynamically queries the DB to construct a feature vector matching the model's schema.
        """
        try:
            profile = UserProfile.objects.get(user=user)
        except UserProfile.DoesNotExist:
            profile = UserProfile(user=user)

        brand = product.brand or "Unknown"
        
        # Get category string (pick first one for matching stats)
        category_list = product.category
        category_str = category_list[0] if isinstance(category_list, list) and len(category_list) > 0 else str(category_list)

        # 1. ORM aggregates
        brand_reviews = Review.objects.filter(product__brand=brand)
        brand_popularity = brand_reviews.count()
        avg_brand_rating = brand_reviews.aggregate(Avg("rating"))["rating__avg"] or 3.5

        # Category aggregates (safe contains search or fallback for SQLite)
        try:
            category_reviews = Review.objects.filter(product__category__contains=category_str)
            category_popularity = category_reviews.count()
            avg_category_rating = category_reviews.aggregate(Avg("rating"))["rating__avg"] or 3.5
        except Exception:
            # Fallback for SQLite which doesn't support __contains on JSONField
            all_reviews = Review.objects.all().select_related("product")
            category_reviews = [r for r in all_reviews if isinstance(r.product.category, list) and category_str in r.product.category]
            category_popularity = len(category_reviews)
            avg_rating = sum(r.rating for r in category_reviews) / len(category_reviews) if category_reviews else 3.5
            avg_category_rating = avg_rating

        # 2. Construct dict
        features_dict = {
            "price": float(product.price),
            "average_rating": float(product.average_rating),
            "review_count": int(product.review_count),
            "brand_popularity": int(brand_popularity or 1),
            "avg_brand_rating": float(avg_brand_rating),
            "category_popularity": int(category_popularity or 1),
            "avg_category_rating": float(avg_category_rating),
            "review_length": 0.0, # Prediction time review features are zeroed or averaged
            "word_count": 0.0,
            "helpful_ratio": 0.0,
            "sentiment_score": 0.0,
            "brand_match": 1.0 if brand in profile.preferred_brands else 0.0,
            "category_match": 1.0 if any(c in profile.preferred_categories for c in category_list) else 0.0,
            "rating_deviation": float(product.average_rating - 3.5) # Deviation from neutral baseline
        }
        
        return pd.DataFrame([features_dict])

    def predict(self, user: User, product: Product) -> float:
        features_df = self._get_aggregated_features(user, product)
        prob = self.predictor.predict_probability(features_df)[0]
        return float(prob)

    def explain(self, user: User, product: Product) -> dict:
        features_df = self._get_aggregated_features(user, product)
        explanation = self.shap_service.explain_prediction(features_df)
        return explanation
