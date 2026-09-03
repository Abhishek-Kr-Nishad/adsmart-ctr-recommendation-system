from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from .serializers import ReviewSerializer
from .services import ReviewService

class ProductReviewsView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request, asin):
        reviews = ReviewService.get_by_product(asin)
        serializer = ReviewSerializer(reviews, many=True)
        return Response(serializer.data)
