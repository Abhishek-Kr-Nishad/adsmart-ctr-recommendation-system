from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from .services import AnalyticsService

class DashboardAnalyticsView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request):
        try:
            analytics_data = AnalyticsService.get_dashboard_analytics()
            return Response(analytics_data)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
