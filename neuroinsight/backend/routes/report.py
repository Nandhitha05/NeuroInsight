"""
NeuroInsight - Report API Routes
Handles diagnostic report generation and retrieval.
"""
import os
import sys
import uuid
import traceback
from datetime import datetime
from flask import Blueprint, request, jsonify

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(_HERE))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from backend.utils.report_generator import DiagnosticReportGenerator

report_bp = Blueprint('report', __name__)

_generator = DiagnosticReportGenerator()

# In-memory report store (replace with database in production)
_report_store: dict = {}


def _error(msg: str, code: int = 400):
    return jsonify({'success': False, 'error': msg}), code


def _success(data: dict, code: int = 200):
    return jsonify({'success': True, **data}), code


# ---------------------------------------------------------------------------
# POST /api/report/generate
# ---------------------------------------------------------------------------

@report_bp.route('/generate', methods=['POST'])
def generate_report():
    """
    Generate a full diagnostic report.

    Expected JSON body:
    {
        "patient_data":  { ...all feature fields... },
        "patient_info":  { "name": "...", "dob": "...", "referral_source": "..." },
        "predictions":   { ...prediction dict from /api/assessment/predict... },
        "shap_values":   { ...optional shap explanation dict... }
    }

    Returns JSON report with report_id and full structured report.
    """
    data = request.get_json(silent=True)
    if data is None:
        return _error("Request body must be JSON.")

    patient_data = data.get('patient_data', {})
    patient_info = data.get('patient_info', {})
    predictions  = data.get('predictions', {})
    shap_values  = data.get('shap_values', {})
    pdf_record   = data.get('pdf_record')

    if not patient_data:
        return _error("'patient_data' is required.")

    # If predictions are not provided, run prediction automatically
    if not predictions:
        try:
            from ml.predict import get_predictor
            predictor = get_predictor()
            if predictor.is_loaded():
                predictions = predictor.predict_single(
                    patient_data, include_shap=True
                )
                shap_values = predictions.get('shap_explanation', {})
        except Exception:
            traceback.print_exc()
            predictions = {}

    try:
        report = _generator.generate_report(
            patient_data=patient_data,
            patient_info=patient_info,
            predictions=predictions,
            shap_values=shap_values,
            pdf_record=pdf_record,
        )

        # Assign unique ID and store
        report_id = str(uuid.uuid4())[:8].upper()
        report['report_id']    = report_id
        report['generated_at'] = datetime.utcnow().isoformat() + 'Z'
        _report_store[report_id] = report

        return _success({
            'report_id': report_id,
            'report':    report,
        }, code=201)

    except Exception:
        traceback.print_exc()
        return _error("Report generation failed.", code=500)


# ---------------------------------------------------------------------------
# GET /api/report/<report_id>
# ---------------------------------------------------------------------------

@report_bp.route('/<report_id>', methods=['GET'])
def get_report(report_id: str):
    """Retrieve a previously generated report by its ID."""
    report_id = report_id.upper()
    if report_id not in _report_store:
        return _error(f"Report '{report_id}' not found.", code=404)
    return _success({'report': _report_store[report_id]})


# ---------------------------------------------------------------------------
# GET /api/report/list
# ---------------------------------------------------------------------------

@report_bp.route('/list', methods=['GET'])
def list_reports():
    """List all report IDs with summary information."""
    summaries = []
    for rid, rep in _report_store.items():
        summaries.append({
            'report_id':    rid,
            'generated_at': rep.get('generated_at', ''),
            'risk_label':   rep.get('risk_summary', {}).get('risk_label', 'Unknown'),
            'patient_name': rep.get('patient_info', {}).get('name', 'Anonymous'),
        })
    summaries.sort(key=lambda x: x['generated_at'], reverse=True)
    return _success({'reports': summaries, 'total': len(summaries)})


# ---------------------------------------------------------------------------
# DELETE /api/report/<report_id>
# ---------------------------------------------------------------------------

@report_bp.route('/<report_id>', methods=['DELETE'])
def delete_report(report_id: str):
    """Delete a report from the in-memory store."""
    report_id = report_id.upper()
    if report_id not in _report_store:
        return _error(f"Report '{report_id}' not found.", code=404)
    del _report_store[report_id]
    return _success({'message': f"Report {report_id} deleted."})
