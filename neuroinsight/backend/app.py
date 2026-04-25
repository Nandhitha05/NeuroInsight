"""
NeuroInsight - Flask Application Entry Point
"""
import os
import sys

# Ensure project root is on the Python path
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from flask import Flask, render_template, jsonify
from flask_cors import CORS
from backend.routes.assessment import assessment_bp
from backend.routes.report import report_bp

app = Flask(
    __name__,
    template_folder=os.path.join(_ROOT, 'frontend'),
    static_folder=os.path.join(_ROOT, 'frontend', 'static'),
)
CORS(app)

# Register blueprints
app.register_blueprint(assessment_bp, url_prefix='/api/assessment')
app.register_blueprint(report_bp,     url_prefix='/api/report')


# ---------------------------------------------------------------------------
# Page routes
# ---------------------------------------------------------------------------

@app.route('/')
@app.route('/assessment')
@app.route('/report')
def spa_shell():
    """All page routes serve the React SPA shell — client-side routing takes over."""
    return render_template('index.html')


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@app.route('/health')
def health():
    return jsonify({'status': 'ok', 'service': 'NeuroInsight'})


# ---------------------------------------------------------------------------
# Error handlers
# ---------------------------------------------------------------------------

@app.errorhandler(404)
def not_found(e):
    return jsonify({'error': 'Not found', 'status': 404}), 404


@app.errorhandler(500)
def server_error(e):
    return jsonify({'error': 'Internal server error', 'status': 500}), 500


if __name__ == '__main__':
    app.run(debug=True, port=5000)
