import os
import logging
import pickle
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

try:
    import shap
    has_shap = True
except ImportError:
    has_shap = False

class SHAPExplainerService:
    def __init__(self, model_dir="models"):
        self.model_dir = model_dir
        self.model_path = os.path.join(self.model_dir, "best_ctr_model.pkl")
        self.metadata_path = os.path.join(self.model_dir, "model_metadata.json")
        self.model = None
        self.feature_names = []
        self.explainer = None
        self._initialize()

    def _initialize(self):
        if not has_shap:
            logger.warning("SHAP library is not installed. SHAP explainability will run in mockup mode.")
            return

        if os.path.exists(self.model_path) and os.path.exists(self.metadata_path):
            try:
                with open(self.model_path, "rb") as f:
                    self.model = pickle.load(f)
                with open(self.metadata_path, "r") as f:
                    metadata = json.load(f)
                self.feature_names = metadata.get("feature_names", [])
                
                # Initialize SHAP explainer lazily
                # TreeExplainer is ideal for tree models (XGBoost, LGBM, CatBoost, RF)
                # For LogisticRegression, LinearExplainer is used
                model_class_name = type(self.model).__name__
                logger.info(f"Initializing SHAP explainer for model class: {model_class_name}...")
                
                if model_class_name in ["XGBClassifier", "LGBMClassifier", "CatBoostClassifier", "RandomForestClassifier"]:
                    self.explainer = shap.TreeExplainer(self.model)
                else:
                    self.explainer = shap.Explainer(self.model)
                logger.info("SHAP explainer initialized successfully.")
            except Exception as e:
                logger.error(f"Error initializing SHAP explainer: {e}. Fallback to mock explainability.")
                self.explainer = None
        else:
            logger.warning("No trained CTR model found. SHAP will fall back to mock explainability.")

    def explain_prediction(self, features_df):
        """
        Explains a single prediction.
        features_df: 1-row pandas DataFrame containing features
        Returns:
            dict containing base_value, prediction, and feature_contributions list
        """
        # Ensure it has exactly 1 row
        if len(features_df) != 1:
            features_df = features_df.iloc[[0]]

        # Ensure correct features are present
        if self.feature_names:
            features_aligned = features_df.copy()
            for col in self.feature_names:
                if col not in features_aligned.columns:
                    features_aligned[col] = 0.0
            X = features_aligned[self.feature_names]
        else:
            X = features_df

        # If SHAP or model is not loaded, return structured mock explanations
        if not has_shap or self.explainer is None or self.model is None:
            return self._generate_mock_explanation(X)

        try:
            # Generate SHAP values
            shap_values = self.explainer(X)
            
            # Support different shapes of SHAP outputs (binary classifications usually output list/array for class 1)
            # shap_values can be an Explanation object
            if hasattr(shap_values, "values"):
                # For classification, check dimension
                # If shape is (1, F, 2), pick the values for class 1
                vals = shap_values.values
                base_val = shap_values.base_values
                
                if len(vals.shape) == 3: # (num_samples, num_features, num_classes)
                    vals = vals[0, :, 1]
                    base_val = base_val[0, 1] if isinstance(base_val, np.ndarray) else base_val
                elif len(vals.shape) == 2: # (num_samples, num_features)
                    vals = vals[0]
                    base_val = base_val[0] if isinstance(base_val, np.ndarray) else base_val
                else:
                    vals = vals.flatten()
            else:
                # Fallback if old SHAP api
                vals = self.explainer.shap_values(X)
                if isinstance(vals, list) and len(vals) == 2:
                    vals = vals[1][0]
                else:
                    vals = vals[0]
                base_val = getattr(self.explainer, "expected_value", 0.5)
                if isinstance(base_val, (list, np.ndarray)) and len(base_val) == 2:
                    base_val = base_val[1]

            feature_contributions = []
            for col, val in zip(X.columns, vals):
                feature_contributions.append({
                    "feature": col,
                    "shap_value": float(val),
                    "feature_value": float(X[col].iloc[0])
                })

            # Sort by absolute SHAP value (most influential first)
            feature_contributions.sort(key=lambda x: abs(x["shap_value"]), reverse=True)
            
            # Get prediction probability
            if hasattr(self.model, "predict_proba"):
                pred_prob = float(self.model.predict_proba(X)[0, 1])
            else:
                pred_prob = float(base_val + sum(vals)) # simple sum approximation

            return {
                "base_value": float(base_val),
                "prediction": pred_prob,
                "feature_contributions": feature_contributions
            }
        except Exception as e:
            logger.error(f"Failed to calculate SHAP values: {e}. Returning mock explanation.")
            return self._generate_mock_explanation(X)

    def _generate_mock_explanation(self, X):
        """
        Generates realistic simulated SHAP feature contributions for testing.
        """
        # Baseline probability: 0.15
        base_value = 0.15
        
        # Simulating feature contributions
        contributions = []
        
        # High positive impact if brand_match or category_match is 1
        brand_match = float(X.get("brand_match", pd.Series([0.0])).iloc[0])
        category_match = float(X.get("category_match", pd.Series([0.0])).iloc[0])
        avg_rating = float(X.get("average_rating", pd.Series([3.5])).iloc[0])
        price = float(X.get("price", pd.Series([19.99])).iloc[0])
        sentiment = float(X.get("sentiment_score", pd.Series([0.0])).iloc[0])
        
        contributions.append({"feature": "brand_match", "shap_value": 0.08 if brand_match > 0 else -0.01, "feature_value": brand_match})
        contributions.append({"feature": "category_match", "shap_value": 0.05 if category_match > 0 else -0.01, "feature_value": category_match})
        contributions.append({"feature": "average_rating", "shap_value": 0.04 * (avg_rating - 3.0), "feature_value": avg_rating})
        contributions.append({"feature": "sentiment_score", "shap_value": 0.06 * sentiment, "feature_value": sentiment})
        contributions.append({"feature": "price", "shap_value": -0.03 if price > 50 else 0.01, "feature_value": price})
        contributions.append({"feature": "helpful_ratio", "shap_value": 0.02, "feature_value": 0.8})
        
        # Calculate final simulated probability
        total_contrib = sum(c["shap_value"] for c in contributions)
        prediction = base_value + total_contrib
        prediction = min(max(prediction, 0.0), 1.0)
        
        contributions.sort(key=lambda x: abs(x["shap_value"]), reverse=True)
        
        return {
            "base_value": base_value,
            "prediction": prediction,
            "feature_contributions": contributions
        }

# Global json helper
import json
