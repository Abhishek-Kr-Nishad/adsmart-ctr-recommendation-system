from django.urls import path, include
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

urlpatterns = [
    # Auth endpoints
    path("register/", include("accounts.urls")),
    path("login/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    
    # Products catalog
    path("products/", include("products.urls")),
    
    # Reviews
    path("reviews/", include("reviews.urls")),
    
    # Semantic Search
    path("search/", include("vector_search.urls")),
    
    # CTR inference
    path("predict/", include("ctr_prediction.urls")),
    
    # Explainability
    path("explain/", include("ctr_prediction.urls")), # Explanations route inside ctr_prediction urls
    
    # Recommendations
    path("recommend/", include("recommendation.urls")),
    
    # RAG LLM Chat assistant
    path("chat/", include("rag.urls")),
    
    # Analytics Dashboard stats
    path("dashboard/", include("analytics.urls")),
]
