"""
NeuroInsight - ASD Data Preprocessor
Handles scaling, encoding, and imputation for the ASD assessment pipeline.
"""
import numpy as np
import pandas as pd
import joblib
import os
from typing import List, Optional


NUMERIC_FEATURES = [
    'age', 'iq_score', 'processing_speed_ms', 'attention_task_accuracy',
    'working_memory_score', 'executive_function_score',
    'pattern_recognition_accuracy', 'imitation_task_score',
    'joint_attention_score', 'theory_of_mind_score',
    'gaze_duration_social_ms', 'eye_contact_percentage',
    'pointing_response_accuracy', 'imitation_response_rate',
    'facial_expression_recognition', 'social_smile_frequency',
    'caretaker_total_score', 'social_communication_composite',
    'behavioral_composite', 'cognitive_composite', 'video_social_composite',
]

ORDINAL_FEATURES = [
    'social_interaction_score', 'communication_verbal_score',
    'communication_nonverbal_score', 'repetitive_behavior_score',
    'sensory_sensitivity_score', 'play_skills_score',
    'emotional_regulation_score', 'routine_rigidity_score',
    'peer_relationship_score', 'attention_focus_score',
    'language_delay_score', 'motor_skills_score', 'self_care_score',
    'anxiety_level_score', 'adaptive_behavior_score',
]

BINARY_FEATURES = [
    'gender', 'family_history_asd', 'premature_birth',
    'birth_complications', 'developmental_delay_history',
    'hand_flapping_detected', 'body_rocking_detected',
    'unusual_posture_detected',
]

COUNT_FEATURES = [
    'gaze_aversion_count', 'joint_attention_episodes',
    'self_stimulatory_behavior_count',
]

CATEGORICAL_FEATURES = ['mood_state']


class ASDPreprocessor:
    """
    Full preprocessing pipeline for ASD assessment data.

    Steps applied:
    1. Missing value imputation (median for numeric, mode for categorical)
    2. Min-Max scaling for continuous numeric features
    3. Ordinal features kept as-is (already 0-4 scale)
    4. Binary and count features kept as-is after imputation
    """

    def __init__(self):
        self.feature_mins_: Optional[pd.Series] = None
        self.feature_maxs_: Optional[pd.Series] = None
        self.medians_: Optional[pd.Series] = None
        self.modes_: Optional[dict] = None
        self.fitted_: bool = False
        self.all_features_: Optional[List[str]] = None

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_all_features(self, df: pd.DataFrame) -> List[str]:
        """Return ordered list of features present in df (excludes target)."""
        present = [f for f in
                   NUMERIC_FEATURES + ORDINAL_FEATURES + BINARY_FEATURES +
                   COUNT_FEATURES + CATEGORICAL_FEATURES
                   if f in df.columns]
        # Include any extra columns that are not 'risk_label'
        extra = [c for c in df.columns if c not in present and c != 'risk_label']
        return present + extra

    def _impute(self, df: pd.DataFrame) -> pd.DataFrame:
        """Impute missing values using learned statistics."""
        df = df.copy()
        for col in df.columns:
            if col == 'risk_label':
                continue
            if df[col].isna().any():
                if col in CATEGORICAL_FEATURES or col in BINARY_FEATURES:
                    fill_val = self.modes_.get(col, 0)
                else:
                    fill_val = self.medians_.get(col, df[col].median())
                df[col] = df[col].fillna(fill_val)
        return df

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def fit(self, X: pd.DataFrame) -> 'ASDPreprocessor':
        """
        Learn statistics from training data.

        Parameters
        ----------
        X : pd.DataFrame
            Training features (may include 'risk_label' column, which is ignored).

        Returns
        -------
        self
        """
        X = X.copy()
        if 'risk_label' in X.columns:
            X = X.drop(columns=['risk_label'])

        self.all_features_ = self._get_all_features(X)

        # Learn medians for numeric/ordinal/count features
        numeric_cols = [c for c in self.all_features_
                        if c in NUMERIC_FEATURES + ORDINAL_FEATURES + COUNT_FEATURES]
        self.medians_ = X[numeric_cols].median()

        # Learn modes for categorical and binary features
        cat_bin_cols = [c for c in self.all_features_
                        if c in CATEGORICAL_FEATURES + BINARY_FEATURES]
        self.modes_ = {}
        for col in cat_bin_cols:
            if col in X.columns:
                mode_val = X[col].mode()
                self.modes_[col] = int(mode_val.iloc[0]) if len(mode_val) > 0 else 0

        # Impute before computing min/max
        X = self._impute(X)

        # Min-Max stats only for continuous numeric features
        scale_cols = [c for c in NUMERIC_FEATURES if c in X.columns]
        self.feature_mins_ = X[scale_cols].min()
        self.feature_maxs_ = X[scale_cols].max()

        self.fitted_ = True
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        """
        Apply preprocessing to data.

        Parameters
        ----------
        X : pd.DataFrame
            Features to transform.

        Returns
        -------
        pd.DataFrame
            Preprocessed features.
        """
        if not self.fitted_:
            raise RuntimeError("ASDPreprocessor must be fitted before transform.")

        # Separate label if present
        label = None
        if 'risk_label' in X.columns:
            label = X['risk_label'].copy()
            X = X.drop(columns=['risk_label'])

        X = X.copy()

        # Impute missing values
        X = self._impute(X)

        # Min-Max scale continuous numeric features
        scale_cols = [c for c in NUMERIC_FEATURES
                      if c in X.columns and c in self.feature_mins_.index]
        for col in scale_cols:
            min_val = self.feature_mins_[col]
            max_val = self.feature_maxs_[col]
            denom = max_val - min_val
            if denom == 0:
                X[col] = 0.0
            else:
                X[col] = (X[col] - min_val) / denom
            X[col] = X[col].clip(0.0, 1.0)

        # Cast ordinal features to int
        for col in ORDINAL_FEATURES:
            if col in X.columns:
                X[col] = X[col].astype(int)

        # Cast binary and count features to int
        for col in BINARY_FEATURES + COUNT_FEATURES:
            if col in X.columns:
                X[col] = X[col].astype(int)

        if label is not None:
            X['risk_label'] = label.values

        return X

    def fit_transform(self, X: pd.DataFrame) -> pd.DataFrame:
        """Fit and transform in one step."""
        return self.fit(X).transform(X)

    def inverse_transform_numeric(self, X: pd.DataFrame) -> pd.DataFrame:
        """Reverse Min-Max scaling for numeric features."""
        if not self.fitted_:
            raise RuntimeError("Must be fitted first.")
        X = X.copy()
        scale_cols = [c for c in NUMERIC_FEATURES
                      if c in X.columns and c in self.feature_mins_.index]
        for col in scale_cols:
            min_val = self.feature_mins_[col]
            max_val = self.feature_maxs_[col]
            X[col] = X[col] * (max_val - min_val) + min_val
        return X

    def save(self, path: str) -> None:
        """Persist preprocessor to disk."""
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        joblib.dump(self, path)
        print(f"Preprocessor saved to {path}")

    @staticmethod
    def load(path: str) -> 'ASDPreprocessor':
        """Load preprocessor from disk."""
        obj = joblib.load(path)
        if not isinstance(obj, ASDPreprocessor):
            raise ValueError(f"Loaded object is not an ASDPreprocessor: {type(obj)}")
        return obj

    def get_feature_names(self) -> List[str]:
        """Return list of feature names seen during fit."""
        if self.all_features_ is None:
            raise RuntimeError("Preprocessor not yet fitted.")
        return [f for f in self.all_features_ if f != 'risk_label']
