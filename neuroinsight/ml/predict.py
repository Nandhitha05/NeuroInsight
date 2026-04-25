"""
NeuroInsight - Prediction Module
ASDPredictor class for single and batch prediction with SHAP explanations.
"""
import os
import sys
import warnings
import numpy as np
import pandas as pd
import joblib
from typing import Dict, Any, List, Optional, Union

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from src.preprocessor import ASDPreprocessor
from src.feature_engineering import ASDFeatureEngineer
from ml.shap_analysis import (
    compute_shap_values,
    get_feature_importance_dict,
    shap_to_json_explanation,
)

LABEL_MAP = {0: 'Low Risk', 1: 'Moderate Risk', 2: 'High Risk'}
RISK_COLORS = {0: '#28a745', 1: '#ffc107', 2: '#dc3545'}
RISK_RECOMMENDATIONS = {
    0: (
        "Low risk indicators present. Continue standard developmental monitoring. "
        "Schedule 6-month follow-up. Encourage continued social engagement activities."
    ),
    1: (
        "Moderate risk indicators identified. Recommend comprehensive developmental evaluation "
        "within 4-6 weeks. Consider early intervention services and speech-language assessment."
    ),
    2: (
        "High risk indicators for ASD. Urgent referral to developmental pediatrician or "
        "child psychiatrist recommended. Initiate early intervention and Applied Behavior "
        "Analysis (ABA) evaluation without delay."
    ),
}

MODEL_FILES = {
    'Logistic Regression': 'logistic_regression.joblib',
    'Random Forest':       'random_forest.joblib',
    'SVM RBF':             'svm_rbf.joblib',
    'Gradient Boosting':   'gradient_boosting.joblib',
    'LightGBM':            'lightgbm.joblib',
}
PRIMARY_MODEL = 'LightGBM'


class ASDPredictor:
    """
    Full-stack ASD risk predictor.

    Usage
    -----
    predictor = ASDPredictor()
    predictor.load_models()
    result = predictor.predict_single(feature_dict)
    """

    def __init__(self, models_dir: str = None):
        self.models_dir = models_dir or os.path.join(_ROOT, 'models')
        self.models: Dict[str, Any]    = {}
        self.preprocessor: Optional[ASDPreprocessor] = None
        self.engineer: ASDFeatureEngineer = ASDFeatureEngineer()
        self.feature_cols: Optional[List[str]] = None
        self._loaded: bool = False

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------

    def load_models(self) -> None:
        """Load all available trained models, preprocessor, and feature list."""
        preprocessor_path  = os.path.join(self.models_dir, 'preprocessor.joblib')
        feature_cols_path  = os.path.join(self.models_dir, 'feature_cols.joblib')

        if not os.path.exists(preprocessor_path):
            raise FileNotFoundError(
                f"Preprocessor not found at {preprocessor_path}. "
                "Run: python run.py --train"
            )

        self.preprocessor = ASDPreprocessor.load(preprocessor_path)
        self.feature_cols = joblib.load(feature_cols_path)
        print(f"Preprocessor loaded. Features: {len(self.feature_cols)}")

        for name, fname in MODEL_FILES.items():
            path = os.path.join(self.models_dir, fname)
            if os.path.exists(path):
                self.models[name] = joblib.load(path)
                print(f"  Loaded: {name}")
            else:
                print(f"  Not found (skipping): {name}")

        if not self.models:
            raise RuntimeError("No models found. Run: python run.py --train")

        self._loaded = True
        print(f"Primary model: {self._primary_model_name()}")

    def _primary_model_name(self) -> str:
        """Return name of primary/best model."""
        if PRIMARY_MODEL in self.models:
            return PRIMARY_MODEL
        return next(iter(self.models))

    def _primary_model(self) -> Any:
        return self.models[self._primary_model_name()]

    # ------------------------------------------------------------------
    # Feature preparation
    # ------------------------------------------------------------------

    def _prepare_single_row(self, feature_dict: Dict[str, Any]) -> pd.DataFrame:
        """Convert a feature dict to a preprocessed 1-row DataFrame."""
        df = pd.DataFrame([feature_dict])
        df = self.engineer.engineer_all(df)

        # Keep only trained feature columns; fill missing with 0
        for col in self.feature_cols:
            if col not in df.columns:
                df[col] = 0.0

        df = df[self.feature_cols]
        df_proc = self.preprocessor.transform(df)
        return df_proc

    def _prepare_batch(self, df: pd.DataFrame) -> pd.DataFrame:
        """Prepare a batch DataFrame for prediction."""
        df = self.engineer.engineer_all(df.copy())
        for col in self.feature_cols:
            if col not in df.columns:
                df[col] = 0.0
        df = df[self.feature_cols]
        return self.preprocessor.transform(df)

    # ------------------------------------------------------------------
    # Prediction
    # ------------------------------------------------------------------

    def predict_single(
        self,
        feature_dict: Dict[str, Any],
        include_shap: bool = True,
        all_models: bool = False,
    ) -> Dict[str, Any]:
        """
        Predict ASD risk for a single patient.

        Parameters
        ----------
        feature_dict : dict of raw feature values
        include_shap : whether to compute SHAP explanation
        all_models   : whether to return predictions from all loaded models

        Returns
        -------
        dict with keys:
            risk_label, risk_class, probability, confidence,
            all_class_probabilities, recommendation,
            shap_explanation, feature_contributions,
            model_predictions (if all_models=True)
        """
        if not self._loaded:
            raise RuntimeError("Models not loaded. Call load_models() first.")

        X_proc = self._prepare_single_row(feature_dict)
        X_arr  = X_proc.values

        model = self._primary_model()
        risk_class = int(model.predict(X_arr)[0])

        proba = model.predict_proba(X_arr)[0] if hasattr(model, 'predict_proba') else None
        if proba is not None:
            all_probs = {
                LABEL_MAP[i]: round(float(p), 4)
                for i, p in enumerate(proba)
            }
            confidence = round(float(proba.max()), 4)
            probability = round(float(proba[risk_class]), 4)
        else:
            all_probs  = {LABEL_MAP[i]: 0.0 for i in range(3)}
            confidence = 0.0
            probability = 0.0

        # SHAP explanation
        shap_explanation = {}
        feature_contributions = {}
        if include_shap:
            try:
                shap_result = compute_shap_values(
                    model, X_arr, feature_names=self.feature_cols
                )
                shap_explanation = shap_to_json_explanation(
                    shap_result, sample_idx=0, class_idx=risk_class
                )
                feature_contributions = {
                    item['feature']: item['shap_value']
                    for item in shap_explanation.get('top_features', [])
                }
            except Exception as e:
                warnings.warn(f"SHAP failed: {e}")
                shap_explanation = {}
                feature_contributions = {}

        result = {
            'risk_class':              risk_class,
            'risk_label':              LABEL_MAP[risk_class],
            'risk_color':              RISK_COLORS[risk_class],
            'probability':             probability,
            'confidence':              confidence,
            'all_class_probabilities': all_probs,
            'recommendation':          RISK_RECOMMENDATIONS[risk_class],
            'shap_explanation':        shap_explanation,
            'feature_contributions':   feature_contributions,
            'primary_model':           self._primary_model_name(),
        }

        if all_models:
            model_preds = {}
            for name, mdl in self.models.items():
                pred_class = int(mdl.predict(X_arr)[0])
                pred_proba = (
                    mdl.predict_proba(X_arr)[0].tolist()
                    if hasattr(mdl, 'predict_proba') else None
                )
                model_preds[name] = {
                    'risk_class': pred_class,
                    'risk_label': LABEL_MAP[pred_class],
                    'probabilities': pred_proba,
                }
            result['model_predictions'] = model_preds

        return result

    def predict_batch(
        self,
        df: pd.DataFrame,
        include_proba: bool = True,
    ) -> pd.DataFrame:
        """
        Predict ASD risk for a batch of patients.

        Parameters
        ----------
        df            : pd.DataFrame with raw feature columns
        include_proba : whether to add per-class probability columns

        Returns
        -------
        pd.DataFrame with added columns:
            risk_class, risk_label, confidence, [proba_0, proba_1, proba_2]
        """
        if not self._loaded:
            raise RuntimeError("Models not loaded. Call load_models() first.")

        X_proc = self._prepare_batch(df)
        X_arr  = X_proc.values
        model  = self._primary_model()

        risk_classes = model.predict(X_arr)
        result_df    = df.copy()
        result_df['risk_class'] = risk_classes
        result_df['risk_label'] = [LABEL_MAP[c] for c in risk_classes]

        if include_proba and hasattr(model, 'predict_proba'):
            proba = model.predict_proba(X_arr)
            result_df['confidence']  = proba.max(axis=1).round(4)
            for i, label in enumerate(['proba_low', 'proba_moderate', 'proba_high']):
                if i < proba.shape[1]:
                    result_df[label] = proba[:, i].round(4)
        else:
            result_df['confidence'] = 0.0

        return result_df

    def get_feature_importance(self, top_k: int = 20) -> Dict[str, float]:
        """Return feature importances from the primary model."""
        if not self._loaded:
            raise RuntimeError("Models not loaded.")
        return get_feature_importance_dict(
            self._primary_model(), self.feature_cols, top_k=top_k
        )

    def is_loaded(self) -> bool:
        return self._loaded


# ---------------------------------------------------------------------------
# Singleton predictor for use by Flask routes
# ---------------------------------------------------------------------------

_predictor_instance: Optional[ASDPredictor] = None


def get_predictor(models_dir: str = None) -> ASDPredictor:
    """
    Return a singleton ASDPredictor, loading models on first call.
    """
    global _predictor_instance
    if _predictor_instance is None or not _predictor_instance.is_loaded():
        _predictor_instance = ASDPredictor(models_dir=models_dir)
        try:
            _predictor_instance.load_models()
        except FileNotFoundError:
            warnings.warn("Models not yet trained. Predictor in offline mode.")
    return _predictor_instance
