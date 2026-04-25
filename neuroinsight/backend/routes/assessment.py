"""
NeuroInsight - Assessment API Routes
Handles all four assessment module submissions and the full prediction endpoint.
"""
import os
import sys
import traceback
from flask import Blueprint, request, jsonify

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(_HERE))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from src.modules.initial_screening   import InitialScreeningModule
from src.modules.caretaker_assessment import CaretakerAssessmentModule
from src.modules.cognitive_assessment import CognitiveAssessmentModule
from src.modules.behavioral_observation import BehavioralObservationModule
from backend.utils.pdf_analyzer import analyze_pdf

# Limit accepted PDF size to 8 MB to stay well under default Flask body limits.
_MAX_PDF_BYTES = 8 * 1024 * 1024

assessment_bp = Blueprint('assessment', __name__)

# Module singletons
_initial_mod   = InitialScreeningModule()
_caretaker_mod = CaretakerAssessmentModule()
_cognitive_mod = CognitiveAssessmentModule()
_behavioral_mod = BehavioralObservationModule()


def _error(msg: str, code: int = 400):
    return jsonify({'success': False, 'error': msg}), code


def _success(data: dict, code: int = 200):
    return jsonify({'success': True, **data}), code


# ---------------------------------------------------------------------------
# GET /api/assessment/status
# ---------------------------------------------------------------------------

@assessment_bp.route('/status', methods=['GET'])
def status():
    """Health check — also reports model availability."""
    from ml.predict import get_predictor
    try:
        predictor = get_predictor()
        models_loaded = predictor.is_loaded()
        model_names   = list(predictor.models.keys()) if models_loaded else []
    except Exception:
        models_loaded = False
        model_names   = []

    return _success({
        'service':       'NeuroInsight Assessment API',
        'framework':     'Autism Framework — 6 steps',
        'models_loaded': models_loaded,
        'models':        model_names,
        'steps':         [
            'initial_screening',
            'diagnostic_interview',
            'developmental_assessment',
            'behavioral_analysis',
            'collation_and_analysis',
            'diagnostic_conclusion',
        ],
        # Backwards-compat alias for any older clients calling /status.
        'modules':       ['initial_screening', 'caretaker_assessment',
                          'cognitive_assessment', 'behavioral_observation'],
    })


# ---------------------------------------------------------------------------
# POST /api/assessment/screen
# ---------------------------------------------------------------------------

@assessment_bp.route('/screen', methods=['POST'])
def screen():
    """
    Process Module 1 — Initial Screening.

    Expected JSON body:
    {
        "age": 4.5,
        "gender": 0,
        "family_history_asd": 1,
        "premature_birth": 0,
        "birth_complications": 0,
        "developmental_delay_history": 1
    }
    """
    data = request.get_json(silent=True)
    if data is None:
        return _error("Request body must be JSON.")

    result = _initial_mod.process(data)
    if not result['success']:
        return jsonify(result), 422
    return _success(result)


# ---------------------------------------------------------------------------
# POST /api/assessment/caretaker
# ---------------------------------------------------------------------------

@assessment_bp.route('/caretaker', methods=['POST'])
def caretaker():
    """
    Process Module 2 — Caretaker Questionnaire (15 ordinal items, 0-4).

    Expected JSON body:
    {
        "social_interaction_score": 3,
        "communication_verbal_score": 2,
        ...
    }
    """
    data = request.get_json(silent=True)
    if data is None:
        return _error("Request body must be JSON.")

    result = _caretaker_mod.process(data)
    if not result['success']:
        return jsonify(result), 422
    return _success(result)


# ---------------------------------------------------------------------------
# POST /api/assessment/cognitive
# ---------------------------------------------------------------------------

@assessment_bp.route('/cognitive', methods=['POST'])
def cognitive():
    """
    Process Module 3 — Cognitive Assessment results.

    Expected JSON body includes iq_score, processing_speed_ms, attention scores, etc.
    """
    data = request.get_json(silent=True)
    if data is None:
        return _error("Request body must be JSON.")

    result = _cognitive_mod.process(data)
    if not result['success']:
        return jsonify(result), 422
    return _success(result)


# ---------------------------------------------------------------------------
# POST /api/assessment/behavioral
# ---------------------------------------------------------------------------

@assessment_bp.route('/behavioral', methods=['POST'])
def behavioral():
    """
    Process Module 4 — Behavioral Video Observation features.

    Expected JSON body includes gaze metrics, eye contact, stimming counts, etc.
    """
    data = request.get_json(silent=True)
    if data is None:
        return _error("Request body must be JSON.")

    result = _behavioral_mod.process(data)
    if not result['success']:
        return jsonify(result), 422
    return _success(result)


# ---------------------------------------------------------------------------
# POST /api/assessment/analyze-pdf
# ---------------------------------------------------------------------------

@assessment_bp.route('/analyze-pdf', methods=['POST'])
def analyze_pdf_route():
    """
    Step 1 add-on — accept a patient record / treatment history PDF, extract
    text, run keyword analysis against an ASD clinical lexicon, and return
    findings. The frontend uses these to (a) auto-suggest binary flag values,
    (b) display detected risk indicators, and (c) include them in the ML
    predict payload via `ml_features`.

    Form-data field: `file` (single PDF, application/pdf).
    """
    if 'file' not in request.files:
        return _error("Upload a PDF in the 'file' form field.")

    f = request.files['file']
    if not f or f.filename == '':
        return _error("No file selected.")

    name_lower = (f.filename or '').lower()
    if not name_lower.endswith('.pdf'):
        return _error("Only PDF files are accepted.")

    raw = f.read()
    if len(raw) == 0:
        return _error("Uploaded file is empty.")
    if len(raw) > _MAX_PDF_BYTES:
        return _error(
            f"File too large ({len(raw)} bytes). Limit is {_MAX_PDF_BYTES} bytes.",
            code=413,
        )

    try:
        findings = analyze_pdf(raw)
    except ValueError as e:
        return _error(str(e), code=422)
    except Exception:
        traceback.print_exc()
        return _error("PDF analysis failed. Check server logs.", code=500)

    return _success({
        'filename': f.filename,
        'findings': findings,
    })


# ---------------------------------------------------------------------------
# POST /api/assessment/predict
# ---------------------------------------------------------------------------

@assessment_bp.route('/predict', methods=['POST'])
def predict():
    """
    Full ASD risk prediction from all four module features combined.

    Expected JSON body: flat dict containing ALL feature columns from
    all four modules. Missing features are imputed to safe defaults.

    Returns JSON with risk_label, probability, confidence, SHAP explanation.
    """
    data = request.get_json(silent=True)
    if data is None:
        return _error("Request body must be JSON.")

    try:
        from ml.predict import get_predictor
        predictor = get_predictor()
        if not predictor.is_loaded():
            return _error(
                "Models not yet trained. Run: python run.py --train", code=503
            )

        # Run individual module validations and collect any warnings
        module_warnings = []
        for mod_name, mod_obj, required_keys in [
            ('initial_screening',    _initial_mod,   ['age']),
            ('caretaker_assessment', _caretaker_mod, ['social_interaction_score']),
            ('cognitive_assessment', _cognitive_mod, ['iq_score']),
            ('behavioral_observation', _behavioral_mod, ['eye_contact_percentage']),
        ]:
            if any(k in data for k in required_keys):
                val_result = mod_obj.validate(data)
                if not val_result['valid']:
                    module_warnings.extend([
                        f"[{mod_name}] {e}" for e in val_result['errors']
                    ])

        # Run prediction
        prediction = predictor.predict_single(
            feature_dict=data,
            include_shap=True,
            all_models=True,
        )

        return _success({
            'prediction':       prediction,
            'warnings':         module_warnings,
            'n_features_used':  len(predictor.feature_cols or []),
        })

    except FileNotFoundError as e:
        return _error(str(e), code=503)
    except Exception:
        traceback.print_exc()
        return _error("Prediction failed. Check server logs.", code=500)


# ---------------------------------------------------------------------------
# POST /api/assessment/batch
# ---------------------------------------------------------------------------

@assessment_bp.route('/batch', methods=['POST'])
def batch_predict():
    """
    Batch prediction for multiple patients.

    Expected JSON body:
    {
        "records": [ {feature_dict}, {feature_dict}, ... ]
    }
    """
    data = request.get_json(silent=True)
    if data is None or 'records' not in data:
        return _error("JSON body must contain 'records' list.")

    records = data['records']
    if not isinstance(records, list) or len(records) == 0:
        return _error("'records' must be a non-empty list.")
    if len(records) > 1000:
        return _error("Batch size limit is 1000 records.")

    try:
        import pandas as pd
        from ml.predict import get_predictor

        predictor = get_predictor()
        if not predictor.is_loaded():
            return _error("Models not trained.", code=503)

        df = pd.DataFrame(records)
        result_df = predictor.predict_batch(df, include_proba=True)

        output_cols = ['risk_class', 'risk_label', 'confidence',
                       'proba_low', 'proba_moderate', 'proba_high']
        output_cols = [c for c in output_cols if c in result_df.columns]

        results = result_df[output_cols].to_dict(orient='records')
        return _success({
            'n_records':    len(results),
            'predictions':  results,
        })

    except Exception:
        traceback.print_exc()
        return _error("Batch prediction failed.", code=500)
