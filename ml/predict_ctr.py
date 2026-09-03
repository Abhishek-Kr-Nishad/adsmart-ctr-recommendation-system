import os
import json
import logging
import pickle
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

class CTRPredictor:
    def __init__(self, model_dir="models"):
        self.model_dir = model_dir
        self.model_path = os.path.join(self.model_dir, "best_ctr_model.pkl")
        self.metadata_path = os.path.join(self.model_dir, "model_metadata.json")
        self.model = None
        self.metadata = None
        self.feature_names = []
        self._load_model()

    def _load_model(self):
        if os.path.exists(self.model_path) and os.path.exists(self.metadata_path):
            try:
                with open(self.model_path, "rb") as f:
                    self.model = pickle.load(f)
                with open(self.metadata_path, "r") as f:
                    self.metadata = json.load(f)
                self.feature_names = self.metadata.get("feature_names", [])
                logger.info(f"Loaded CTR model: {self.metadata.get('best_model_name')} trained on {self.metadata.get('date')}")
            except Exception as e:
                logger.error(f"Error loading CTR model: {e}. Inference will fall back to baseline.")
                self.model = None
        else:
            logger.warning("CTR model files not found. Predictor will run in fallback baseline mode.")

    def predict_probability(self, features_df):
        """
        Predicts CTR probability for the input features DataFrame.
        Returns a numpy array of shape (N,) containing probabilities.
        """
        # If no model is loaded, fallback to rating/popularity baseline
        if self.model is None:
            # Baseline probability derived from product rating and brand matches
            # Let's say baseline is 0.1, added with rating normalized score
            # features_df has "average_rating", "brand_match", "category_match"
            probs = []
            for _, row in features_df.iterrows():
                rating_contrib = (row.get("average_rating", 3.0) / 5.0) * 0.1
                match_contrib = (row.get("brand_match", 0) * 0.05) + (row.get("category_match", 0) * 0.05)
                prob = 0.05 + rating_contrib + match_contrib
                # clip to range [0, 1]
                probs.append(min(max(prob, 0.0), 1.0))
            return np.array(probs, dtype=np.float32)

        # Align columns with model expectations
        df_aligned = features_df.copy()
        for col in self.feature_names:
            if col not in df_aligned.columns:
                df_aligned[col] = 0.0
                
        # Select and order columns as during training
        X = df_aligned[self.feature_names]
        
        try:
            if hasattr(self.model, "predict_proba"):
                return self.model.predict_proba(X)[:, 1]
            elif hasattr(self.model, "predict"):
                return self.model.predict(X).astype(np.float32)
        except Exception as e:
            logger.error(f"Error during CTR inference: {e}. Returning baseline probability.")
            return np.full(len(features_df), 0.1, dtype=np.float32)
