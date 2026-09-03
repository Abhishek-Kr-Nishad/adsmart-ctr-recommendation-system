from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from .services import VectorSearchService
from products.serializers import ProductSerializer
from accounts.services import AccountService

class SemanticSearchView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request):
        query = request.data.get("query")
        top_k = request.data.get("top_k", 20)
        
        if not query:
            return Response({"error": "Query string is required"}, status=status.HTTP_400_BAD_REQUEST)
            
        # Log search history if user is logged in
        if request.user.is_authenticated:
            AccountService.log_search(request.user, query)
            
        try:
            search_service = VectorSearchService()
            products = search_service.search_products(query, top_k=int(top_k))
            
            # Serialize products and manually attach similarity score & reviews
            serialized_data = []
            for p in products:
                data = ProductSerializer(p).data
                data["similarity_score"] = getattr(p, "similarity_score", 0.0)
                data["matched_reviews"] = getattr(p, "matched_reviews", [])
                serialized_data.append(data)
                
            return Response(serialized_data)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
