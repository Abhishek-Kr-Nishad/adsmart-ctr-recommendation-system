from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.contrib.auth.models import User
from .services import RecommendationService

class RecommendListView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request):
        query = request.query_params.get("query")
        user_id = request.query_params.get("user_id")
        
        # Try to resolve user
        user = None
        if user_id:
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                pass
                
        if not user and request.user.is_authenticated:
            user = request.user
            
        # Fallback to first user in system for demo/local testing
        if not user:
            user = User.objects.first()
            if not user:
                return Response({"error": "No users found. Please register a user first."}, status=status.HTTP_400_BAD_REQUEST)
                
        try:
            service = RecommendationService()
            recommendations = service.get_hybrid_recommendations(user, query=query, top_k=20)
            return Response({
                "user_id": user.id,
                "username": user.username,
                "recommendations": recommendations
            })
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class RecommendClickView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request):
        history_id = request.data.get("history_id")
        
        if not history_id:
            return Response({"error": "history_id is required"}, status=status.HTTP_400_BAD_REQUEST)
            
        success = RecommendationService.mark_clicked(int(history_id))
        if success:
            return Response({"message": "Click registered successfully."})
        return Response({"error": "Recommendation history entry not found"}, status=status.HTTP_404_NOT_FOUND)
