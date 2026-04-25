"""
NeuroInsight - Model Evaluation Module
Full evaluation suite with metrics, confusion matrices, and ROC curves.
"""
import os
import sys
import warnings
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Dict, Any, List, Optional, Tuple

from sklearn.metrics import (
    accuracy_score, f1_score, precision_score, recall_score,
    roc_auc_score, confusion_matrix, classification_report,
    roc_curve, auc
)
from sklearn.preprocessing import label_binarize

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

LABEL_NAMES = ['Low Risk', 'Moderate Risk', 'High Risk']
PLOTS_DIR   = os.path.join(_ROOT, 'ml', 'plots')


def _ensure_plots_dir():
    os.makedirs(PLOTS_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Core evaluation
# ---------------------------------------------------------------------------

def evaluate_model(
    model: Any,
    X_test: np.ndarray,
    y_test: np.ndarray,
    model_name: str = 'Model',
) -> Dict[str, Any]:
    """
    Compute a full metrics dictionary for a trained model.

    Parameters
    ----------
    model      : fitted sklearn-compatible classifier
    X_test     : np.ndarray of shape (n_samples, n_features)
    y_test     : np.ndarray of integer labels
    model_name : str label for reporting

    Returns
    -------
    dict with keys: accuracy, f1_weighted, f1_per_class, precision_weighted,
    recall_weighted, roc_auc_macro, confusion_matrix, classification_report_str
    """
    # Edge case: empty test set
    if len(y_test) == 0:
        warnings.warn("Empty test set — returning zero metrics.")
        return _zero_metrics(model_name)

    # Edge case: all same class in y_test
    unique_classes = np.unique(y_test)

    y_pred = model.predict(X_test)

    # Probabilities
    has_proba = hasattr(model, 'predict_proba')
    y_proba   = model.predict_proba(X_test) if has_proba else None

    accuracy  = accuracy_score(y_test, y_pred)
    f1_w      = f1_score(y_test, y_pred, average='weighted', zero_division=0)
    f1_pc     = f1_score(y_test, y_pred, average=None, zero_division=0)
    prec_w    = precision_score(y_test, y_pred, average='weighted', zero_division=0)
    rec_w     = recall_score(y_test, y_pred, average='weighted', zero_division=0)

    # ROC-AUC (macro OvR)
    roc_auc = None
    if y_proba is not None and len(unique_classes) > 1:
        try:
            y_bin = label_binarize(y_test, classes=[0, 1, 2])
            # Pad proba if model only returns 2 classes
            if y_proba.shape[1] < 3:
                pad = np.zeros((y_proba.shape[0], 3 - y_proba.shape[1]))
                y_proba_pad = np.hstack([y_proba, pad])
            else:
                y_proba_pad = y_proba
            roc_auc = roc_auc_score(y_bin, y_proba_pad, average='macro', multi_class='ovr')
        except Exception:
            roc_auc = None

    cm     = confusion_matrix(y_test, y_pred)
    # classification_report iterates the union of y_test and y_pred classes — when
    # the test set has only a subset (single-class edge case) but the model still
    # predicts across all 3, target_names must be aligned via an explicit labels arg.
    report_labels = sorted(set(np.unique(y_test)).union(np.unique(y_pred)))
    report_target_names = [LABEL_NAMES[i] for i in report_labels]
    report = classification_report(
        y_test, y_pred,
        labels=report_labels,
        target_names=report_target_names,
        zero_division=0,
    )

    return {
        'model_name':                model_name,
        'accuracy':                  round(accuracy, 4),
        'f1_weighted':               round(f1_w, 4),
        'f1_per_class':              [round(v, 4) for v in f1_pc.tolist()],
        'precision_weighted':        round(prec_w, 4),
        'recall_weighted':           round(rec_w, 4),
        'roc_auc_macro':             round(roc_auc, 4) if roc_auc is not None else None,
        'confusion_matrix':          cm.tolist(),
        'classification_report_str': report,
        'n_test_samples':            len(y_test),
        'class_distribution':        {int(c): int(np.sum(y_test == c)) for c in unique_classes},
    }


def _zero_metrics(model_name: str) -> Dict[str, Any]:
    return {
        'model_name': model_name, 'accuracy': 0.0,
        'f1_weighted': 0.0, 'f1_per_class': [0.0, 0.0, 0.0],
        'precision_weighted': 0.0, 'recall_weighted': 0.0,
        'roc_auc_macro': None, 'confusion_matrix': [[0]],
        'classification_report_str': '', 'n_test_samples': 0,
        'class_distribution': {},
    }


# ---------------------------------------------------------------------------
# Plotting helpers
# ---------------------------------------------------------------------------

def plot_confusion_matrix(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    title: str = 'Confusion Matrix',
    save_path: str = None,
) -> str:
    """
    Plot and save a normalised confusion matrix.

    Returns
    -------
    str  Path to saved figure.
    """
    _ensure_plots_dir()
    cm = confusion_matrix(y_true, y_pred)
    cm_norm = cm.astype(float) / cm.sum(axis=1, keepdims=True)

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    for ax, data, fmt, subtitle in zip(
        axes,
        [cm, cm_norm],
        ['d', '.2f'],
        ['Raw Counts', 'Normalised']
    ):
        sns.heatmap(
            data, annot=True, fmt=fmt, cmap='Blues', ax=ax,
            xticklabels=LABEL_NAMES, yticklabels=LABEL_NAMES,
            linewidths=0.5, linecolor='grey',
        )
        ax.set_title(f"{title} ({subtitle})", fontsize=12)
        ax.set_xlabel('Predicted Label')
        ax.set_ylabel('True Label')

    plt.tight_layout()

    if save_path is None:
        safe_name = title.lower().replace(' ', '_').replace('/', '_')
        save_path = os.path.join(PLOTS_DIR, f"confusion_matrix_{safe_name}.png")

    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f"Confusion matrix saved: {save_path}")
    return save_path


def plot_roc_curves(
    model: Any,
    X_test: np.ndarray,
    y_test: np.ndarray,
    title: str = 'ROC Curves',
    save_path: str = None,
) -> str:
    """
    Plot multi-class OvR ROC curves for all three risk classes.

    Returns
    -------
    str  Path to saved figure.
    """
    _ensure_plots_dir()

    if not hasattr(model, 'predict_proba'):
        print("Model does not support predict_proba — skipping ROC plot.")
        return ''

    y_proba = model.predict_proba(X_test)
    y_bin   = label_binarize(y_test, classes=[0, 1, 2])

    colors = ['steelblue', 'darkorange', 'forestgreen']
    fig, ax = plt.subplots(figsize=(8, 6))

    for i, (label, color) in enumerate(zip(LABEL_NAMES, colors)):
        if i >= y_bin.shape[1] or i >= y_proba.shape[1]:
            continue
        fpr, tpr, _ = roc_curve(y_bin[:, i], y_proba[:, i])
        roc_auc_val = auc(fpr, tpr)
        ax.plot(fpr, tpr, color=color, lw=2,
                label=f'{label} (AUC = {roc_auc_val:.3f})')

    ax.plot([0, 1], [0, 1], 'k--', lw=1, label='Chance')
    ax.set_xlim([0.0, 1.0])
    ax.set_ylim([0.0, 1.05])
    ax.set_xlabel('False Positive Rate', fontsize=12)
    ax.set_ylabel('True Positive Rate', fontsize=12)
    ax.set_title(title, fontsize=13)
    ax.legend(loc='lower right', fontsize=10)
    ax.grid(True, alpha=0.3)

    if save_path is None:
        safe_name = title.lower().replace(' ', '_')
        save_path = os.path.join(PLOTS_DIR, f"roc_{safe_name}.png")

    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f"ROC curve saved: {save_path}")
    return save_path


def generate_classification_report(
    y_true: np.ndarray,
    y_pred: np.ndarray,
) -> str:
    """Return full sklearn classification report string."""
    unique = np.unique(np.concatenate([y_true, y_pred]))
    names  = [LABEL_NAMES[i] for i in unique if i < len(LABEL_NAMES)]
    return classification_report(y_true, y_pred, target_names=names, zero_division=0)


# ---------------------------------------------------------------------------
# Multi-model comparison
# ---------------------------------------------------------------------------

def compare_all_models(
    models_dict: Dict[str, Any],
    X_test: np.ndarray,
    y_test: np.ndarray,
) -> pd.DataFrame:
    """
    Evaluate all models and return a comparison DataFrame.

    Parameters
    ----------
    models_dict : dict mapping name -> fitted model
    X_test      : test features
    y_test      : true labels

    Returns
    -------
    pd.DataFrame  sorted by accuracy descending
    """
    rows = []
    for name, model in models_dict.items():
        metrics = evaluate_model(model, X_test, y_test, model_name=name)
        rows.append({
            'Model':       name,
            'Accuracy':    metrics['accuracy'],
            'F1 Weighted': metrics['f1_weighted'],
            'Precision':   metrics['precision_weighted'],
            'Recall':      metrics['recall_weighted'],
            'ROC-AUC':     metrics['roc_auc_macro'],
        })

    df = pd.DataFrame(rows).sort_values('Accuracy', ascending=False)
    df = df.reset_index(drop=True)
    print("\nModel Comparison:")
    print(df.to_string(index=False))
    return df


# ---------------------------------------------------------------------------
# Edge case evaluation
# ---------------------------------------------------------------------------

def test_edge_cases(model: Any, feature_names: List[str]) -> Dict[str, Any]:
    """
    Run edge case tests: extreme values, all-same class, zero/NaN features.

    Returns
    -------
    dict of test_name -> result
    """
    results = {}
    n_features = len(feature_names)

    # Test 1: All-zero features
    try:
        X_zeros = np.zeros((5, n_features))
        preds = model.predict(X_zeros)
        results['all_zeros'] = {'status': 'PASS', 'predictions': preds.tolist()}
    except Exception as e:
        results['all_zeros'] = {'status': 'FAIL', 'error': str(e)}

    # Test 2: All-one features
    try:
        X_ones = np.ones((5, n_features))
        preds = model.predict(X_ones)
        results['all_ones'] = {'status': 'PASS', 'predictions': preds.tolist()}
    except Exception as e:
        results['all_ones'] = {'status': 'FAIL', 'error': str(e)}

    # Test 3: Random extreme values (clipped)
    try:
        rng = np.random.default_rng(0)
        X_extreme = rng.choice([-1e6, 0, 1e6], size=(5, n_features)).astype(float)
        preds = model.predict(X_extreme)
        results['extreme_values'] = {'status': 'PASS', 'predictions': preds.tolist()}
    except Exception as e:
        results['extreme_values'] = {'status': 'FAIL', 'error': str(e)}

    # Test 4: Single sample
    try:
        rng = np.random.default_rng(1)
        X_single = rng.uniform(0, 1, (1, n_features))
        pred = model.predict(X_single)
        results['single_sample'] = {'status': 'PASS', 'prediction': int(pred[0])}
    except Exception as e:
        results['single_sample'] = {'status': 'FAIL', 'error': str(e)}

    # Test 5: Large batch
    try:
        rng = np.random.default_rng(2)
        X_large = rng.uniform(0, 1, (1000, n_features))
        preds = model.predict(X_large)
        results['large_batch'] = {'status': 'PASS', 'n_predictions': len(preds)}
    except Exception as e:
        results['large_batch'] = {'status': 'FAIL', 'error': str(e)}

    pass_count = sum(1 for r in results.values() if r.get('status') == 'PASS')
    print(f"Edge case tests: {pass_count}/{len(results)} passed")
    return results


# ---------------------------------------------------------------------------
# Full evaluation runner
# ---------------------------------------------------------------------------

def run_full_evaluation(
    data_dir:   str = None,
    models_dir: str = None,
) -> Dict[str, Any]:
    """
    Load saved models and run complete evaluation on test set.
    """
    import joblib

    if data_dir is None:
        data_dir = os.path.join(_ROOT, 'data')
    if models_dir is None:
        models_dir = os.path.join(_ROOT, 'models')

    # Load preprocessor and feature list
    preprocessor_path = os.path.join(models_dir, 'preprocessor.joblib')
    feature_cols_path = os.path.join(models_dir, 'feature_cols.joblib')

    if not os.path.exists(preprocessor_path):
        raise FileNotFoundError("Models not found. Run: python run.py --train")

    from src.preprocessor import ASDPreprocessor
    from src.feature_engineering import ASDFeatureEngineer
    from ml.train_models import prepare_features

    preprocessor = ASDPreprocessor.load(preprocessor_path)
    feature_cols  = joblib.load(feature_cols_path)

    test_df = pd.read_csv(os.path.join(data_dir, 'test.csv'))
    engineer = ASDFeatureEngineer()
    X_test, y_test, _ = prepare_features(test_df, preprocessor=preprocessor,
                                          engineer=engineer, fit=False)

    # Load all saved models
    model_files = {
        'Logistic Regression': 'logistic_regression.joblib',
        'Random Forest':       'random_forest.joblib',
        'SVM RBF':             'svm_rbf.joblib',
        'Gradient Boosting':   'gradient_boosting.joblib',
        'LightGBM':            'lightgbm.joblib',
    }
    loaded_models = {}
    for name, fname in model_files.items():
        path = os.path.join(models_dir, fname)
        if os.path.exists(path):
            loaded_models[name] = joblib.load(path)
            print(f"Loaded: {name}")

    if not loaded_models:
        raise RuntimeError("No trained models found in models/ directory.")

    # Run full evaluation
    all_results = {}
    for name, model in loaded_models.items():
        print(f"\nEvaluating: {name}")
        metrics = evaluate_model(model, X_test, y_test, model_name=name)
        print(metrics['classification_report_str'])
        plot_confusion_matrix(y_test, model.predict(X_test), title=name)
        plot_roc_curves(model, X_test, y_test, title=f"{name} ROC")
        all_results[name] = metrics

    # Comparison table
    compare_all_models(loaded_models, X_test, y_test)

    # Edge cases for LightGBM (or first available model)
    primary = loaded_models.get('LightGBM') or next(iter(loaded_models.values()))
    test_edge_cases(primary, feature_cols)

    return all_results


if __name__ == '__main__':
    run_full_evaluation()
