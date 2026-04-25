"""
NeuroInsight - SHAP Analysis Module
Provides model explainability using SHAP values.
"""
import os
import sys
import warnings
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from typing import Dict, Any, List, Optional, Union

try:
    import shap
    SHAP_AVAILABLE = True
except ImportError:
    SHAP_AVAILABLE = False
    warnings.warn("SHAP library not available. Explanation features disabled.")

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

PLOTS_DIR  = os.path.join(_ROOT, 'ml', 'plots')
LABEL_NAMES = ['Low Risk', 'Moderate Risk', 'High Risk']


def _ensure_plots_dir():
    os.makedirs(PLOTS_DIR, exist_ok=True)


def compute_shap_values(
    model: Any,
    X_sample: Union[np.ndarray, pd.DataFrame],
    feature_names: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Compute SHAP values for a LightGBM (or tree-based) model.

    Parameters
    ----------
    model        : fitted LightGBM or tree-based sklearn model
    X_sample     : feature array or DataFrame (n_samples, n_features)
    feature_names: list of feature names (required if X_sample is ndarray)

    Returns
    -------
    dict with keys:
        shap_values        - list of np.ndarray (one per class)
        expected_values    - base values per class
        feature_names      - list of str
        X_sample           - input data as DataFrame
    """
    if not SHAP_AVAILABLE:
        return _dummy_shap_values(X_sample, feature_names)

    if isinstance(X_sample, np.ndarray):
        if feature_names is None:
            feature_names = [f'feature_{i}' for i in range(X_sample.shape[1])]
        X_df = pd.DataFrame(X_sample, columns=feature_names)
    else:
        X_df = X_sample.copy()
        if feature_names is None:
            feature_names = list(X_df.columns)

    try:
        explainer = shap.TreeExplainer(model)
        shap_vals  = explainer.shap_values(X_df)
        base_vals  = explainer.expected_value

        # LightGBM multi-class returns list of arrays; flatten if binary
        if not isinstance(shap_vals, list):
            shap_vals = [shap_vals]
        if not isinstance(base_vals, (list, np.ndarray)):
            base_vals = [base_vals]

        return {
            'shap_values':     shap_vals,
            'expected_values': base_vals,
            'feature_names':   feature_names,
            'X_sample':        X_df,
            'n_classes':       len(shap_vals),
        }
    except Exception as e:
        warnings.warn(f"SHAP computation failed: {e}. Returning dummy values.")
        return _dummy_shap_values(X_sample, feature_names)


def _dummy_shap_values(
    X_sample: Union[np.ndarray, pd.DataFrame],
    feature_names: Optional[List[str]]
) -> Dict[str, Any]:
    """Return zero SHAP values when SHAP is unavailable or computation fails."""
    if isinstance(X_sample, pd.DataFrame):
        n_feat = X_sample.shape[1]
        feature_names = list(X_sample.columns) if feature_names is None else feature_names
    else:
        n_feat = X_sample.shape[1] if len(X_sample.shape) > 1 else len(X_sample)
        feature_names = feature_names or [f'feature_{i}' for i in range(n_feat)]

    n_samples = len(X_sample) if hasattr(X_sample, '__len__') else 1
    dummy = [np.zeros((n_samples, n_feat)) for _ in range(3)]

    return {
        'shap_values':     dummy,
        'expected_values': [0.0, 0.0, 0.0],
        'feature_names':   feature_names,
        'X_sample':        pd.DataFrame(X_sample, columns=feature_names)
                           if isinstance(X_sample, np.ndarray)
                           else X_sample,
        'n_classes':       3,
    }


def plot_shap_summary(
    shap_result: Dict[str, Any],
    class_idx: int = 2,
    title: str = 'SHAP Feature Importance',
    max_display: int = 20,
    save_path: str = None,
) -> str:
    """
    Plot SHAP summary bar chart for a given risk class.

    Parameters
    ----------
    shap_result : output of compute_shap_values()
    class_idx   : 0=Low, 1=Moderate, 2=High Risk
    max_display : max features to show
    save_path   : optional output path

    Returns
    -------
    str  save path
    """
    _ensure_plots_dir()

    shap_values   = shap_result['shap_values']
    feature_names = shap_result['feature_names']
    X_df          = shap_result['X_sample']

    if class_idx >= len(shap_values):
        class_idx = len(shap_values) - 1

    sv = shap_values[class_idx]  # (n_samples, n_features)

    # Mean absolute SHAP per feature
    mean_abs = np.abs(sv).mean(axis=0)
    order    = np.argsort(mean_abs)[::-1][:max_display]
    top_names = [feature_names[i] for i in order]
    top_vals  = mean_abs[order]

    fig, ax = plt.subplots(figsize=(10, 7))
    colors = plt.cm.RdYlGn_r(np.linspace(0.1, 0.9, len(top_vals)))
    bars = ax.barh(range(len(top_vals)), top_vals[::-1], color=colors[::-1])
    ax.set_yticks(range(len(top_vals)))
    ax.set_yticklabels(top_names[::-1], fontsize=10)
    ax.set_xlabel('Mean |SHAP value|', fontsize=12)
    ax.set_title(f'{title} — {LABEL_NAMES[class_idx]}', fontsize=13)
    ax.grid(axis='x', alpha=0.3)
    plt.tight_layout()

    if save_path is None:
        save_path = os.path.join(PLOTS_DIR, f'shap_summary_class{class_idx}.png')
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f"SHAP summary saved: {save_path}")
    return save_path


def plot_shap_waterfall(
    shap_result: Dict[str, Any],
    sample_idx: int = 0,
    class_idx: int = 2,
    top_k: int = 15,
    save_path: str = None,
) -> str:
    """
    Plot a waterfall chart for a single prediction's SHAP explanation.

    Returns
    -------
    str  save path
    """
    _ensure_plots_dir()

    shap_values   = shap_result['shap_values']
    feature_names = shap_result['feature_names']
    X_df          = shap_result['X_sample']
    expected_val  = shap_result['expected_values']

    if class_idx >= len(shap_values):
        class_idx = len(shap_values) - 1

    sv      = shap_values[class_idx][sample_idx]   # shape (n_features,)
    base    = expected_val[class_idx] if class_idx < len(expected_val) else 0.0

    # Top-k by absolute impact
    order   = np.argsort(np.abs(sv))[::-1][:top_k]
    vals    = sv[order][::-1]
    names   = [feature_names[i] for i in order][::-1]
    feat_vs = X_df.iloc[sample_idx][feature_names].values[order][::-1]

    cumulative = np.zeros(len(vals) + 1)
    cumulative[0] = base
    for i, v in enumerate(vals):
        cumulative[i + 1] = cumulative[i] + v

    fig, ax = plt.subplots(figsize=(10, 8))

    for i, (v, name, fv) in enumerate(zip(vals, names, feat_vs)):
        color = '#d73027' if v > 0 else '#1a9850'  # red=increases risk, green=decreases
        ax.barh(i, v, left=cumulative[i], color=color, alpha=0.85, edgecolor='white')
        ax.text(
            cumulative[i] + v / 2, i,
            f'{name}={fv:.2g}',
            ha='center', va='center', fontsize=8, color='white', fontweight='bold'
        )

    ax.axvline(base, color='navy', linewidth=1.5, linestyle='--',
               label=f'Base value = {base:.3f}')
    ax.axvline(cumulative[-1], color='crimson', linewidth=1.5, linestyle='-',
               label=f'Prediction = {cumulative[-1]:.3f}')
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels(names, fontsize=9)
    ax.set_xlabel('SHAP value', fontsize=12)
    ax.set_title(f'SHAP Waterfall — Sample {sample_idx} ({LABEL_NAMES[class_idx]})', fontsize=13)
    ax.legend(fontsize=9)
    ax.grid(axis='x', alpha=0.3)
    plt.tight_layout()

    if save_path is None:
        save_path = os.path.join(PLOTS_DIR, f'shap_waterfall_s{sample_idx}_c{class_idx}.png')
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f"SHAP waterfall saved: {save_path}")
    return save_path


def get_feature_importance_dict(
    model: Any,
    feature_names: List[str],
    top_k: int = 20,
) -> Dict[str, float]:
    """
    Extract feature importances from a model (works for tree models and LightGBM).

    Returns
    -------
    dict mapping feature_name -> importance (sorted descending)
    """
    importances = None

    # LightGBM
    if hasattr(model, 'feature_importances_'):
        importances = model.feature_importances_
    elif hasattr(model, 'booster_'):
        importances = model.booster_.feature_importance(importance_type='gain')

    if importances is None:
        # Fallback for linear models: use abs coefficients
        if hasattr(model, 'coef_'):
            coef = np.abs(model.coef_)
            importances = coef.mean(axis=0) if coef.ndim > 1 else coef
        else:
            return {name: 0.0 for name in feature_names[:top_k]}

    # Normalise to sum to 1
    total = importances.sum()
    if total > 0:
        importances = importances / total

    # Align with feature names
    n = min(len(importances), len(feature_names))
    fi_pairs = sorted(
        zip(feature_names[:n], importances[:n].tolist()),
        key=lambda x: -x[1]
    )[:top_k]

    return {name: round(val, 6) for name, val in fi_pairs}


def shap_to_json_explanation(
    shap_result: Dict[str, Any],
    sample_idx: int = 0,
    class_idx: int = 2,
    top_k: int = 10,
) -> Dict[str, Any]:
    """
    Convert SHAP values for a single prediction to a JSON-serialisable dict.

    Returns
    -------
    dict suitable for API response:
        base_value, prediction_value, top_features [{name, shap_val, feature_val}]
    """
    shap_values   = shap_result['shap_values']
    feature_names = shap_result['feature_names']
    X_df          = shap_result['X_sample']
    expected_vals = shap_result['expected_values']

    if class_idx >= len(shap_values):
        class_idx = len(shap_values) - 1

    sv      = shap_values[class_idx][sample_idx]
    base    = float(expected_vals[class_idx]) if class_idx < len(expected_vals) else 0.0
    pred_v  = base + sv.sum()

    order   = np.argsort(np.abs(sv))[::-1][:top_k]
    row     = X_df.iloc[sample_idx]

    top_features = [
        {
            'feature':         feature_names[i],
            'shap_value':      round(float(sv[i]), 5),
            'feature_value':   round(float(row[feature_names[i]]), 5),
            'direction':       'increases_risk' if sv[i] > 0 else 'decreases_risk',
        }
        for i in order
    ]

    return {
        'class_index':       class_idx,
        'class_label':       LABEL_NAMES[class_idx],
        'base_value':        round(base, 5),
        'prediction_value':  round(float(pred_v), 5),
        'top_features':      top_features,
    }
