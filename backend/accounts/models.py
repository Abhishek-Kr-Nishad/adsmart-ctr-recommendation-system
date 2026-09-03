from django.db import models
from django.contrib.auth.models import User

class UserProfile(models.Model):
    ROLE_CHOICES = [
        ("ADMIN", "Admin"),
        ("CUSTOMER", "Customer"),
        ("ANALYST", "Analyst"),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="CUSTOMER")
    preferred_brands = models.JSONField(default=list, blank=True)
    preferred_categories = models.JSONField(default=list, blank=True)
    purchase_history = models.JSONField(default=list, blank=True)  # List of ASIN strings
    search_history = models.JSONField(default=list, blank=True)      # List of query strings
    user_embedding = models.BinaryField(null=True, blank=True)     # Binary representation of preferences
    
    def __str__(self):
        return f"{self.user.username} ({self.role})"
