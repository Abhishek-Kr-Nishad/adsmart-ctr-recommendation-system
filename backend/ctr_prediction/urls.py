from django.urls import path
from .views import CTRPredictView, CTRExplainView

urlpatterns = [
    path("predict/", CTRPredictView.as_view(), name="ctr-predict"),
    path("explain/", CTRExplainView.as_view(), name="ctr-explain"),
]
