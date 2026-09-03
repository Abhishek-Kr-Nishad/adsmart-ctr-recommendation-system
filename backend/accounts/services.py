from django.contrib.auth.models import User
from .models import UserProfile
from products.models import Product

class AccountService:
    @staticmethod
    def get_profile(user: User) -> UserProfile:
        profile, created = UserProfile.objects.get_or_create(user=user)
        return profile

    @staticmethod
    def update_preferences(user: User, preferred_brands: list, preferred_categories: list) -> UserProfile:
        profile = AccountService.get_profile(user)
        if preferred_brands is not None:
            profile.preferred_brands = list(set(preferred_brands))
        if preferred_categories is not None:
            profile.preferred_categories = list(set(preferred_categories))
        profile.save()
        return profile

    @staticmethod
    def log_search(user: User, query: str) -> UserProfile:
        if not query or not query.strip():
            return AccountService.get_profile(user)
            
        profile = AccountService.get_profile(user)
        history = list(profile.search_history)
        
        # Remove if query already exists to push it to the end (most recent)
        if query in history:
            history.remove(query)
            
        history.append(query)
        # Keep last 50 queries
        profile.search_history = history[-50:]
        profile.save()
        return profile

    @staticmethod
    def log_purchase(user: User, asin: str) -> UserProfile:
        profile = AccountService.get_profile(user)
        history = list(profile.purchase_history)
        
        if asin in history:
            history.remove(asin)
            
        history.append(asin)
        # Keep last 100 purchases
        profile.purchase_history = history[-100:]
        
        # Automatically add product brand/category to preferences
        try:
            product = Product.objects.get(asin=asin)
            if product.brand and product.brand not in profile.preferred_brands:
                profile.preferred_brands.append(product.brand)
            for cat in product.category:
                if cat not in profile.preferred_categories:
                    profile.preferred_categories.append(cat)
        except Product.DoesNotExist:
            pass
            
        profile.save()
        return profile
