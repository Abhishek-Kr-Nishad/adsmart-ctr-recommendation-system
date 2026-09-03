from django.urls import path
from .views import RecommendListView, RecommendClickView

urlpatterns = [
    path("", RecommendListView.as_view(), name="recommend-list"),
    path("click/", RecommendClickView.as_view(), name="recommend-click"),
]
