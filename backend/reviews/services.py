from typing import List
from django.db import transaction
from .models import Review
from products.models import Product
from ml.sentiment import SentimentAnalyzer

class ReviewService:
    @staticmethod
    def get_by_product(asin: str) -> List[Review]:
        return Review.objects.filter(product__asin=asin)

    @staticmethod
    def get_by_user(reviewer_id: str) -> List[Review]:
        return Review.objects.filter(reviewer_id=reviewer_id)

    @staticmethod
    def create_review(data: dict) -> Review:
        asin = data.get("asin")
        product = Product.objects.get(asin=asin)
        
        # Analyze sentiment
        text = data.get("review_text", "")
        sentiment_label, sentiment_score = SentimentAnalyzer().analyze(text)
        
        review = Review.objects.create(
            product=product,
            reviewer_id=data.get("reviewer_id"),
            review_text=text,
            rating=int(data.get("rating", 5)),
            verified_purchase=bool(data.get("verified_purchase", False)),
            helpful_votes=int(data.get("helpful_votes", 0)),
            sentiment=sentiment_label,
            sentiment_score=sentiment_score
        )
        return review

    @staticmethod
    @transaction.atomic
    def bulk_insert_reviews(reviews_data: List[dict]):
        """
        Efficient bulk insert of reviews.
        Pre-resolves ASIN strings to product database instances and analyzes sentiment.
        """
        if not reviews_data:
            return
            
        # Get unique ASINs
        asins = {item["parent_asin"] for item in reviews_data if "parent_asin" in item}
        products = {p.asin: p for p in Product.objects.filter(asin__in=asins)}
        
        analyzer = SentimentAnalyzer()
        
        review_objects = []
        for item in reviews_data:
            asin = item.get("parent_asin")
            product_obj = products.get(asin)
            
            if not product_obj:
                # Skip if product doesn't exist (should be resolved by parent products upsert)
                continue
                
            text = item.get("text", "")
            sentiment_label, sentiment_score = analyzer.analyze(text)
            
            review_obj = Review(
                product=product_obj,
                reviewer_id=item.get("user_id"),
                review_text=text,
                rating=int(item.get("rating", 5)),
                verified_purchase=bool(item.get("verified_purchase", False)),
                helpful_votes=int(item.get("helpful_votes", 0)),
                sentiment=sentiment_label,
                sentiment_score=sentiment_score,
                review_date=None # Can be parsed from timestamp if available
            )
            review_objects.append(review_obj)
            
        Review.objects.bulk_create(review_objects)
        return len(review_objects)
