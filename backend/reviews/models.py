from django.db import models
from products.models import Product

class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews")
    reviewer_id = models.CharField(max_length=50, db_index=True)
    review_text = models.TextField(null=True, blank=True)
    rating = models.IntegerField(default=5)
    verified_purchase = models.BooleanField(default=False)
    helpful_votes = models.IntegerField(default=0)
    review_date = models.DateTimeField(null=True, blank=True)
    
    # NLP details
    sentiment = models.CharField(max_length=20, default="NEUTRAL")
    sentiment_score = models.FloatField(default=0.0)
    embedding_generated = models.BooleanField(default=False)
    
    def __str__(self):
        return f"Review by {self.reviewer_id} for {self.product.asin} ({self.rating} stars)"
