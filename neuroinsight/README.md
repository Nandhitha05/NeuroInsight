# NeuroInsight — AI-Powered ASD Assessment System

A research-grade machine learning platform for Autism Spectrum Disorder (ASD) risk assessment in children aged 2–12 years.

---

## Project Overview

NeuroInsight implements a **6-step Autism Framework** that walks the user from
initial screening through to a final, AI-supported diagnostic conclusion:

1. **Initial Screening** — quick check covering age, gender, medical history,
   and family background; decides whether deeper evaluation is needed.
2. **Diagnostic Interview** — structured multiple-choice questions for parents
   or guardians, focused on **behavior changes**, **social interaction**, and
   **communication skills**.
3. **Developmental Assessment** — presents images, patterns, and simple tasks
   while observing the child's **understanding**, **reaction**, and
   **decision-making** to gauge cognitive and developmental ability.
4. **Behavioral Analysis** — real-time tracking of **movements**, **response
   speed**, and **interaction patterns** (optional camera-based tracking).
5. **Collation & Analysis** — merges data from all previous steps and applies
   the trained ML pipeline to detect patterns and convert raw inputs into
   meaningful diagnostic insights.
6. **Diagnostic Conclusion** — generates the final report with risk
   classification, score breakdown, contributing factors, and clinical
   recommendations.

A **LightGBM ensemble** (with 5-fold cross-validation and SMOTE class balancing)
produces risk classifications with **SHAP explainability** for clinical transparency.

---

## Architecture

```
NeuroInsight
├── Data Layer
│   ├── src/data_generator.py       — Synthetic dataset generation
│   ├── src/preprocessor.py         — Min-Max scaling, imputation
│   └── src/feature_engineering.py  — Composite score computation
│
├── Assessment Modules
│   ├── src/modules/initial_screening.py
│   ├── src/modules/caretaker_assessment.py
│   ├── src/modules/cognitive_assessment.py
│   └── src/modules/behavioral_observation.py
│
├── ML Layer
│   ├── ml/train_models.py          — 5-model training pipeline
│   ├── ml/evaluate.py              — Metrics, plots, edge-case tests
│   ├── ml/shap_analysis.py         — SHAP values and waterfall plots
│   └── ml/predict.py               — ASDPredictor inference class
│
├── Backend (Flask)
│   ├── backend/app.py
│   ├── backend/routes/assessment.py
│   ├── backend/routes/report.py
│   └── backend/utils/report_generator.py
│
└── Frontend (React SPA)
    ├── frontend/index.html          — SPA shell (React 18 via CDN)
    ├── frontend/static/js/app.jsx   — 6-step assessment + report viewer
    ├── frontend/static/js/charts.js — Canvas helpers (gauge, radar, SHAP)
    └── frontend/static/css/         — Stylesheet (medical blue theme)
```

---

## Dataset Description

**1600 train / 400 test** synthetic samples with **47 features**:

| Framework Step               | Count | Key Features |
|------------------------------|-------|--------------|
| 1. Initial Screening         | 6     | age, gender, family_history_asd, premature_birth, birth_complications, developmental_delay_history |
| 2. Diagnostic Interview      | 15    | social_interaction_score … adaptive_behavior_score (0–4 MCQ) — grouped by behavior / social / communication |
| 3. Developmental Assessment  | 10    | iq_score, pattern_recognition_accuracy, processing_speed_ms, attention_task_accuracy, theory_of_mind_score |
| 4. Behavioral Analysis       | 12    | eye_contact_percentage, joint_attention_episodes, hand_flapping_detected, gaze_duration_social_ms |
| Derived Composites           | 5     | caretaker_total_score, cognitive_composite, video_social_composite |

**Target:** `risk_label` — Low Risk (0), Moderate Risk (1), High Risk (2)  
**Distribution:** 35% Low, 35% Moderate, 30% High

---

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Generate Datasets

```bash
python run.py --generate-data
```

Creates `data/train.csv` (1600 rows) and `data/test.csv` (400 rows).

### 3. Train Models

```bash
python run.py --train
```

Trains all 5 models with 5-fold CV and SMOTE. Models saved to `models/`.

### 4. Evaluate

```bash
python run.py --evaluate
```

Generates confusion matrices and ROC curves in `ml/plots/`.

### 5. Start the Web Application

```bash
python run.py --serve
```

Open http://localhost:5000 in your browser.

### 6. Run All Steps

```bash
python run.py --all
```

### 7. Run Tests

```bash
python run.py --test
```

---

## Step-by-Step Instructions

```bash
# 1. Clone / navigate to project
cd C:\project\other\moneesh\neuroinsight

# 2. Install dependencies
pip install -r requirements.txt

# 3. Full pipeline
python run.py --generate-data
python run.py --train
python run.py --evaluate
python run.py --serve

# OR in one command:
python run.py --all
python run.py --serve
```

---

## Expected Performance Metrics

| Model               | CV Accuracy | Test Accuracy | Test F1 |
|---------------------|-------------|---------------|---------|
| LightGBM (primary)  | ~0.90       | ≥ 0.87        | ≥ 0.87  |
| Random Forest       | ~0.87       | ~0.85         | ~0.85   |
| Gradient Boosting   | ~0.86       | ~0.84         | ~0.84   |
| SVM RBF             | ~0.82       | ~0.80         | ~0.80   |
| Logistic Regression | ~0.75       | ~0.73         | ~0.73   |

---

## API Documentation

### Assessment Endpoints

The framework's six steps map onto the API as follows. Steps 5 (Collation &
Analysis) and 6 (Diagnostic Conclusion) are produced by `/predict` and
`/api/report/*` rather than being separate per-step endpoints.

| Method | Endpoint                        | Framework Step                       |
|--------|---------------------------------|--------------------------------------|
| GET    | `/api/assessment/status`        | Health check, model availability     |
| POST   | `/api/assessment/screen`        | Step 1: Initial Screening            |
| POST   | `/api/assessment/caretaker`     | Step 2: Diagnostic Interview         |
| POST   | `/api/assessment/cognitive`     | Step 3: Developmental Assessment     |
| POST   | `/api/assessment/behavioral`    | Step 4: Behavioral Analysis          |
| POST   | `/api/assessment/predict`       | Step 5: Collation & Analysis (full prediction) |
| POST   | `/api/assessment/batch`         | Batch prediction                     |

### Report Endpoints (Step 6 — Diagnostic Conclusion)

| Method | Endpoint                  | Description                          |
|--------|---------------------------|--------------------------------------|
| POST   | `/api/report/generate`    | Generate diagnostic conclusion report |
| GET    | `/api/report/<id>`        | Retrieve report by ID                |
| GET    | `/api/report/list`        | List all reports                     |
| DELETE | `/api/report/<id>`        | Delete a report                      |

### Example: Prediction Request

```json
POST /api/assessment/predict
{
  "age": 4.5,
  "gender": 0,
  "family_history_asd": 1,
  "iq_score": 72,
  "eye_contact_percentage": 0.20,
  "social_interaction_score": 3,
  "hand_flapping_detected": 1
}
```

### Example: Prediction Response

```json
{
  "success": true,
  "prediction": {
    "risk_class": 2,
    "risk_label": "High Risk",
    "probability": 0.84,
    "confidence": 0.84,
    "recommendation": "URGENT: Refer to developmental pediatrician...",
    "shap_explanation": {
      "top_features": [
        {"feature": "eye_contact_percentage", "shap_value": 0.312, "direction": "increases_risk"},
        ...
      ]
    }
  }
}
```

---

## Clinical Disclaimer

**NeuroInsight is an AI decision-support tool. It is NOT a diagnostic instrument and does not replace formal clinical evaluation by a qualified healthcare professional (developmental pediatrician, child psychiatrist, or licensed psychologist). All assessments and risk scores must be interpreted within a full clinical context.**

The synthetic dataset used for training does not contain real patient data. Performance on real clinical populations requires additional validation.

---

## References

- Lord, C., et al. (2018). Autism spectrum disorder. *Nature Reviews Disease Primers*.
- Maenner, M.J., et al. (2023). Prevalence and characteristics of autism spectrum disorder. *MMWR*.
- Diagnostic and Statistical Manual of Mental Disorders, 5th Edition (DSM-5).
- Ke, G., et al. (2017). LightGBM: A highly efficient gradient boosting decision tree. *NeurIPS*.
- Lundberg, S.M., & Lee, S.I. (2017). A unified approach to interpreting model predictions. *NeurIPS*.
