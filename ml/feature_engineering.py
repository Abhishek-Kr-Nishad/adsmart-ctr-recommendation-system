import logging
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)

class FeatureEngineer:
    def __init__(self):
        pass

    def compute_review_features(self, df):
        """
        Computes features from raw review text and metadata.
        """
        df = df.copy()
        
        # Text lengths
        df["review_length"] = df["text"].fillna("").apply(len)
        df["word_count"] = df["text"].fillna("").apply(lambda x: len(x.split()))
        
        # Helpful vote ratio (smoothed)
        df["helpful_ratio"] = df["helpful_votes"].fillna(0).astype(float) / (df["helpful_votes"].fillna(0).astype(float) + 1.0)
        
        # Readability score (simple representation: avg word length)
        df["avg_word_length"] = df.apply(
            lambda row: row["review_length"] / (row["word_count"] + 1) if row["word_count"] > 0 else 0,
            axis=1
        )
        
        return df

    def compute_aggregate_features(self, reviews_df, products_df):
        """
        Computes aggregates (popularity, rating averages) for brands and categories.
        """
        # Merge reviews and products
        merged = pd.merge(reviews_df, products_df, on="parent_asin", how="left")
        
        # Brand popularity and ratings
        brand_stats = merged.groupby("brand").agg(
            brand_popularity=("id_x", "count"),
            avg_brand_rating=("rating_x", "mean")
        ).reset_index()
        
        # Category popularity and ratings (categories can be list of strings, so we take the first or parse)
        # For simplicity, if category is a list, convert to string
        merged["category_str"] = merged["category"].apply(lambda x: x[0] if isinstance(x, list) and len(x) > 0 else str(x))
        category_stats = merged.groupby("category_str").agg(
            category_popularity=("id_x", "count"),
            avg_category_rating=("rating_x", "mean")
        ).reset_index()
        
        return brand_stats, category_stats

    def build_ctr_features(self, interactions_df, products_df, user_profiles_df, brand_stats=None, category_stats=None):
        """
        Builds user-product interaction features for CTR model training and prediction.
        
        interactions_df: DataFrame with ['user_id', 'parent_asin', 'rating', 'verified_purchase']
        products_df: DataFrame with product details
        user_profiles_df: DataFrame with user preferences
        """
        # Merge interaction with product and user profile
        df = pd.merge(interactions_df, products_df, on="parent_asin", how="left")
        
        # Ensure user_id types match for merge
        df["user_id"] = df["user_id"].astype(str)
        user_profiles_df = user_profiles_df.copy()
        user_profiles_df["user_id"] = user_profiles_df["user_id"].astype(str)
        
        df = pd.merge(df, user_profiles_df, on="user_id", how="left")
        
        # Add brand and category popularity/stats
        if brand_stats is not None:
            df = pd.merge(df, brand_stats, on="brand", how="left")
        else:
            df["brand_popularity"] = 1
            df["avg_brand_rating"] = 3.5
            
        df["category_str"] = df["category"].apply(lambda x: x[0] if isinstance(x, list) and len(x) > 0 else str(x))
        if category_stats is not None:
            df = pd.merge(df, category_stats, on="category_str", how="left")
        else:
            df["category_popularity"] = 1
            df["avg_category_rating"] = 3.5

        # Handle missing stats
        df["brand_popularity"] = df["brand_popularity"].fillna(1)
        df["avg_brand_rating"] = df["avg_brand_rating"].fillna(3.0)
        df["category_popularity"] = df["category_popularity"].fillna(1)
        df["avg_category_rating"] = df["avg_category_rating"].fillna(3.0)
        df["price"] = pd.to_numeric(df["price"], errors="coerce").fillna(19.99)
        df["average_rating"] = df["average_rating"].fillna(3.0)
        df["review_count"] = df["review_count"].fillna(1)
        
        # Calculate text metadata if review text is present
        if "text" in df.columns:
            df = self.compute_review_features(df)
        else:
            df["review_length"] = 0
            df["word_count"] = 0
            df["helpful_ratio"] = 0.0
            df["avg_word_length"] = 0.0
            
        if "sentiment_score" not in df.columns:
            df["sentiment_score"] = 0.0
            
        # 1. Match flags
        df["brand_match"] = df.apply(
            lambda row: 1 if isinstance(row.get("preferred_brands"), list) and row.get("brand") in row["preferred_brands"] else 0,
            axis=1
        )
        df["category_match"] = df.apply(
            lambda row: 1 if isinstance(row.get("preferred_categories"), list) and any(c in row.get("preferred_categories", []) for c in row.get("category", [])) else 0,
            axis=1
        )
        
        # 2. Rating deviations
        # deviation of product rating from average user rating
        df["rating_deviation"] = df["average_rating"] - df["rating"].fillna(3.0)
        
        # Select features to return
        feature_cols = [
            "price",
            "average_rating",
            "review_count",
            "brand_popularity",
            "avg_brand_rating",
            "category_popularity",
            "avg_category_rating",
            "review_length",
            "word_count",
            "helpful_ratio",
            "sentiment_score",
            "brand_match",
            "category_match",
            "rating_deviation"
        ]
        
        # Ensure they are numeric
        for col in feature_cols:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
            
        return df[feature_cols], df.get("label", None)
