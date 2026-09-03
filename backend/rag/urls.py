from django.urls import path
from .views import RAGChatView

urlpatterns = [
    path("", RAGChatView.as_view(), name="rag-chat"),
]
