from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.contrib.auth.models import User
from products.models import Product
from .services import CTRPredictionService

class CTRPredictView(APIView):
    permission_classes = [AllowAny] # Allow viewing predictions
    
    def post(self, request):
        product_asin = request.data.get("product_id") or request.data.get("asin")
        user_id = request.data.get("user_id")
        
        if not product_asin:
            return Response({"error": "product_id (ASIN) is required"}, status=status.HTTP_400_BAD_REQUEST)
            
        # Try to resolve user
        user = None
        if user_id:
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                pass
        
        if not user and request.user.is_authenticated:
            user = request.user
            
        # Fallback default user for testing if none is authenticated/provided
        if not user:
            user = User.objects.first()
            if not user:
                return Response({"error": "No users exist in the system. Register a user first."}, status=status.HTTP_400_BAD_REQUEST)

        # Resolve product
        try:
            product = Product.objects.get(asin=product_asin)
        except Product.DoesNotExist:
            return Response({"error": f"Product with ASIN {product_asin} not found"}, status=status.HTTP_404_NOT_FOUND)

        try:
            service = CTRPredictionService()
            ctr_prob = service.predict(user, product)
            return Response({
                "user_id": user.id,
                "username": user.username,
                "asin": product.asin,
                "product_title": product.title,
                "ctr_score": ctr_prob
            })
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CTRExplainView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request):
        product_asin = request.query_params.get("product_id") or request.query_params.get("asin")
        user_id = request.query_params.get("user_id")
        
        if not product_asin:
            return Response({"error": "product_id parameter is required"}, status=status.HTTP_400_BAD_REQUEST)
            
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
                return Response({"error": "No users exist in the system."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            product = Product.objects.get(asin=product_asin)
        except Product.DoesNotExist:
            return Response({"error": f"Product with ASIN {product_asin} not found"}, status=status.HTTP_404_NOT_FOUND)

        try:
            service = CTRPredictionService()
            explanation = service.explain(user, product)
            return Response(explanation)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
