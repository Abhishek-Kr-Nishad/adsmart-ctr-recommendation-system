from django.db import models
from django.contrib.auth.models import User
from products.models import Product

class RecommendationHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="recommendation_history")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    ctr_score = models.FloatField()
    similarity_score = models.FloatField()
    popularity_score = models.FloatField()
    final_score = models.FloatField()
    clicked = models.BooleanField(default=False)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Recommendation for {self.user.username}: {self.product.asin} (Score: {self.final_score:.4f})"
