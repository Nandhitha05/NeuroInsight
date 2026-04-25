"""
NeuroInsight - Documentation Generator

Builds a comprehensive PDF documentation file at the project root using
ReportLab. Run from the project root:

    python docs/generate_docs.py

Produces: NeuroInsight_Documentation.pdf
"""
import os
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle,
    ListFlowable, ListItem, Preformatted, KeepTogether, HRFlowable,
)


# ---------------------------------------------------------------------------
# Output location -----------------------------------------------------------
# ---------------------------------------------------------------------------
HERE       = os.path.dirname(os.path.abspath(__file__))
PROJECT    = os.path.dirname(HERE)
OUT_PATH   = os.path.join(PROJECT, 'NeuroInsight_Documentation.pdf')


# ---------------------------------------------------------------------------
# Styles --------------------------------------------------------------------
# ---------------------------------------------------------------------------
styles = getSampleStyleSheet()

PRIMARY  = colors.HexColor('#1a73e8')
PRIMARY_D = colors.HexColor('#0d47a1')
GRAY_700 = colors.HexColor('#4a5568')
GRAY_500 = colors.HexColor('#718096')
GRAY_200 = colors.HexColor('#e2e8f0')
GRAY_100 = colors.HexColor('#f7fafc')
SUCCESS  = colors.HexColor('#28a745')

styles.add(ParagraphStyle(
    name='CoverTitle', parent=styles['Title'], fontSize=34, leading=40,
    textColor=PRIMARY_D, spaceAfter=14, alignment=TA_CENTER,
))
styles.add(ParagraphStyle(
    name='CoverSubtitle', parent=styles['Normal'], fontSize=15, leading=20,
    textColor=GRAY_700, alignment=TA_CENTER, spaceAfter=24,
))
styles.add(ParagraphStyle(
    name='H1', parent=styles['Heading1'], fontSize=20, leading=24,
    textColor=PRIMARY_D, spaceBefore=18, spaceAfter=12,
))
styles.add(ParagraphStyle(
    name='H2', parent=styles['Heading2'], fontSize=15, leading=19,
    textColor=PRIMARY, spaceBefore=14, spaceAfter=8,
))
styles.add(ParagraphStyle(
    name='H3', parent=styles['Heading3'], fontSize=12, leading=16,
    textColor=PRIMARY_D, spaceBefore=10, spaceAfter=6,
))
styles.add(ParagraphStyle(
    name='Body', parent=styles['BodyText'], fontSize=10, leading=14,
    textColor=colors.black, alignment=TA_JUSTIFY, spaceAfter=6,
))
styles.add(ParagraphStyle(
    name='Note', parent=styles['Body'], fontSize=9, leading=12,
    textColor=GRAY_700, leftIndent=10, rightIndent=10,
    backColor=GRAY_100, borderPadding=6, borderColor=GRAY_200, borderWidth=0.5,
    spaceAfter=8,
))
styles.add(ParagraphStyle(
    name='QQ', parent=styles['Body'], fontSize=10.5, leading=14,
    textColor=PRIMARY_D, spaceBefore=8, spaceAfter=2,
))
styles.add(ParagraphStyle(
    name='AA', parent=styles['Body'], fontSize=10, leading=14,
    textColor=colors.black, spaceAfter=10,
))
styles.add(ParagraphStyle(
    name='CodeBlock', parent=styles['Code'], fontSize=8.5, leading=11,
    textColor=colors.black, backColor=GRAY_100, leftIndent=6, rightIndent=6,
    borderPadding=4, borderColor=GRAY_200, borderWidth=0.5, spaceAfter=8,
))
styles.add(ParagraphStyle(
    name='ListItem', parent=styles['Body'], spaceAfter=2, leftIndent=14,
))


def H1(text):       return Paragraph(text, styles['H1'])
def H2(text):       return Paragraph(text, styles['H2'])
def H3(text):       return Paragraph(text, styles['H3'])
def P(text):        return Paragraph(text, styles['Body'])
def Note(text):     return Paragraph(text, styles['Note'])
def Code(text):     return Preformatted(text, styles['CodeBlock'])
def Q(text):        return Paragraph('<b>Q.</b> ' + text, styles['QQ'])
def A(text):        return Paragraph('<b>A.</b> ' + text, styles['AA'])
def Bullets(items):
    return ListFlowable(
        [ListItem(Paragraph(t, styles['ListItem']), leftIndent=12) for t in items],
        bulletType='bullet', start='circle', leftIndent=14, bulletFontSize=8,
    )


def make_table(rows, col_widths=None, header=True):
    style = [
        ('FONT',       (0, 0), (-1, -1), 'Helvetica', 9),
        ('TEXTCOLOR',  (0, 0), (-1, -1), colors.black),
        ('VALIGN',     (0, 0), (-1, -1), 'TOP'),
        ('ALIGN',      (0, 0), (-1, -1), 'LEFT'),
        ('LEFTPADDING',(0, 0), (-1, -1), 6),
        ('RIGHTPADDING',(0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING',(0, 0),(-1, -1), 4),
        ('LINEBELOW',  (0, 0), (-1, -1), 0.4, GRAY_200),
    ]
    if header:
        style += [
            ('BACKGROUND', (0, 0), (-1, 0), PRIMARY),
            ('TEXTCOLOR',  (0, 0), (-1, 0), colors.white),
            ('FONT',       (0, 0), (-1, 0), 'Helvetica-Bold', 9),
            ('LINEBELOW',  (0, 0), (-1, 0), 0.6, PRIMARY_D),
        ]
    t = Table(rows, colWidths=col_widths, repeatRows=1 if header else 0)
    t.setStyle(TableStyle(style))
    return t


# ---------------------------------------------------------------------------
# Page header / footer ------------------------------------------------------
# ---------------------------------------------------------------------------
def header_footer(canvas, doc):
    canvas.saveState()
    w, h = A4
    canvas.setFont('Helvetica', 8)
    canvas.setFillColor(GRAY_500)
    canvas.drawString(2 * cm, h - 1.2 * cm, 'NeuroInsight — ASD Assessment System')
    canvas.drawRightString(w - 2 * cm, h - 1.2 * cm, 'Documentation')
    canvas.setStrokeColor(GRAY_200)
    canvas.line(2 * cm, h - 1.4 * cm, w - 2 * cm, h - 1.4 * cm)
    canvas.drawRightString(w - 2 * cm, 1.2 * cm, f'Page {doc.page}')
    canvas.drawString(2 * cm, 1.2 * cm, 'Confidential · Research-Grade Tool')
    canvas.restoreState()


# ---------------------------------------------------------------------------
# Story ---------------------------------------------------------------------
# ---------------------------------------------------------------------------
story = []


# ---- Cover ------------------------------------------------------------------
story += [
    Spacer(1, 4 * cm),
    Paragraph('NeuroInsight', styles['CoverTitle']),
    Paragraph(
        'AI-Powered Autism Spectrum Disorder Assessment System<br/>'
        'Project Documentation &amp; Engineering Reference',
        styles['CoverSubtitle']),
    Spacer(1, 1.5 * cm),
    HRFlowable(width='60%', thickness=1, color=PRIMARY, hAlign='CENTER'),
    Spacer(1, 0.6 * cm),
    Paragraph(
        'Six-step Autism Framework · 5-Model Ensemble · SHAP Explainability · '
        'PDF Patient-Record Analyzer · Webcam Behavioral Session',
        styles['CoverSubtitle']),
    Spacer(1, 4 * cm),
    Paragraph('Generated by docs/generate_docs.py', styles['Note']),
    PageBreak(),
]


# ---- Section 1 — Project Overview ------------------------------------------
story += [
    H1('1. Project Overview'),
    P(
        'NeuroInsight is a research-grade machine-learning platform for early '
        'risk assessment of Autism Spectrum Disorder (ASD) in children aged '
        '2–12 years. It implements a clinically-inspired six-step '
        '<b>Autism Framework</b> that walks the user from initial screening '
        'through to a final, AI-supported diagnostic conclusion. The system '
        'integrates self-reported caretaker data, structured developmental '
        'tasks, and behavioural observations — enriched by uploaded '
        'patient records (PDF) and an optional webcam-based behavioural '
        'session — into a single LightGBM-driven risk prediction with '
        'SHAP explainability for clinical transparency.'
    ),
    H2('1.1 Purpose'),
    P(
        'Early identification of ASD typically depends on access to a '
        'developmental paediatrician and validated instruments such as '
        'M-CHAT-R/F, ADOS-2, or the ESCS. NeuroInsight is designed as a '
        '<b>decision-support tool</b> that surfaces a structured, evidence-'
        'backed risk score so non-specialist clinicians, schools, or research '
        'teams can triage children for further evaluation. It is not a '
        'substitute for formal clinical diagnosis.'
    ),
    H2('1.2 Tech Stack'),
    make_table([
        ['Layer', 'Technologies'],
        ['Frontend',       'React 18 (CDN, in-browser Babel) · hash router · Chart.js, jsPDF, html2canvas'],
        ['Backend',        'Flask 3 · flask-cors · Blueprints (assessment, report)'],
        ['ML',             'scikit-learn · LightGBM · imbalanced-learn (SMOTE) · SHAP'],
        ['Data',           'pandas · numpy · joblib · reportlab (PDF) · pypdf (extraction)'],
        ['Persistence',    'In-memory store for reports (production: swap for PostgreSQL)'],
        ['Browser APIs',   'getUserMedia, MediaRecorder, FormData, FileReader, Hash URL'],
    ], col_widths=[3 * cm, 13 * cm]),
    PageBreak(),
]


# ---- Section 2 — The 6-Step Autism Framework -------------------------------
story += [
    H1('2. The Six-Step Autism Framework'),
    P(
        'Each step has a defined clinical purpose, a UI-level interaction '
        'model, and a contribution to the final ML feature vector.'
    ),
    make_table([
        ['#', 'Step',                       'Inputs',                                              'ML Contribution'],
        ['1', 'Initial Screening',          'Age, gender, family history, birth/medical history, optional PDF record',
         'Demographic + structured binary flags + PDF evidence score'],
        ['2', 'Diagnostic Interview',       '15 MCQ items grouped into Behavior / Social / Communication',
         '15 ordinal scores (0–4) feed directly into the model'],
        ['3', 'Developmental Assessment',   'Image/pattern/decision tasks (10 metrics)',
         'IQ, processing speed, working memory, ToM, executive function'],
        ['4', 'Behavioural Analysis',       '12 features captured manually OR via webcam tap-events',
         'Movements, response speed, interaction patterns'],
        ['5', 'Collation &amp; Analysis',   '(automatic) merges all inputs',
         'Runs predict + SHAP on the combined vector'],
        ['6', 'Diagnostic Conclusion',      '(automatic) generates report',
         'Final risk class, scores, recommendations, contributing factors'],
    ], col_widths=[0.7 * cm, 3.4 * cm, 6.4 * cm, 5.5 * cm]),
    Spacer(1, 0.4 * cm),
    Note(
        '<b>Why six steps?</b> Splitting the assessment mirrors how '
        'clinicians work — screen first, then ask, then test, then '
        'observe, then synthesise. Each step is independently scoreable, so '
        'partial completions still produce a usable (warned) prediction.'
    ),
    PageBreak(),
]


# ---- Section 3 — Architecture & Directory Map ------------------------------
arch_tree = """\
neuroinsight/
├── backend/                      Flask API
│   ├── app.py                    App factory + SPA shell route
│   ├── routes/
│   │   ├── assessment.py        /api/assessment/* endpoints
│   │   └── report.py            /api/report/* endpoints
│   └── utils/
│       ├── report_generator.py  Diagnostic report builder
│       └── pdf_analyzer.py      PDF text extraction + lexicon scan
│
├── src/                          Domain logic
│   ├── data_generator.py        Synthetic dataset (1600 train / 400 test)
│   ├── preprocessor.py          Min-Max scaling, imputation, save/load
│   ├── feature_engineering.py   Composite scores (caretaker_total, etc.)
│   └── modules/                 Per-step validation + processing
│       ├── initial_screening.py
│       ├── caretaker_assessment.py
│       ├── cognitive_assessment.py
│       └── behavioral_observation.py
│
├── ml/                           ML pipeline
│   ├── train_models.py          Trains 5 models with 5-fold CV + SMOTE
│   ├── evaluate.py              Metrics, confusion matrices, ROC, edge cases
│   ├── shap_analysis.py         SHAP values + waterfall + force plots
│   ├── predict.py               ASDPredictor inference class (singleton)
│   └── plots/                   Generated PNGs
│
├── frontend/                     React 18 SPA
│   ├── index.html               SPA shell + CDN libs
│   └── static/
│       ├── js/app.jsx           All components, routing, state
│       ├── js/charts.js         Canvas helpers (gauge, radar, importance)
│       └── css/style.css        Theme + all UI styles
│
├── data/                         CSV datasets
│   ├── train.csv                1600 × 49
│   ├── test.csv                 400  × 49
│   └── generate_dataset.py      Thin wrapper over src/data_generator.py
│
├── models/                       Trained artifacts (.joblib)
├── reports/                      Generated diagnostic reports
├── tests/test_pipeline.py        56-test unit suite
├── docs/generate_docs.py         This file (PDF doc builder)
├── run.py                        CLI runner: --setup, --train, --serve, --test, --all
└── requirements.txt"""

story += [
    H1('3. Architecture &amp; Directory Map'),
    Code(arch_tree),
    H2('3.1 Layered Architecture'),
    Bullets([
        '<b>Data layer</b> — generation, preprocessing, feature engineering. Consumed by both training and inference.',
        '<b>Module layer</b> — per-step validators (used at API entry to flag bad inputs).',
        '<b>ML layer</b> — training, evaluation, SHAP, prediction. The <i>predict</i> module is a singleton loaded lazily on first request.',
        '<b>API layer</b> — thin Flask blueprints calling into ML and modules. Stateless except for the in-memory report store.',
        '<b>Presentation layer</b> — a single React SPA. All client routing is hash-based to avoid extra server config.',
    ]),
    PageBreak(),
]


# ---- Section 4 — File-by-File Reference ------------------------------------
file_rows = [
    ['File', 'Purpose'],
    ['run.py',                          'CLI entry point. Wraps setup, dataset gen, training, evaluation, server, tests.'],
    ['backend/app.py',                  'Creates Flask app, mounts blueprints, serves /, /assessment, /report (all to the SPA shell), and /health.'],
    ['backend/routes/assessment.py',    'Endpoints: /status, /screen, /caretaker, /cognitive, /behavioral, /analyze-pdf, /predict, /batch.'],
    ['backend/routes/report.py',        'Endpoints: /generate, /<id> (GET, DELETE), /list. Stores reports in an in-memory dict keyed by 8-char ID.'],
    ['backend/utils/report_generator.py','DiagnosticReportGenerator: builds patient_info, risk_summary, module_scores, clinical_notes, recommendations, model_agreement, raw_features, pdf_record.'],
    ['backend/utils/pdf_analyzer.py',   'pypdf extraction + 35-phrase regex lexicon. Returns matches, suggested_flags, ml_features (evidence score), summary.'],
    ['src/data_generator.py',           'Generates synthetic samples mimicking the clinical distribution (35/35/30 risk classes). 47 features + target.'],
    ['src/preprocessor.py',             'Min-Max scaling for numeric, imputation, fit/transform/save/load via joblib.'],
    ['src/feature_engineering.py',      'Adds caretaker_total_score, cognitive_composite, video_social_composite, etc.'],
    ['src/modules/*.py',                'Per-step validation + light processing helpers (e.g., InitialScreeningModule.validate(data)).'],
    ['ml/train_models.py',              'Loads train.csv → preprocess → SMOTE → 5-fold CV across 5 algorithms → picks LightGBM as primary → saves all .joblib artifacts.'],
    ['ml/evaluate.py',                  'Loads test.csv → metrics (accuracy, F1, ROC-AUC, confusion matrix) → saves plots → runs edge-case tests.'],
    ['ml/shap_analysis.py',             'TreeExplainer for LightGBM → per-prediction SHAP values → force / waterfall / summary plots.'],
    ['ml/predict.py',                   'ASDPredictor class. Loads preprocessor + all 5 models. predict_single(features, include_shap, all_models) returns risk_class/label/probability/confidence/SHAP/recommendation.'],
    ['frontend/index.html',             'SPA shell. Loads React 18, Babel-standalone, Chart.js, jsPDF, html2canvas via CDN. Renders into #root.'],
    ['frontend/static/js/app.jsx',      'Single-file React app: hash router, theme + toast contexts, Home, Assessment (6 steps including video session and PDF upload), Report viewer with PDF export.'],
    ['frontend/static/js/charts.js',    'Canvas helpers: drawRiskGauge, drawRadarChart, drawFeatureImportance.'],
    ['frontend/static/css/style.css',   'Medical-blue theme + dark mode + all step / video / PDF / MCQ / report styles.'],
    ['data/train.csv, test.csv',        '1600 / 400 synthetic rows with 47 features + ASD risk label (0/1/2).'],
    ['models/*.joblib',                 'Trained model artifacts: lightgbm.joblib (primary), random_forest, svm_rbf, gradient_boosting, logistic_regression, plus preprocessor.joblib and feature_cols.joblib.'],
    ['reports/',                        'Optional persisted reports (the in-memory store also writes here).'],
    ['tests/test_pipeline.py',          '56 unit tests across data generation, preprocessor, feature engineering, modules, ML pipeline, prediction API, edge cases, report generator.'],
    ['docs/generate_docs.py',           'This file. Run it to (re)generate NeuroInsight_Documentation.pdf.'],
]
story += [
    H1('4. File-by-File Reference'),
    make_table(file_rows, col_widths=[5 * cm, 11 * cm]),
    PageBreak(),
]


# ---- Section 5 — End-to-End Request Flow -----------------------------------
story += [
    H1('5. End-to-End Request Flow'),
    H2('5.1 A complete user journey'),
    Bullets([
        '<b>1. Browser → GET /</b> — Flask returns frontend/index.html. Babel-standalone compiles app.jsx in-browser. The hash router parses #/ and renders <i>Home</i>.',
        '<b>2. User clicks Begin Assessment</b> — hash changes to #/assessment, the <i>Assessment</i> component renders with TOTAL = 6 and step = 1.',
        '<b>3. Step 1 — Initial Screening</b> — form fields update local state. Optional: user uploads a patient-record PDF → POST /api/assessment/analyze-pdf → backend extracts text via pypdf, runs the regex lexicon, returns matches + suggested_flags + ml_features (evidence score). User clicks "Apply suggestions" to auto-fill flags.',
        '<b>4. Steps 2–4</b> — Diagnostic Interview MCQs, Developmental Assessment numeric inputs, Behavioural Analysis (manual OR webcam-based session). The video session uses getUserMedia + MediaRecorder; tap events are aggregated by computeFeaturesFromSession into 12 numeric/binary fields.',
        '<b>5. Step 5 — Collation</b> — useEffect on step==5 fires runCollation(). The component strips UI-only fields (medical_history_notes), parses numerics, merges PDF ml_features, and POSTs the combined payload to /api/assessment/predict.',
        '<b>6. Backend predict</b> — ASDPredictor singleton (lazy-loaded) calls preprocessor.transform(input) → lightgbm.predict_proba(X) → picks argmax → SHAP TreeExplainer.shap_values(X) → ranks top features → maps risk_class to clinical recommendation → returns JSON.',
        '<b>7. Step 6 — Diagnostic Conclusion</b> — ResultsPanel renders the risk gauge, probability bars, top SHAP features, and recommendation. User clicks "Generate Full Report".',
        '<b>8. Report</b> — POST /api/report/generate. DiagnosticReportGenerator builds the structured report (patient_info, module_scores, clinical_notes, recommendations, model_agreement, pdf_record). A UUID-derived 8-char ID is assigned and stored in memory.',
        '<b>9. Render</b> — frontend navigates to #/report?report=ID. ReportView renders all sections; downloadPDF uses html2canvas + jsPDF to produce a multi-page PDF.',
    ]),
    H2('5.2 Sequence diagram (text)'),
    Code(
"User -> Browser : interact with React form\n"
"Browser -> Flask : POST /api/assessment/analyze-pdf  (multipart, optional)\n"
"Flask  -> Browser: matches + suggested_flags + ml_features\n"
"\n"
"Browser -> Flask : POST /api/assessment/predict      (full feature dict)\n"
"Flask  -> Predictor: predict_single(features, include_shap=True)\n"
"Predictor -> sklearn: transform + predict_proba\n"
"Predictor -> SHAP: TreeExplainer.shap_values\n"
"Predictor -> Flask: prediction dict\n"
"Flask  -> Browser: JSON response\n"
"\n"
"Browser -> Flask : POST /api/report/generate\n"
"Flask  -> ReportGenerator: build structured report\n"
"Flask  -> Browser: report_id + report\n"
"Browser -> User  : render report; html2canvas+jsPDF on demand"),
    PageBreak(),
]


# ---- Section 6 — ML Models Deep Dive ---------------------------------------
story += [
    H1('6. ML Models — Deep Dive'),
    P(
        'NeuroInsight trains five models in parallel and selects the best '
        'performer (currently <b>LightGBM</b>) as the primary predictor. The '
        'remaining four are kept loaded so the report can show <i>model '
        'agreement</i> — a simple but powerful sanity check that flags '
        'predictions where the ensemble disagrees.'
    ),
    H2('6.1 Why an ensemble?'),
    Bullets([
        '<b>Robustness</b> — if one algorithm picks up a spurious correlation, others are unlikely to make the same mistake.',
        '<b>Calibration</b> — averaging tree-based probabilities with linear-model probabilities gives more conservative confidences.',
        '<b>Explainability</b> — logistic-regression coefficients provide a sanity check on SHAP values from the tree models.',
        '<b>Disagreement signal</b> — the report shows the per-model risk class. Heterogeneous votes are a clinical caution flag.',
    ]),
    H2('6.2 Per-model summary'),
    make_table([
        ['Model',               'Type',                          'Why used',                                                                         'Approx. test acc.'],
        ['Logistic Regression', 'Linear, probabilistic',         'Baseline; coefficient inspection; fast.',                                          '~0.73'],
        ['Random Forest',       'Bagged decision trees',         'Handles non-linearity, low-variance ensemble, no scaling needed.',                 '~0.85'],
        ['SVM (RBF)',           'Margin-based, kernelised',      'Strong on small/medium tabular sets, but slow at inference.',                       '~0.80'],
        ['Gradient Boosting',   'Sequential trees',              'Captures interactions; competitive baseline against LightGBM.',                      '~0.84'],
        ['LightGBM',            'Histogram-based GBDT',          'Primary. Fast training, leaf-wise growth, native handling of missings.',           '≥0.87'],
    ], col_widths=[3 * cm, 3.4 * cm, 7.6 * cm, 2 * cm]),
    H2('6.3 LightGBM — why it wins on tabular data'),
    Bullets([
        '<b>Histogram-based splitting</b> — buckets continuous features into discrete bins, so split-finding is O(#bins) instead of O(#samples).',
        '<b>Leaf-wise (best-first) growth</b> — grows the leaf that reduces loss the most, yielding lower error for the same #leaves vs level-wise growth.',
        '<b>Native categorical handling</b> — no one-hot blow-up.',
        '<b>Native missing-value support</b> — routes NaNs along the optimal split direction.',
        '<b>GOSS &amp; EFB</b> — Gradient-based One-Side Sampling and Exclusive Feature Bundling cut training time on wide datasets.',
    ]),
    H2('6.4 Class imbalance — SMOTE'),
    P(
        'Training data is roughly balanced (35/35/30) but small (1600 rows). '
        '<b>SMOTE</b> (Synthetic Minority Over-sampling Technique) creates '
        'synthetic minority-class samples by interpolating between nearest '
        'neighbours in feature space. Applied <i>inside each CV fold</i> to '
        'avoid leakage.'
    ),
    H2('6.5 Cross-validation strategy'),
    Bullets([
        '<b>5-fold StratifiedKFold</b> on training data — each fold preserves class proportions.',
        '<b>SMOTE inside each fold</b> — fit on training portion only; never on the held-out validation portion.',
        '<b>Test set is sacred</b> — test.csv is never touched during training; used only by ml/evaluate.py.',
    ]),
    PageBreak(),
]


# ---- Section 7 — Training Pipeline -----------------------------------------
story += [
    H1('7. Training Pipeline (ml/train_models.py)'),
    P('From raw CSV to saved .joblib artifacts in 6 stages:'),
    Bullets([
        '<b>1. Load</b> — read data/train.csv, separate features X from target y.',
        '<b>2. Preprocess</b> — fit a Preprocessor on X: imputation + Min-Max scaling. Save to models/preprocessor.joblib.',
        '<b>3. Cross-validation loop (5 folds, 5 models)</b> — inside each fold: SMOTE on the train portion → fit each model → record fold accuracy/F1.',
        '<b>4. Final fit</b> — each model is re-fit on the full SMOTE-augmented training set.',
        '<b>5. Save</b> — each model serialised to models/<name>.joblib; feature column order saved to feature_cols.joblib.',
        '<b>6. Pick primary</b> — highest mean CV F1 wins (LightGBM in current state).',
    ]),
    H2('7.1 Re-training'),
    Code(
"# regenerate data, retrain, re-evaluate\n"
"python run.py --generate-data\n"
"python run.py --train\n"
"python run.py --evaluate"),
    PageBreak(),
]


# ---- Section 8 — Inference Pipeline ----------------------------------------
story += [
    H1('8. Inference Pipeline (ml/predict.py)'),
    P(
        'A single <b>ASDPredictor</b> singleton is constructed lazily on the '
        'first call to <code>get_predictor()</code>. It loads the '
        'preprocessor, the feature-column order, and all five models. '
        'Subsequent calls reuse the same instance.'
    ),
    H2('8.1 Lazy-loading rationale'),
    Bullets([
        'Cold-start time — loading 5 .joblib files is a few hundred ms; we don’t want to pay it on every request.',
        'Test isolation — the predictor is only created when a route actually uses it, so unit tests can mock or skip it cleanly.',
        'Memory — a single shared instance keeps the server’s working set small.',
    ]),
    H2('8.2 predict_single() flow'),
    Code(
"feature_dict (in)\n"
"  | fill missing keys with safe defaults\n"
"  v\n"
"DataFrame ordered by feature_cols\n"
"  | preprocessor.transform()\n"
"  v\n"
"X (1, 47) numpy array\n"
"  | model.predict_proba(X)\n"
"  v\n"
"probas (1, 3)\n"
"  | argmax → risk_class\n"
"  | recommendation lookup\n"
"  v\n"
"prediction dict {risk_class, risk_label, probability, confidence,\n"
"                 all_class_probabilities, recommendation,\n"
"                 shap_explanation: {top_features [...]}}"),
    H2('8.3 SHAP details'),
    Bullets([
        'Uses <b>shap.TreeExplainer</b> for LightGBM (analytical, fast).',
        'Returns one SHAP value per feature per class. We sum across classes for the predicted class to get a single number per feature.',
        '<b>direction = "increases_risk"</b> if SHAP value &gt; 0 (toward higher risk class).',
        'Top 10 features by absolute SHAP value are surfaced in the report.',
    ]),
    PageBreak(),
]


# ---- Section 9 — Feature Engineering --------------------------------------
story += [
    H1('9. Feature Engineering &amp; Preprocessing'),
    H2('9.1 Composite scores (src/feature_engineering.py)'),
    Bullets([
        '<b>caretaker_total_score</b> — sum of the 15 ordinal MCQ items (range 0–60).',
        '<b>cognitive_composite</b> — normalised IQ + mean of accuracy scores (pattern recognition, attention).',
        '<b>video_social_composite</b> — mean of eye_contact_pct, imitation_response_rate, pointing_response, facial_expr_recognition, smile/10.',
        '<b>screen_risk_count</b> — number of "Yes" answers among the four binary screening flags.',
    ]),
    H2('9.2 Preprocessing (src/preprocessor.py)'),
    Bullets([
        '<b>Imputation</b> — missing numerics filled with column medians; binaries filled with 0.',
        '<b>Min-Max scaling</b> — numerics rescaled to [0, 1]. Required for SVM and Logistic Regression; harmless for trees.',
        '<b>Persistence</b> — fitted scaler saved as models/preprocessor.joblib so inference uses the exact same transform.',
    ]),
    PageBreak(),
]


# ---- Section 10 — SHAP Explainability --------------------------------------
story += [
    H1('10. SHAP Explainability'),
    P(
        '<b>SHAP</b> (SHapley Additive exPlanations) values borrow from '
        'cooperative game theory: each feature is a "player" and the '
        'prediction is the "payout"; SHAP fairly attributes the payout to '
        'each player. Mathematically, SHAP values are the unique attribution '
        'satisfying <i>local accuracy, missingness, and consistency</i>.'
    ),
    H2('10.1 What we use it for'),
    Bullets([
        '<b>Per-prediction explanation</b> — the report’s "Top Contributing Features" table.',
        '<b>Direction</b> — positive SHAP ⇒ pushes toward higher-risk class; negative ⇒ toward lower.',
        '<b>Sanity check</b> — if "eye_contact_percentage" is the top driver of a Low-Risk prediction, the model is paying attention to clinically meaningful features.',
    ]),
    H2('10.2 Caveats'),
    Note(
        'SHAP values are <i>model-conditional</i>. They explain what the '
        'model used — not what is causally true about ASD. Treat them '
        'as transparency, not causality.'
    ),
    PageBreak(),
]


# ---- Section 11 — PDF Patient-Record Analyzer ------------------------------
story += [
    H1('11. PDF Patient-Record Analyzer'),
    P(
        'In Step 1 the user can upload a clinical record (a previous '
        'assessment, a treatment summary, or a paediatrician’s note). '
        'NeuroInsight extracts text and runs a curated keyword scan to feed '
        'two things: (a) suggested values for the binary screening flags, '
        'and (b) an aggregate <code>ml_pdf_evidence_score</code> that is '
        'merged into the prediction payload.'
    ),
    H2('11.1 Pipeline'),
    Bullets([
        '<b>Receive</b> — multipart/form-data POST to /api/assessment/analyze-pdf with a single PDF file (max 8 MB).',
        '<b>Extract</b> — pypdf reads each page; failures on a single page do not abort the document.',
        '<b>Scan</b> — 35-phrase regex lexicon covering family/genetic, birth, development, diagnoses, co-occurring, behaviour, and treatment phrases.',
        '<b>Score</b> — each match contributes a severity weight (0.05–0.30); the sum is clamped to [0, 1] and returned as <code>evidence_score</code>.',
        '<b>Suggest</b> — phrases tied to a feature flag (premature_birth, family_history_asd, etc.) populate <code>suggested_flags</code>.',
        '<b>Surface</b> — frontend shows match snippets with surrounding context and a one-click "Apply suggestions" button.',
    ]),
    H2('11.2 Lexicon design principles'),
    Bullets([
        '<b>Specificity over recall</b> — we prefer false negatives over false positives; medical phrasing varies wildly.',
        '<b>Phrase-level not single-word</b> — "delay" alone is too noisy; "speech and language delay" is unambiguous.',
        '<b>Boundaries</b> — word boundaries (\\b) prevent partial matches like "tasd" inside a longer string.',
        '<b>Auditability</b> — every match is shown to the clinician with snippet context.',
    ]),
    H2('11.3 What it is NOT'),
    Note(
        'This is not OCR. Scanned-image PDFs return zero text and the analyzer '
        'reports "No extractable text". Adding OCR (e.g., Tesseract / Google '
        'Vision) is a clear future enhancement.'
    ),
    PageBreak(),
]


# ---- Section 12 — Behavioral Video Session ---------------------------------
story += [
    H1('12. Behavioural Video Session'),
    P(
        'Step 4 supports a guided webcam session as an alternative to manual '
        'data entry. The session simultaneously (a) records video for '
        'clinical audit and (b) collects structured tap-events that mirror '
        'how ADOS-2 / ESCS coders score interactions.'
    ),
    H2('12.1 Browser-side recording'),
    Bullets([
        '<b>getUserMedia</b> requests camera + microphone with a sensible default of 640×480 user-facing.',
        '<b>MediaRecorder</b> records the live stream into a Blob (default codec: video/webm, fallback: browser default).',
        '<b>Chunks</b> are accumulated via the dataavailable event and flushed at stop.',
        '<b>Local-only</b> — the recording is held in browser memory; download is offered, but no upload happens automatically.',
    ]),
    H2('12.2 The 8-task script (clinical references)'),
    make_table([
        ['#', 'Task',                                   'Reference'],
        ['1', 'Name Response',                          'M-CHAT-R/F item 13 · ADOS-2 Toddler RSI'],
        ['2', 'Eye Contact Observation',                'ADOS-2 Module 1 — quality of social overtures'],
        ['3', 'Joint Attention (Pointing)',             'ESCS — Responding to Joint Attention (RJA)'],
        ['4', 'Reciprocal Social Smile',                'M-CHAT-R/F item 9'],
        ['5', 'Motor Imitation',                        'ADOS-2 Toddler — Imitation'],
        ['6', 'Showing &amp; Sharing Interest',         'ESCS — Initiating Joint Attention (IJA)'],
        ['7', 'Facial Expression Recognition',          'ADOS-2 Module 1 affect probe'],
        ['8', 'Free Observation: Repetitive Behaviours','RBQ-2 · ADOS-2 RRB items'],
    ], col_widths=[0.7 * cm, 5.8 * cm, 9.5 * cm]),
    H2('12.3 Tap-events → features mapping'),
    P('<code>computeFeaturesFromSession(events)</code> in app.jsx:'),
    Code(
"eye_contact_percentage   = ec_taps / (ec_taps + aversion_taps)\n"
"gaze_duration_social_ms  = (eye_contact_task_seconds * 1000) / ec_taps\n"
"gaze_aversion_count      = aversion_taps\n"
"imitation_response_rate  = imitation_yes / (imitation_yes + imitation_no)\n"
"pointing_response_accuracy = 1 if point_response else 0\n"
"facial_expression_recognition = 1 if fe_yes else 0\n"
"social_smile_frequency   = smile_count / (smile_task_seconds / 60)\n"
"hand_flapping_detected   = 1 if hand_flap_count > 0 else 0\n"
"body_rocking_detected    = 1 if body_rock_count > 0 else 0\n"
"unusual_posture_detected = 1 if posture_count > 0 else 0\n"
"self_stimulatory_behavior_count = sum of all four RRB counters\n"
"joint_attention_episodes = pointing_yes + sharing_yes + min(8, ec_taps)"),
    H2('12.4 What about pure CV?'),
    P(
        'A true pixel-level pipeline (head-pose, gaze direction, motor '
        'stereotypies) needs server-side compute. The realistic upgrade '
        'path:'
    ),
    Bullets([
        '<b>MediaPipe Face Mesh / FaceLandmarker</b> for gaze direction and head pose.',
        '<b>MediaPipe Pose</b> for body/limb landmarks — hand-flapping detection becomes a frequency-domain check on wrist trajectories.',
        '<b>OpenCV optical flow</b> for body-rocking (low-frequency oscillation of torso centroid).',
        '<b>Wav2Vec/Whisper</b> on the audio track for speech timing analysis (response latency, vocabulary diversity).',
        '<b>Server endpoint</b> — add /api/assessment/upload-video that pipes the .webm into a worker queue (Celery/RQ); workers populate the same 12 features that tap-events currently produce.',
    ]),
    PageBreak(),
]


# ---- Section 13 — Adding IQ Games ------------------------------------------
story += [
    H1('13. How to Extend NeuroInsight: Adding IQ Games'),
    P(
        'A new IQ-style game (e.g., Corsi block-tapping, n-back, Raven’s '
        'matrices) is a perfect addition to <b>Step 3 — Developmental '
        'Assessment</b>. The recipe is the same regardless of the game: each '
        'game produces one or more numeric scores; those scores become new '
        'feature columns; the model is retrained.'
    ),
    H2('13.1 Recipe (8 steps)'),
    Bullets([
        '<b>1. Decide what features the game outputs.</b> Examples: <code>spatial_span_score</code> (max sequence length), <code>nback_accuracy</code> (0–1), <code>raven_correct_count</code>.',
        '<b>2. Add to the synthetic data generator</b> (<code>src/data_generator.py</code>) so retraining can include the new feature with realistic per-class distributions.',
        '<b>3. Add to the feature column list.</b> The next training run will save the new <code>feature_cols.joblib</code> with the new column order.',
        '<b>4. Add UI state</b> in <code>buildInitialState()</code> (frontend/static/js/app.jsx) with the new feature name and an empty default.',
        '<b>5. Build the game component.</b> Place it inside <code>StepDevelopmental</code>. Use <code>useState</code> for game state, <code>useEffect</code> for timers, and call <code>setField(\'spatial_span_score\', value)</code> when the game ends.',
        '<b>6. Update validation</b> in <code>validateStep(3)</code> if the new field is required.',
        '<b>7. Retrain</b> via <code>python run.py --generate-data &amp;&amp; python run.py --train</code>. Confirm the new feature appears in the SHAP top-10 list for at least some predictions.',
        '<b>8. Update the report.</b> If you want a dedicated card, add a row to <code>module_scores</code> in <code>backend/utils/report_generator.py</code>.',
    ]),
    H2('13.2 Worked example: Corsi block-tapping (spatial working memory)'),
    Bullets([
        '<b>Game design</b> — 9 squares on a grid. The system flashes a sequence of length k (start k=2). Child taps the same sequence. Increase k by 1 on success; on failure, end with span = k−1.',
        '<b>Feature</b> — <code>spatial_span_score</code> in [2, 9].',
        '<b>UI</b> — inside <code>StepDevelopmental</code>, render a 3×3 grid of touch-targets. A small reducer manages <code>{phase, sequence, taps, attempt, span}</code>.',
        '<b>State sync</b> — on game over: <code>setField(\'spatial_span_score\', span); setField(\'working_memory_score\', span * 11);</code> (rough conversion to existing 0–100 working-memory scale).',
        '<b>Synthetic data</b> — in <code>data_generator.py</code>, sample <code>spatial_span_score</code> from a class-conditional distribution (Low risk ∼ N(6, 1), Moderate ∼ N(5, 1), High ∼ N(4, 1.2)).',
        '<b>Retrain</b> and verify the model picks it up via SHAP.',
    ]),
    H2('13.3 Skeleton React component'),
    Code(
"function CorsiBlockGame({ onFinish }) {\n"
"  const [phase, setPhase]     = useState('idle'); // idle|show|recall|done\n"
"  const [sequence, setSequence] = useState([]);\n"
"  const [taps, setTaps]       = useState([]);\n"
"  const [span, setSpan]       = useState(0);\n"
"\n"
"  const startTrial = (k) => {\n"
"    const seq = Array.from({ length: k }, () => Math.floor(Math.random() * 9));\n"
"    setSequence(seq); setTaps([]); setPhase('show');\n"
"    seq.forEach((cell, i) => setTimeout(() => flash(cell), i * 700));\n"
"    setTimeout(() => setPhase('recall'), seq.length * 700 + 300);\n"
"  };\n"
"\n"
"  const onTap = (cell) => {\n"
"    if (phase !== 'recall') return;\n"
"    const next = [...taps, cell];\n"
"    if (cell !== sequence[taps.length]) { setSpan(sequence.length - 1); setPhase('done'); onFinish(sequence.length - 1); return; }\n"
"    if (next.length === sequence.length) startTrial(sequence.length + 1);\n"
"    else setTaps(next);\n"
"  };\n"
"\n"
"  // ...render 3x3 grid with onClick={() => onTap(i)}\n"
"}"),
    H2('13.4 Other game ideas to drop in'),
    Bullets([
        '<b>n-back</b> (working memory) — stream of letters; child responds when current matches the one n steps back. Score = hit-rate − false-alarm-rate.',
        '<b>Visual pattern matching</b> — 4-option Raven-style matrix completion. Score = accuracy out of 12.',
        '<b>Stroop variant</b> (executive function) — colour-name vs colour-ink. Score = accuracy + median response time.',
        '<b>Theory-of-mind probe</b> — simple Sally-Anne style story with multiple-choice answer.',
        '<b>Reaction-time task</b> — press button when stimulus appears. Median RT → <code>processing_speed_ms</code>.',
    ]),
    PageBreak(),
]


# ---- Section 14 — API Reference --------------------------------------------
story += [
    H1('14. API Reference'),
    H2('14.1 Assessment endpoints'),
    make_table([
        ['Method', 'Endpoint',                          'Body / Form',                 'Returns'],
        ['GET',    '/api/assessment/status',            '—',                       'service info, models_loaded, steps[]'],
        ['POST',   '/api/assessment/screen',            'JSON: 6 screening fields',    'validation result'],
        ['POST',   '/api/assessment/caretaker',         'JSON: 15 ordinal scores',     'validation result'],
        ['POST',   '/api/assessment/cognitive',         'JSON: 10 numeric fields',     'validation result'],
        ['POST',   '/api/assessment/behavioral',        'JSON: 12 numeric/binary',     'validation result'],
        ['POST',   '/api/assessment/analyze-pdf',       'multipart: file=PDF',         'matches, suggested_flags, ml_features, summary'],
        ['POST',   '/api/assessment/predict',           'JSON: full feature dict',     'risk_class, risk_label, probability, confidence, recommendation, shap_explanation'],
        ['POST',   '/api/assessment/batch',             'JSON: { records: [...] }',    'list of predictions'],
    ], col_widths=[1.6 * cm, 4.6 * cm, 4.6 * cm, 5.2 * cm]),
    H2('14.2 Report endpoints'),
    make_table([
        ['Method', 'Endpoint',              'Body',                                                          'Returns'],
        ['POST',   '/api/report/generate',  'patient_data, patient_info, predictions, shap_values, pdf_record','report_id, full report'],
        ['GET',    '/api/report/<id>',      '—',                                                         'full report'],
        ['GET',    '/api/report/list',      '—',                                                         'summaries[]'],
        ['DELETE', '/api/report/<id>',      '—',                                                         'success message'],
    ], col_widths=[1.6 * cm, 4 * cm, 7.4 * cm, 3 * cm]),
    PageBreak(),
]


# ---- Section 15 — Interview Questions --------------------------------------
QA = [

    # ---------- Python -----------------------------------------------------
    ('Section A — Python &amp; Backend', None, None),

    ('What is the difference between a list and a tuple in Python?',
     'Lists are mutable and tuples are immutable. Tuples are hashable so they can be used as dict keys or set members; lists cannot. '
     'Tuples are slightly faster and more memory-efficient. Use tuples for fixed records and lists for collections that change.'),

    ('Explain Python decorators.',
     'A decorator is a callable that takes a function and returns a (typically wrapped) function. It is applied with the @name syntax above a definition. '
     'They are used for cross-cutting concerns: logging, authorisation, caching (@lru_cache), routing (@app.route in Flask), property access (@property), and class methods (@staticmethod, @classmethod).'),

    ('What is the GIL and how does it affect concurrency?',
     'CPython’s Global Interpreter Lock prevents more than one thread from executing Python bytecode simultaneously. '
     'Threading is therefore useful for I/O-bound work (waiting on network/disk releases the GIL) but does not help CPU-bound work; '
     'use multiprocessing or native C extensions (numpy, lightgbm) for CPU-bound parallelism.'),

    ('Difference between <code>is</code> and <code>==</code>.',
     '<code>is</code> compares object identity (same memory location). <code>==</code> compares value equality via __eq__. '
     'Use <code>is</code> for None / True / False checks; use <code>==</code> for value comparisons.'),

    ('List comprehension vs generator expression.',
     'List comprehensions <code>[x*2 for x in xs]</code> build the entire list in memory. Generator expressions <code>(x*2 for x in xs)</code> are lazy, '
     'producing one value at a time. Use generators when the data is large or you only iterate once.'),

    ('Explain the with statement / context managers.',
     'A context manager defines __enter__ and __exit__. <code>with open(f) as fh:</code> guarantees the file is closed even on exception. '
     'You can build your own with the <code>contextlib.contextmanager</code> decorator.'),

    ('How do you handle exceptions cleanly?',
     'Catch the most specific exception you can; never bare <code>except:</code>. Use <code>except E as e</code> + logging. '
     'Use <code>raise NewError(...) from e</code> to preserve the original cause. Reserve <code>else</code> for code that runs only if no exception was raised; '
     '<code>finally</code> for cleanup that must always run.'),

    # ---------- Flask ------------------------------------------------------
    ('Section B — Flask &amp; APIs', None, None),

    ('What is a Flask Blueprint and where does NeuroInsight use them?',
     'A Blueprint is a way to group routes and resources into a reusable module. NeuroInsight defines two: '
     '<code>assessment_bp</code> (mounted at /api/assessment) and <code>report_bp</code> (at /api/report). This keeps the app factory thin and lets each blueprint own its own URL prefix and error handlers.'),

    ('How is JSON received and validated in NeuroInsight?',
     '<code>request.get_json(silent=True)</code> parses the body. The per-step modules under <code>src/modules/</code> '
     'have a <code>validate(data)</code> method that returns errors before prediction runs. Strict typing for production would use Pydantic or Marshmallow.'),

    ('What is CORS and why does this project need it?',
     'CORS = Cross-Origin Resource Sharing. Browsers block AJAX requests across origins by default. '
     '<code>flask-cors</code> adds the Access-Control-Allow-* headers so a frontend served from a different origin (or a developer’s localhost) can call the API.'),

    ('How does a single-page React app live behind Flask routing here?',
     'All page routes (/, /assessment, /report) return the same <code>index.html</code> shell. The hash-based router inside <code>app.jsx</code> reads <code>window.location.hash</code> '
     'and renders the appropriate component. This avoids needing a Node build pipeline and keeps deep links working.'),

    ('How would you secure these APIs in production?',
     'HTTPS termination at the load balancer; auth via short-lived JWTs; per-user rate limiting (Flask-Limiter); '
     'input validation (Pydantic) and output schema; CSRF only for cookie-auth endpoints; secrets via environment variables; security headers (HSTS, X-Frame-Options); '
     'logging without PHI; audit trail of report access.'),

    # ---------- ML Fundamentals -------------------------------------------
    ('Section C — ML Fundamentals', None, None),

    ('Explain the bias-variance trade-off.',
     'Bias is error from oversimplified assumptions (underfit); variance is error from sensitivity to small training fluctuations (overfit). '
     'You decrease bias by adding capacity (more features, deeper trees) and decrease variance by regularising or averaging (bagging, more data). '
     'There’s an optimum that minimises total error.'),

    ('How do you detect overfitting?',
     'Train metric &gt;&gt; validation metric; learning curves where train loss keeps falling while val loss rises; '
     'huge spread between CV folds. Mitigations: more data, regularisation, dropout, early stopping, simpler model, cross-validation, data augmentation.'),

    ('What is k-fold cross-validation?',
     'Split training data into k equal partitions. For each fold, train on k−1 partitions and validate on the held-out one. '
     'Average the k validation scores. Reduces the variance of the estimate of out-of-sample performance compared to a single train/val split. '
     'NeuroInsight uses StratifiedKFold(k=5) to preserve class proportions.'),

    ('What is SMOTE and why is it applied inside the CV loop?',
     'SMOTE creates synthetic minority samples by interpolating between nearest neighbours. '
     'If applied <i>before</i> the CV split, synthetic samples leak across train/val and inflate metrics. '
     'NeuroInsight applies SMOTE only on the train portion of each fold, preserving an honest validation.'),

    ('What is a confusion matrix and what does each cell mean?',
     'For binary classification: TP (correctly positive), FN (missed positive), FP (false alarm), TN (correctly negative). '
     'Precision = TP / (TP + FP). Recall = TP / (TP + FN). F1 = harmonic mean. For multi-class (NeuroInsight has 3), '
     'the matrix is k×k and the same metrics are computed per class then averaged (macro/weighted).'),

    ('When do you optimise for precision vs recall?',
     'Precision matters when false positives are costly (spam filter blocking ham). '
     'Recall matters when false negatives are costly (cancer screening missing real cases). '
     'For NeuroInsight, recall on High Risk is more important than precision — missing a true case is worse than over-referring.'),

    ('What is ROC-AUC and what does an AUC of 0.50 mean?',
     'ROC plots TPR vs FPR over all decision thresholds. AUC is the area under that curve and equals the probability the model ranks a random positive above a random negative. '
     '0.5 = random; 1.0 = perfect. NeuroInsight computes macro-OvR ROC-AUC for multi-class.'),

    ('Why scale features? Which models actually need it?',
     'Distance-based (KNN, SVM with RBF) and gradient-descent models (logistic regression, neural nets) are scale-sensitive. Tree-based models (RF, GBM, LightGBM) are not. '
     'NeuroInsight uses Min-Max scaling because some of its models are scale-sensitive; trees are unaffected.'),

    # ---------- Specific Models -------------------------------------------
    ('Section D — Specific Models', None, None),

    ('Why is LightGBM the primary model in NeuroInsight?',
     'On tabular data with mixed numeric/categorical/missing values, LightGBM consistently wins on accuracy/training-time. Specifically: '
     '<b>histogram-based splitting</b> (O(#bins) instead of O(#samples)), <b>leaf-wise growth</b> (lower error per leaf), '
     'native missing-value routing, and native categorical handling without one-hot blow-up.'),

    ('Random Forest vs Gradient Boosting — the core difference.',
     'Random Forest builds many independent deep trees in parallel and averages them — reduces variance. '
     'Gradient Boosting builds shallow trees <i>sequentially</i>, each correcting residuals of the prior — reduces bias. '
     'Boosting usually beats RF on accuracy but is more sensitive to hyperparameters and overfit-prone.'),

    ('How would you tune LightGBM?',
     'Start with <code>num_leaves</code> (controls capacity, default 31) and <code>learning_rate</code> (typical 0.01–0.1). '
     'Add <code>min_data_in_leaf</code> to regularise, <code>feature_fraction</code> + <code>bagging_fraction</code> for stochasticity. '
     'Use early-stopping on a validation set and tune via Optuna (Bayesian) rather than grid search.'),

    ('Why use SVM with an RBF kernel here?',
     'It captures non-linear decision boundaries via the kernel trick (mapping to high-dim space without explicit transform). '
     'Strong on small/medium tabular data with clear margins. Downside: O(n²) training, no native probability calibration (Platt scaling needed).'),

    # ---------- SHAP -------------------------------------------------------
    ('Section E — SHAP Explainability', None, None),

    ('What is a SHAP value, intuitively?',
     'For a single prediction, the SHAP value of feature X is its average <i>marginal contribution</i> across all possible orderings of features. '
     'It tells you "how much did this feature push the prediction up or down?". They have a strong theoretical basis (Shapley values from cooperative game theory).'),

    ('Why prefer SHAP over feature_importances_?',
     'feature_importances_ is global and aggregated (e.g., total gain). SHAP works at the individual-prediction level, which is what clinicians need. '
     'It also has direction (positive / negative) and is consistent across models with the same predictions.'),

    ('Which SHAP explainer does this project use, and why?',
     'TreeExplainer for LightGBM. It exploits the tree structure for an exact, polynomial-time computation of SHAP values — several orders of magnitude faster than KernelExplainer.'),

    # ---------- Frontend ---------------------------------------------------
    ('Section F — React &amp; Frontend', None, None),

    ('How does the React app run without a build step?',
     'index.html loads React 18 and @babel/standalone from CDN. The app.jsx file is loaded with type="text/babel"; Babel-standalone compiles it in the browser. '
     'Trade-off: simpler dev loop and no node tooling, but a slower first paint and no minification. Production-ready apps would use Vite/Webpack.'),

    ('Explain useState and useEffect.',
     '<code>useState(initial)</code> returns <code>[value, setValue]</code> for component-local state. '
     '<code>useEffect(fn, deps)</code> runs <code>fn</code> after render. With <code>[]</code> deps it runs once on mount; with deps it re-runs when any change. '
     'The function may return a cleanup that runs before the next effect (or on unmount).'),

    ('How is global state shared across pages here?',
     'Theme and toast notifications use React Context (<code>ThemeProvider</code>, <code>ToastProvider</code>). '
     'Cross-page handoff for the report ID uses sessionStorage because the hash-based router doesn’t preserve component state across route changes.'),

    ('How does the webcam recording work in the browser?',
     '<code>navigator.mediaDevices.getUserMedia({ video, audio })</code> obtains a MediaStream. '
     '<code>new MediaRecorder(stream)</code> records to chunks via the <code>dataavailable</code> event. On stop, the chunks are assembled into a Blob '
     'and a download link is created with <code>URL.createObjectURL</code>.'),

    ('How does the Diagnostic Conclusion become a PDF?',
     'The report DOM is rendered to a canvas via <b>html2canvas</b>, the canvas is exported as a PNG data URL, and <b>jsPDF</b> adds it to an A4 page. '
     'For tall reports we paginate by adjusting the y-offset and adding new pages.'),

    # ---------- System / Project ------------------------------------------
    ('Section G — System &amp; Project-specific', None, None),

    ('Walk through what happens when a user clicks "Submit".',
     'Step 5’s useEffect calls <code>runCollation()</code>. The frontend strips UI-only fields, parses numerics, merges PDF ml_features, and POSTs to /api/assessment/predict. '
     'The Flask route loads the singleton ASDPredictor (lazy first time), preprocesses inputs, calls predict_proba on LightGBM, computes SHAP, and returns the prediction. '
     'The frontend renders ResultsPanel and the user can click "Generate Full Report" → POST /api/report/generate → stores in memory and returns an 8-char ID → navigation to /report?report=ID.'),

    ('How is the ML model served — cold start, memory, concurrency?',
     'A module-level singleton <code>_predictor = None</code> with a lazy <code>get_predictor()</code> initialiser. '
     'First call loads ~5 MB of joblib artifacts; subsequent calls are O(features). Flask’s default dev server is single-threaded; '
     'production should use gunicorn with multiple workers and a shared model cache (since each worker has its own memory, the singleton lives per-worker).'),

    ('How would you persist reports beyond the in-memory dict?',
     'Add a database (PostgreSQL via SQLAlchemy is already in requirements). Replace <code>_report_store: dict</code> with a Report model holding columns for id, patient_info, risk_summary (JSONB), generated_at. '
     'For PDFs, store the rendered binary in object storage (S3) keyed by report_id.'),

    ('How would you deploy this to production?',
     'Containerise (multi-stage Dockerfile that installs requirements once and copies the trained models in). '
     'Run with gunicorn behind nginx; static files served by nginx or a CDN. '
     'Add health (/health), liveness, readiness probes; environment-based config (.env via python-dotenv). '
     'Persist reports in PostgreSQL; logs to stdout for the orchestrator. '
     'For ML: model registry (MLflow), drift monitoring, retraining schedule via Airflow.'),

    ('How would you add online learning or retraining?',
     'Collect ground-truth labels post-hoc (clinician confirms diagnosis). Append to a labelled-events table. '
     'Trigger a periodic batch retrain (Airflow DAG) that reads labelled data, retrains, runs evaluation against holdout, and — if metrics are non-regressive — promotes the model to the serving slot. '
     'Use shadow inference to validate before swap.'),

    ('How does the PDF analyzer feed the ML model?',
     'The analyzer scans extracted text against a curated regex lexicon. Matches that have a <code>suggested_flag</code> map to existing binary feature columns (premature_birth, family_history_asd, etc.) and are returned as <code>suggested_flags</code>. '
     'The aggregate severity sum is clamped to [0, 1] and returned as <code>ml_features.ml_pdf_evidence_score</code>. The frontend merges those into the predict payload.'),

    ('How does the video session populate features?',
     'During each of the 8 tasks, the caretaker taps event buttons. <code>computeFeaturesFromSession(events)</code> aggregates these into the 12 numeric/binary behavioural fields. '
     'Eye-contact percentage is taps/(taps+aversion); imitation rate is yes/(yes+no); etc. The recorded video is held in browser memory and offered as a downloadable .webm for clinical review.'),

    ('Walk through the SHAP explanation flow at inference time.',
     '1) Predict_single calls TreeExplainer.shap_values on the preprocessed (1, 47) array. '
     '2) For multi-class, SHAP returns a list of arrays, one per class. We take the array for the predicted class. '
     '3) We zip features with SHAP values, sort by absolute value, and keep the top 10 with their direction. '
     '4) The frontend renders horizontal bars in the Diagnostic Conclusion and the Report.'),

    # ---------- MLOps -----------------------------------------------------
    ('Section H — MLOps &amp; Production', None, None),

    ('How would you detect data drift in this system?',
     'Track per-feature distribution statistics (mean, std, quantiles) over moving windows in production. '
     'Compute KL divergence or KS test against the training distribution; alert on threshold breach. '
     'Also track prediction distribution — sudden shifts in High Risk rate suggest drift even when input features look normal.'),

    ('How would you monitor model performance without ground truth?',
     'Proxy metrics: prediction confidence distribution, output entropy, feature-importance stability via SHAP, '
     'manual review queues for predictions near the decision boundary. Capture clinician overrides as eventual ground truth.'),

    ('How would you A/B test a new model?',
     'Shadow mode first: send all traffic to the live model and the candidate; record disagreements but only return the live model’s output. '
     'Then a canary: route a small percentage of traffic to the candidate and compare metrics. '
     'Promote on parity / improvement; rollback on regression.'),

    ('What’s your strategy for handling PHI in this project?',
     'Treat patient_info and uploaded PDFs as PHI: encrypt at rest (AES-256) and in transit (TLS); strict access logging; tokenised IDs in URLs (already done); '
     'no PHI in logs; configurable retention with secure delete; '
     'de-identify before any analytics export.'),

    ('How do you version models?',
     'Joblib filenames with semantic version + git tag; metadata.json in models/ recording training data hash, hyperparameters, metrics. '
     'For traceability, embed model_version in the prediction response and persist it with each report so you can re-explain old reports.'),

    # ---------- Generic ---------------------------------------------------
    ('Section I — Generic Software-Engineering', None, None),

    ('Explain SOLID principles briefly.',
     '<b>S</b>ingle responsibility — a class does one thing. <b>O</b>pen/closed — open for extension, closed for modification. '
     '<b>L</b>iskov substitution — subclasses substitutable for parents. <b>I</b>nterface segregation — prefer many small interfaces over one big one. '
     '<b>D</b>ependency inversion — depend on abstractions, not concretions.'),

    ('How would you debug a slow API endpoint?',
     'Profile the request (flask-profiler / py-spy) to find the hotspot. Check DB query plans (EXPLAIN ANALYZE). '
     'Look for N+1 queries, missing indexes, heavy serialisation. Cache idempotent responses. Move expensive work to a background worker if user-blocking is acceptable.'),

    ('What is idempotency and why does it matter for APIs?',
     'An idempotent operation produces the same effect whether called once or many times. GET, PUT, DELETE are idempotent; POST typically isn’t. '
     'Idempotency makes retries safe — important for unreliable networks. Use idempotency keys for non-idempotent POSTs (e.g., payments).'),

    ('What does a good Git commit look like?',
     'A small, atomic change with one purpose. Imperative subject (“Add PDF analyzer”, not “Added”). '
     'Body explains <i>why</i>, not <i>what</i> (the diff already shows what). Reference the issue or ticket. Don’t mix refactors and feature work.'),

    ('What’s the difference between unit, integration, and e2e tests?',
     'Unit tests isolate one function/class with mocks; cheap and fast. Integration tests exercise multiple components together (e.g., route + DB). '
     'End-to-end tests drive the full system through the user interface. NeuroInsight’s 56-test suite is mostly unit + small integration.'),

    ('Explain the CAP theorem.',
     'A distributed system can guarantee at most two of: <b>C</b>onsistency, <b>A</b>vailability, <b>P</b>artition tolerance. '
     'Network partitions are inevitable, so the real choice is between consistency and availability during a partition. '
     'CP systems (e.g., HBase) reject writes; AP systems (e.g., Cassandra) accept them with eventual consistency.'),
]

story += [H1('15. Interview Questions — Full-Stack AI Engineer'),
          P('A curated set of questions covering Python, Flask, ML fundamentals, the specific models in this project, '
            'SHAP, React, MLOps, and general engineering. Each comes with a model answer.')]
for q, a in [(x[0], x[1]) for x in QA]:
    if a is None:
        story.append(H2(q))
    else:
        story.append(Q(q))
        story.append(A(a))
story.append(PageBreak())


# ---- Section 16 — Operational Commands -------------------------------------
story += [
    H1('16. Operational Commands'),
    Code(
"# First-time setup\n"
"./venv/Scripts/python.exe -m pip install -r requirements.txt\n"
"\n"
"# One-off pipeline (data + train + evaluate)\n"
"python run.py --all\n"
"\n"
"# Run individual stages\n"
"python run.py --generate-data        # creates data/train.csv & test.csv\n"
"python run.py --train                # 5 models with 5-fold CV + SMOTE\n"
"python run.py --evaluate             # confusion matrices + ROC plots\n"
"python run.py --test                 # 56-test unit suite (unittest)\n"
"\n"
"# Serve the SPA + API\n"
"python run.py --serve                # http://localhost:5000\n"
"\n"
"# Regenerate this PDF\n"
"python docs/generate_docs.py"),
    H2('16.1 Useful HTTP probes'),
    Code(
"curl http://localhost:5000/health\n"
"curl http://localhost:5000/api/assessment/status\n"
"\n"
"# Upload a PDF for analysis\n"
"curl -F 'file=@patient_record.pdf' \\\n"
"     http://localhost:5000/api/assessment/analyze-pdf"),
    PageBreak(),
]


# ---- Glossary --------------------------------------------------------------
glossary_rows = [
    ['Term', 'Meaning'],
    ['ASD',       'Autism Spectrum Disorder — a neurodevelopmental condition.'],
    ['ADOS-2',    'Autism Diagnostic Observation Schedule, 2nd Ed. — gold-standard observational assessment.'],
    ['M-CHAT-R/F','Modified Checklist for Autism in Toddlers, Revised + Follow-Up — a validated parent screen.'],
    ['ESCS',      'Early Social Communication Scales — joint-attention coding paradigm.'],
    ['RBQ-2',     'Repetitive Behaviour Questionnaire-2 — caregiver-rated RRB measure.'],
    ['IJA / RJA', 'Initiating / Responding to Joint Attention.'],
    ['RRB',       'Restricted &amp; Repetitive Behaviours.'],
    ['SHAP',      'SHapley Additive exPlanations — per-prediction feature attribution.'],
    ['SMOTE',     'Synthetic Minority Over-sampling Technique — generates synthetic minority samples.'],
    ['LightGBM',  'Microsoft’s Gradient Boosting Decision Tree library; primary model here.'],
    ['SPA',       'Single-Page Application.'],
    ['SHAP value','Average marginal contribution of a feature to a single prediction.'],
    ['PHI',       'Protected Health Information — anything identifying a patient.'],
]
story += [
    H1('Appendix — Glossary'),
    make_table(glossary_rows, col_widths=[3 * cm, 13 * cm]),
]


# ---------------------------------------------------------------------------
# Build PDF -----------------------------------------------------------------
# ---------------------------------------------------------------------------
def build():
    doc = SimpleDocTemplate(
        OUT_PATH, pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=2 * cm, bottomMargin=2 * cm,
        title='NeuroInsight Documentation',
        author='NeuroInsight Project',
        subject='ASD Assessment System — Engineering Reference',
    )
    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    size_kb = os.path.getsize(OUT_PATH) // 1024
    print(f'Wrote {OUT_PATH} ({size_kb} KB)')


if __name__ == '__main__':
    build()
