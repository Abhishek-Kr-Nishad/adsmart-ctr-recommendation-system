from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from .serializers import ProductSerializer
from .services import ProductService

class ProductListView(APIView):
    permission_classes = [AllowAny] # Allow viewing products publicly
    
    def get(self, request):
        brand = request.query_params.get("brand")
        category = request.query_params.get("category")
        min_price = request.query_params.get("min_price")
        max_price = request.query_params.get("max_price")
        search = request.query_params.get("search")
        
        # Convert prices
        try:
            min_price = float(min_price) if min_price else None
            max_price = float(max_price) if max_price else None
        except ValueError:
            return Response({"error": "Invalid price filters"}, status=status.HTTP_400_BAD_REQUEST)
            
        products = ProductService.filter_products(
            brand=brand,
            category=category,
            min_price=min_price,
            max_price=max_price,
            search_query=search
        )
        serializer = ProductSerializer(products, many=True)
        return Response(serializer.data)


class ProductDetailView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request, pk):
        product = None
        try:
            # Only try get_by_id if pk is numeric
            product_id = int(pk)
            product = ProductService.get_by_id(product_id)
        except ValueError:
            pass
            
        if not product:
            # Fallback check if pk is ASIN string
            product = ProductService.get_by_asin(pk)
            
        if not product:
            return Response({"error": "Product not found"}, status=status.HTTP_404_NOT_FOUND)
            
        serializer = ProductSerializer(product)
        return Response(serializer.data)
