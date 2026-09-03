from typing import Optional, List
from django.db.models import Q
from .models import Product

class ProductService:
    @staticmethod
    def get_by_id(product_id: int) -> Optional[Product]:
        try:
            return Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return None

    @staticmethod
    def get_by_asin(asin: str) -> Optional[Product]:
        try:
            return Product.objects.get(asin=asin)
        except Product.DoesNotExist:
            return None

    @staticmethod
    def filter_products(
        brand: Optional[str] = None,
        category: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        search_query: Optional[str] = None,
        limit: int = 50
    ) -> List[Product]:
        queryset = Product.objects.all()
        
        if brand:
            queryset = queryset.filter(brand__iexact=brand)
        if category:
            queryset = queryset.filter(category__contains=category)
        if min_price is not None:
            queryset = queryset.filter(price__gte=min_price)
        if max_price is not None:
            queryset = queryset.filter(price__lte=max_price)
        if search_query:
            queryset = queryset.filter(
                Q(title__icontains=search_query) | 
                Q(brand__icontains=search_query) | 
                Q(description__icontains=search_query)
            )
            
        return queryset[:limit]

    @staticmethod
    def create_or_update_product(data: dict) -> Product:
        asin = data.get("asin")
        if not asin:
            raise ValueError("ASIN is required to create or update a product.")
            
        product, created = Product.objects.get_or_create(asin=asin)
        product.title = data.get("title", product.title)
        product.brand = data.get("brand", product.brand)
        product.category = data.get("category", product.category)
        product.description = data.get("description", product.description)
        product.image_url = data.get("image_url", product.image_url)
        product.average_rating = float(data.get("average_rating", product.average_rating))
        product.review_count = int(data.get("review_count", product.review_count))
        product.price = float(data.get("price", product.price))
        product.save()
        return product
