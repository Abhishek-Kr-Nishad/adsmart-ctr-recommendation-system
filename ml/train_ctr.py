import os
import time
import json
import logging
import pickle
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score
)

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# Fallback imports for ML libraries
try:
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import RandomForestClassifier
    has_sklearn = True
except ImportError:
    has_sklearn = False

try:
    import xgboost as xgb
    has_xgb = True
except ImportError:
    has_xgb = False

try:
    import lightgbm as lgb
    has_lgb = True
except ImportError:
    has_lgb = False

try:
    import catboost as cb
    has_catboost = True
except ImportError:
    has_catboost = False

try:
    import mlflow
    has_mlflow = True
except ImportError:
    has_mlflow = False


class CTRTrainer:
    def __init__(self, model_dir="models"):
        self.model_dir = model_dir
        os.makedirs(self.model_dir, exist_ok=True)
        
        if has_mlflow:
            try:
                mlflow.set_experiment("AdSmartAI_CTR_Prediction")
            except Exception as e:
                logger.warning(f"Failed to setup MLflow experiment: {e}")

    def get_candidate_models(self):
        models = {}
        if has_sklearn:
            models["LogisticRegression"] = LogisticRegression(max_iter=1000, random_state=42)
            models["RandomForest"] = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42)
        if has_xgb:
            models["XGBoost"] = xgb.XGBClassifier(n_estimators=100, max_depth=6, learning_rate=0.1, random_state=42, eval_metric="logloss")
        if has_lgb:
            models["LightGBM"] = lgb.LGBMClassifier(n_estimators=100, max_depth=6, learning_rate=0.1, random_state=42, verbose=-1)
        if has_catboost:
            models["CatBoost"] = cb.CatBoostClassifier(iterations=100, depth=6, learning_rate=0.1, random_state=42, verbose=0)
            
        if not models:
            raise RuntimeError("No machine learning libraries (scikit-learn, xgboost, lightgbm, catboost) are available.")
        return models

    def train_and_compare(self, X, y, test_size=0.2):
        """
        Trains all available models, compares them, logs to MLflow, and saves the best model.
        """
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=test_size, random_state=42, stratify=y)
        
        candidate_models = self.get_candidate_models()
        best_model_name = None
        best_model = None
        best_roc_auc = -1.0
        best_metrics = {}
        
        logger.info(f"Training models on {X_train.shape[0]} samples. Testing on {X_test.shape[0]} samples.")
        
        for name, model in candidate_models.items():
            logger.info(f"Training model: {name}...")
            start_time = time.time()
            
            # Train
            model.fit(X_train, y_train)
            train_time = time.time() - start_time
            
            # Predict
            preds = model.predict(X_test)
            if hasattr(model, "predict_proba"):
                probs = model.predict_proba(X_test)[:, 1]
            else:
                probs = preds # fallback if probability prediction is not supported
                
            # Evaluate
            accuracy = accuracy_score(y_test, preds)
            precision = precision_score(y_test, preds, zero_division=0)
            recall = recall_score(y_test, preds, zero_division=0)
            f1 = f1_score(y_test, preds, zero_division=0)
            roc_auc = roc_auc_score(y_test, probs)
            pr_auc = average_precision_score(y_test, probs)
            
            metrics = {
                "accuracy": float(accuracy),
                "precision": float(precision),
                "recall": float(recall),
                "f1_score": float(f1),
                "roc_auc": float(roc_auc),
                "pr_auc": float(pr_auc),
                "training_time_sec": float(train_time)
            }
            
            logger.info(f"{name} Results: ROC-AUC={roc_auc:.4f}, F1-Score={f1:.4f}")
            
            # Log to MLflow if available
            if has_mlflow:
                try:
                    with mlflow.start_run(run_name=name):
                        mlflow.log_params(model.get_params() if hasattr(model, "get_params") else {})
                        mlflow.log_metrics(metrics)
                        # Log model to MLflow registry
                        mlflow.sklearn.log_model(model, "model")
                except Exception as e:
                    logger.warning(f"Error logging to MLflow for {name}: {e}")
            
            # Check if best
            if roc_auc > best_roc_auc:
                best_roc_auc = roc_auc
                best_model_name = name
                best_model = model
                best_metrics = metrics
                
        # Save best model
        model_path = os.path.join(self.model_dir, "best_ctr_model.pkl")
        with open(model_path, "wb") as f:
            pickle.dump(best_model, f)
            
        metadata = {
            "best_model_name": best_model_name,
            "metrics": best_metrics,
            "feature_names": list(X.columns),
            "timestamp": time.time(),
            "date": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        
        metadata_path = os.path.join(self.model_dir, "model_metadata.json")
        with open(metadata_path, "w") as f:
            json.dump(metadata, f, indent=4)
            
        logger.info(f"Best model saved: {best_model_name} with ROC-AUC {best_roc_auc:.4f}")
        return best_model_name, best_metrics
