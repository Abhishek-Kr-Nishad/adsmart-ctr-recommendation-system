import json
from django.urls import reverse
from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APITestCase
from products.models import Product
from reviews.models import Review
from accounts.models import UserProfile
from recommendation.models import RecommendationHistory

class AdSmartAPITests(APITestCase):
    def setUp(self):
        # Create test user
        self.user = User.objects.create_user(
            username="testuser",
            password="testpassword123",
            email="test@example.com"
        )
        self.profile = UserProfile.objects.create(
            user=self.user,
            role="CUSTOMER",
            preferred_brands=["BrandA"],
            preferred_categories=["Chargers"]
        )
        
        # Create test product
        self.product = Product.objects.create(
            asin="B08226TEST",
            title="Test Fast Charger 25W",
            brand="BrandA",
            category=["Cell Phones & Accessories", "Chargers"],
            description="Intelligent safety chip prevents overheating.",
            price=19.99,
            average_rating=4.5,
            review_count=10
        )
        
        # Create review
        self.review = Review.objects.create(
            product=self.product,
            reviewer_id="reviewer_1",
            review_text="Excellent charger, does not overheat.",
            rating=5,
            verified_purchase=True,
            sentiment="POSITIVE",
            sentiment_score=0.95
        )

    def get_jwt_headers(self):
        # Authenticate and get token
        url = reverse("token_obtain_pair")
        response = self.client.post(url, {
            "username": "testuser",
            "password": "testpassword123"
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        token = response.data["access"]
        return {"HTTP_AUTHORIZATION": f"Bearer {token}"}

    def test_user_registration(self):
        url = reverse("register")
        data = {
            "username": "newuser",
            "password": "newpassword123",
            "email": "new@example.com",
            "role": "ANALYST"
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["user"]["username"], "newuser")
        
        # Verify role was saved
        new_user = User.objects.get(username="newuser")
        self.assertEqual(new_user.profile.role, "ANALYST")

    def test_product_detail(self):
        url = reverse("product-detail", kwargs={"pk": self.product.asin})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["asin"], self.product.asin)

    def test_semantic_search(self):
        url = reverse("semantic-search")
        data = {"query": "charger that doesn't overheat"}
        
        # Semantic search view doesn't restrict permissions by default, runs out-of-the-box
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Search returns a list
        self.assertTrue(isinstance(response.data, list))

    def test_ctr_predict(self):
        url = reverse("ctr-predict")
        headers = self.get_jwt_headers()
        data = {"product_id": self.product.asin}
        
        response = self.client.post(url, data, **headers)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("ctr_score", response.data)

    def test_ctr_explain(self):
        url = reverse("ctr-explain")
        headers = self.get_jwt_headers()
        
        response = self.client.get(url, {"product_id": self.product.asin}, **headers)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("feature_contributions", response.data)

    def test_recommendations(self):
        url = reverse("recommend-list")
        headers = self.get_jwt_headers()
        
        response = self.client.get(url, **headers)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("recommendations", response.data)

    def test_rag_chat(self):
        url = reverse("rag-chat")
        headers = self.get_jwt_headers()
        data = {"query": "overheat charger query"}
        
        response = self.client.post(url, data, **headers)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("answer", response.data)
        
    def test_dashboard_analytics(self):
        url = reverse("dashboard-analytics")
        
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("ctr_analytics", response.data)
