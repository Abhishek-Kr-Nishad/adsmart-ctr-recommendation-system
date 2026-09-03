from django.db import models

class Product(models.Model):
    asin = models.CharField(max_length=50, unique=True, db_index=True)
    title = models.CharField(max_length=500)
    brand = models.CharField(max_length=255, null=True, blank=True)
    category = models.JSONField(default=list, blank=True)
    description = models.TextField(null=True, blank=True)
    image_url = models.URLField(max_length=500, null=True, blank=True)
    average_rating = models.FloatField(default=0.0)
    review_count = models.IntegerField(default=0)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.title[:50]} ({self.asin})"
