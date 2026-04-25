"""
NeuroInsight - Model Training Pipeline
Trains 5 classifiers on the ASD assessment dataset and saves them.
"""
import os
import sys
import warnings
import numpy as np
import pandas as pd
import joblib
from typing import Dict, Tuple, Any

from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.svm import SVC
from sklearn.model_selection import cross_val_score, StratifiedKFold
from sklearn.metrics import accuracy_score, f1_score, classification_report
from imblearn.over_sampling import SMOTE

try:
    import lightgbm as lgb
    LGBM_AVAILABLE = True
except ImportError:
    LGBM_AVAILABLE = False
    warnings.warn("LightGBM not available. Skipping LightGBM training.")

# Ensure project root is on path
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from src.preprocessor import ASDPreprocessor
from src.feature_engineering import ASDFeatureEngineer


# ---------------------------------------------------------------------------
# Feature column order used for training
# ---------------------------------------------------------------------------
BASE_FEATURE_COLS = [
    'age', 'gender', 'family_history_asd', 'premature_birth',
    'birth_complications', 'developmental_delay_history',
    'social_interaction_score', 'communication_verbal_score',
    'communication_nonverbal_score', 'repetitive_behavior_score',
    'sensory_sensitivity_score', 'play_skills_score',
    'emotional_regulation_score', 'routine_rigidity_score',
    'peer_relationship_score', 'attention_focus_score',
    'language_delay_score', 'motor_skills_score', 'self_care_score',
    'anxiety_level_score', 'adaptive_behavior_score',
    'iq_score', 'processing_speed_ms', 'attention_task_accuracy',
    'working_memory_score', 'executive_function_score',
    'pattern_recognition_accuracy', 'imitation_task_score',
    'joint_attention_score', 'theory_of_mind_score', 'mood_state',
    'gaze_duration_social_ms', 'gaze_aversion_count',
    'eye_contact_percentage', 'joint_attention_episodes',
    'pointing_response_accuracy', 'imitation_response_rate',
    'facial_expression_recognition', 'social_smile_frequency',
    'self_stimulatory_behavior_count', 'hand_flapping_detected',
    'body_rocking_detected', 'unusual_posture_detected',
    'caretaker_total_score', 'social_communication_composite',
    'behavioral_composite', 'cognitive_composite', 'video_social_composite',
]

ENGINEERED_COLS = [
    'stimming_composite', 'social_deficit_index', 'sensory_behavioral_index',
    'processing_speed_norm', 'cognitive_battery_mean',
]


def load_data(data_dir: str = None) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Load train and test CSV files."""
    if data_dir is None:
        data_dir = os.path.join(_ROOT, 'data')
    train_path = os.path.join(data_dir, 'train.csv')
    test_path  = os.path.join(data_dir, 'test.csv')

    if not os.path.exists(train_path):
        raise FileNotFoundError(
            f"train.csv not found at {train_path}. "
            "Run: python run.py --generate-data"
        )

    train_df = pd.read_csv(train_path)
    test_df  = pd.read_csv(test_path)
    print(f"Loaded train: {train_df.shape}, test: {test_df.shape}")
    return train_df, test_df


def prepare_features(
    df: pd.DataFrame,
    preprocessor: ASDPreprocessor = None,
    engineer: ASDFeatureEngineer = None,
    fit: bool = False
) -> Tuple[np.ndarray, np.ndarray, list]:
    """
    Apply feature engineering and preprocessing.

    Returns (X_array, y_array, feature_names)
    """
    if engineer is None:
        engineer = ASDFeatureEngineer()
    if preprocessor is None:
        preprocessor = ASDPreprocessor()

    # Apply feature engineering
    df_eng = engineer.engineer_all(df.copy())

    # Collect feature columns
    feature_cols = [c for c in BASE_FEATURE_COLS if c in df_eng.columns]
    for col in ENGINEERED_COLS:
        if col in df_eng.columns and col not in feature_cols:
            feature_cols.append(col)

    y = df_eng['risk_label'].values if 'risk_label' in df_eng.columns else None

    if fit:
        df_proc = preprocessor.fit_transform(df_eng[feature_cols])
    else:
        df_proc = preprocessor.transform(df_eng[feature_cols])

    X = df_proc[feature_cols].values
    return X, y, feature_cols


def build_models() -> Dict[str, Any]:
    """Instantiate all 5 models."""
    models = {
        'Logistic Regression': LogisticRegression(
            solver='lbfgs',
            C=1.0,
            max_iter=2000,
            random_state=42,
        ),
        'Random Forest': RandomForestClassifier(
            n_estimators=200,
            max_depth=10,
            min_samples_split=4,
            class_weight='balanced',
            random_state=42,
            n_jobs=-1,
        ),
        'SVM RBF': SVC(
            C=10,
            gamma='scale',
            kernel='rbf',
            probability=True,
            decision_function_shape='ovr',
            random_state=42,
        ),
        'Gradient Boosting': GradientBoostingClassifier(
            n_estimators=200,
            learning_rate=0.1,
            max_depth=4,
            subsample=0.8,
            random_state=42,
        ),
    }
    if LGBM_AVAILABLE:
        models['LightGBM'] = lgb.LGBMClassifier(
            n_estimators=500,
            learning_rate=0.05,
            num_leaves=63,
            max_depth=8,
            subsample=0.8,
            colsample_bytree=0.8,
            reg_alpha=0.1,
            reg_lambda=0.1,
            class_weight='balanced',
            random_state=42,
            n_jobs=-1,
            verbose=-1,
        )
    return models


def print_comparison_table(results: Dict[str, Dict]) -> None:
    """Print a formatted comparison table of all model metrics."""
    header = f"{'Model':<25} {'CV Acc':>8} {'CV F1':>8} {'Test Acc':>9} {'Test F1':>8}"
    print("\n" + "=" * 65)
    print("MODEL COMPARISON TABLE")
    print("=" * 65)
    print(header)
    print("-" * 65)
    for model_name, metrics in sorted(results.items(), key=lambda x: -x[1].get('test_accuracy', 0)):
        cv_acc  = f"{metrics.get('cv_accuracy_mean', 0):.4f}"
        cv_f1   = f"{metrics.get('cv_f1_mean', 0):.4f}"
        t_acc   = f"{metrics.get('test_accuracy', 0):.4f}"
        t_f1    = f"{metrics.get('test_f1', 0):.4f}"
        print(f"{model_name:<25} {cv_acc:>8} {cv_f1:>8} {t_acc:>9} {t_f1:>8}")
    print("=" * 65)


def train_all_models(
    data_dir: str = None,
    models_dir: str = None,
    use_smote: bool = True
) -> Dict[str, Any]:
    """
    Full training pipeline.

    Parameters
    ----------
    data_dir  : str, optional  Path to data directory.
    models_dir: str, optional  Path to save trained models.
    use_smote : bool           Whether to apply SMOTE for class balancing.

    Returns
    -------
    dict mapping model_name -> {model, metrics, feature_names}
    """
    if models_dir is None:
        models_dir = os.path.join(_ROOT, 'models')
    os.makedirs(models_dir, exist_ok=True)

    # 1. Load data
    train_df, test_df = load_data(data_dir)

    # 2. Feature engineering + preprocessing
    engineer     = ASDFeatureEngineer()
    preprocessor = ASDPreprocessor()

    print("\nApplying feature engineering and preprocessing...")
    X_train, y_train, feature_cols = prepare_features(
        train_df, preprocessor=preprocessor, engineer=engineer, fit=True
    )
    X_test, y_test, _ = prepare_features(
        test_df, preprocessor=preprocessor, engineer=engineer, fit=False
    )
    print(f"Feature matrix: X_train={X_train.shape}, X_test={X_test.shape}")

    # 3. SMOTE for class imbalance
    if use_smote:
        print("Applying SMOTE for class balancing...")
        smote = SMOTE(random_state=42)
        X_train_bal, y_train_bal = smote.fit_resample(X_train, y_train)
        print(f"After SMOTE: X_train={X_train_bal.shape}")
    else:
        X_train_bal, y_train_bal = X_train, y_train

    # 4. Save preprocessor and feature list
    preprocessor.save(os.path.join(models_dir, 'preprocessor.joblib'))
    joblib.dump(feature_cols, os.path.join(models_dir, 'feature_cols.joblib'))
    print(f"Preprocessor saved. Features: {len(feature_cols)}")

    # 5. Cross-validation + training
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    models = build_models()
    results = {}

    for name, model in models.items():
        print(f"\n--- Training: {name} ---")

        # Cross-validation on balanced training data
        cv_acc_scores = cross_val_score(
            model, X_train_bal, y_train_bal,
            cv=skf, scoring='accuracy', n_jobs=-1
        )
        cv_f1_scores = cross_val_score(
            model, X_train_bal, y_train_bal,
            cv=skf, scoring='f1_weighted', n_jobs=-1
        )

        cv_acc_mean = cv_acc_scores.mean()
        cv_acc_std  = cv_acc_scores.std()
        cv_f1_mean  = cv_f1_scores.mean()

        print(f"  CV Accuracy: {cv_acc_mean:.4f} ± {cv_acc_std:.4f}")
        print(f"  CV F1 (weighted): {cv_f1_mean:.4f}")

        # Train on full balanced training data
        model.fit(X_train_bal, y_train_bal)

        # Evaluate on test set
        y_pred = model.predict(X_test)
        test_acc = accuracy_score(y_test, y_pred)
        test_f1  = f1_score(y_test, y_pred, average='weighted')

        print(f"  Test Accuracy: {test_acc:.4f}")
        print(f"  Test F1 (weighted): {test_f1:.4f}")
        print(classification_report(y_test, y_pred,
              target_names=['Low Risk', 'Moderate Risk', 'High Risk']))

        # Save model
        model_path = os.path.join(models_dir, f"{name.lower().replace(' ', '_')}.joblib")
        joblib.dump(model, model_path)
        print(f"  Saved to: {model_path}")

        results[name] = {
            'model': model,
            'cv_accuracy_mean': cv_acc_mean,
            'cv_accuracy_std':  cv_acc_std,
            'cv_f1_mean':       cv_f1_mean,
            'test_accuracy':    test_acc,
            'test_f1':          test_f1,
            'feature_names':    feature_cols,
            'model_path':       model_path,
        }

    # 6. Print comparison table
    print_comparison_table({k: v for k, v in results.items()})

    # 7. Verify LightGBM target accuracy
    if 'LightGBM' in results:
        lgbm_acc = results['LightGBM']['test_accuracy']
        print(f"\nLightGBM Test Accuracy: {lgbm_acc:.4f} "
              f"({'PASS' if lgbm_acc >= 0.87 else 'BELOW TARGET'} target=0.87)")

    print("\nAll models trained and saved successfully.")
    return results


if __name__ == '__main__':
    train_all_models()
