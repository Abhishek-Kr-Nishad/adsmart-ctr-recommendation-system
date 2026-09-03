from rest_framework import serializers
from django.contrib.auth.models import User
from .models import UserProfile

class UserProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.CharField(source="user.email", read_only=True)
    
    class Model:
        model = UserProfile
        fields = [
            "id",
            "username",
            "email",
            "role",
            "preferred_brands",
            "preferred_categories",
            "purchase_history",
            "search_history"
        ]

    # Explicitly list fields since ModelSerializer auto-discovery is sometimes strict with source fields
    class Meta:
        model = UserProfile
        fields = [
            "id",
            "username",
            "email",
            "role",
            "preferred_brands",
            "preferred_categories",
            "purchase_history",
            "search_history"
        ]


class UserSerializer(serializers.ModelSerializer):
    profile = UserProfileSerializer(read_only=True)
    
    class Meta:
        model = User
        fields = ["id", "username", "email", "profile"]


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)
    role = serializers.CharField(write_only=True, default="CUSTOMER")
    
    class Meta:
        model = User
        fields = ["username", "password", "email", "role"]
        
    def validate_role(self, value):
        choices = [choice[0] for choice in UserProfile.ROLE_CHOICES]
        if value not in choices:
            raise serializers.ValidationError("Invalid user role.")
        return value
        
    def create(self, validated_data):
        role = validated_data.pop("role", "CUSTOMER")
        user = User.objects.create_user(
            username=validated_data["username"],
            password=validated_data["password"],
            email=validated_data.get("email", "")
        )
        # Create UserProfile
        UserProfile.objects.create(user=user, role=role)
        return user
