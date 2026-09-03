from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.contrib.auth.models import User
from .services import RAGService

class RAGChatView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request):
        query = request.data.get("query")
        user_id = request.data.get("user_id")
        
        if not query:
            return Response({"error": "query parameter is required"}, status=status.HTTP_400_BAD_REQUEST)
            
        user = None
        if user_id:
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                pass
                
        if not user and request.user.is_authenticated:
            user = request.user
            
        if not user:
            user = User.objects.first()
            if not user:
                return Response({"error": "No users found in the system."}, status=status.HTTP_400_BAD_REQUEST)
                
        try:
            service = RAGService()
            chat_response = service.generate_chat_recommendation(query, user)
            return Response(chat_response)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
