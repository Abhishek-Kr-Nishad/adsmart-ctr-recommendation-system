from django.urls import path
from .views import ProductReviewsView

urlpatterns = [
    path("product/<str:asin>/", ProductReviewsView.as_view(), name="product-reviews"),
]
