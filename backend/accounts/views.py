from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from .serializers import RegisterSerializer, UserProfileSerializer
from .services import AccountService

class RegisterView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            # Return serialized profile info
            profile = AccountService.get_profile(user)
            profile_serializer = UserProfileSerializer(profile)
            return Response(
                {
                    "message": "User registered successfully.",
                    "user": {
                        "id": user.id,
                        "username": user.username,
                        "email": user.email,
                        "profile": profile_serializer.data
                    }
                },
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        profile = AccountService.get_profile(request.user)
        serializer = UserProfileSerializer(profile)
        return Response(serializer.data)
        
    def post(self, request):
        preferred_brands = request.data.get("preferred_brands")
        preferred_categories = request.data.get("preferred_categories")
        
        profile = AccountService.update_preferences(
            request.user,
            preferred_brands=preferred_brands,
            preferred_categories=preferred_categories
        )
        serializer = UserProfileSerializer(profile)
        return Response(
            {
                "message": "Preferences updated successfully.",
                "profile": serializer.data
            }
        )
