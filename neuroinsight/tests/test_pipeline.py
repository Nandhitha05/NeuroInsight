"""
NeuroInsight - Comprehensive Test Suite
Tests covering data generation, preprocessing, feature engineering,
ML models, prediction API, and edge cases.
"""
import os
import sys
import unittest
import warnings
import numpy as np
import pandas as pd
import tempfile

# Ensure project root on path
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

warnings.filterwarnings('ignore', category=FutureWarning)
warnings.filterwarnings('ignore', category=UserWarning)


# ===========================================================================
# Test Data Generation
# ===========================================================================

class TestDataGeneration(unittest.TestCase):
    """Tests for the synthetic dataset generator."""

    @classmethod
    def setUpClass(cls):
        from src.data_generator import generate_asd_dataset
        cls.df_train = generate_asd_dataset(200, random_state=42)
        cls.df_test  = generate_asd_dataset(50,  random_state=99)

    def test_train_shape(self):
        """Training set should have correct number of rows and columns."""
        self.assertEqual(len(self.df_train), 200)
        # Should have at least 47 columns (features + label)
        self.assertGreaterEqual(self.df_train.shape[1], 47)

    def test_test_shape(self):
        self.assertEqual(len(self.df_test), 50)
        self.assertGreaterEqual(self.df_test.shape[1], 47)

    def test_no_missing_values(self):
        """No NaN values should be present in generated data."""
        self.assertEqual(self.df_train.isnull().sum().sum(), 0,
                         "Training data contains NaN values.")
        self.assertEqual(self.df_test.isnull().sum().sum(), 0,
                         "Test data contains NaN values.")

    def test_age_range(self):
        self.assertTrue((self.df_train['age'] >= 2.0).all())
        self.assertTrue((self.df_train['age'] <= 12.0).all())

    def test_gender_binary(self):
        self.assertTrue(self.df_train['gender'].isin([0, 1]).all())

    def test_caretaker_score_range(self):
        care_cols = ['social_interaction_score', 'communication_verbal_score',
                     'repetitive_behavior_score', 'sensory_sensitivity_score']
        for col in care_cols:
            self.assertTrue((self.df_train[col] >= 0).all(), f"{col} has values < 0")
            self.assertTrue((self.df_train[col] <= 4).all(), f"{col} has values > 4")

    def test_iq_range(self):
        self.assertTrue((self.df_train['iq_score'] >= 40).all())
        self.assertTrue((self.df_train['iq_score'] <= 130).all())

    def test_eye_contact_range(self):
        self.assertTrue((self.df_train['eye_contact_percentage'] >= 0).all())
        self.assertTrue((self.df_train['eye_contact_percentage'] <= 1).all())

    def test_label_distribution(self):
        """Label distribution should be roughly 35/35/30."""
        counts = self.df_train['risk_label'].value_counts()
        total  = len(self.df_train)
        for label in [0, 1, 2]:
            pct = counts.get(label, 0) / total
            # Allow ±15% tolerance given small sample
            self.assertGreater(pct, 0.15, f"Class {label} underrepresented: {pct:.2%}")
            self.assertLess(pct, 0.60, f"Class {label} overrepresented: {pct:.2%}")

    def test_derived_features_present(self):
        required = ['caretaker_total_score', 'social_communication_composite',
                    'behavioral_composite', 'cognitive_composite', 'video_social_composite']
        for col in required:
            self.assertIn(col, self.df_train.columns, f"Missing derived column: {col}")

    def test_generate_and_save(self):
        """generate_and_save_datasets should write real CSV files."""
        from src.data_generator import generate_and_save_datasets
        with tempfile.TemporaryDirectory() as tmpdir:
            train_path = os.path.join(tmpdir, 'train.csv')
            test_path  = os.path.join(tmpdir, 'test.csv')
            train_df, test_df = generate_and_save_datasets(
                train_path=train_path, test_path=test_path,
                n_train=100, n_test=30
            )
            self.assertTrue(os.path.exists(train_path))
            self.assertTrue(os.path.exists(test_path))
            loaded_train = pd.read_csv(train_path)
            self.assertEqual(len(loaded_train), 100)


# ===========================================================================
# Test Preprocessor
# ===========================================================================

class TestPreprocessor(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from src.data_generator import generate_asd_dataset
        from src.preprocessor import ASDPreprocessor
        cls.df = generate_asd_dataset(300, random_state=0)
        cls.preprocessor = ASDPreprocessor()

    def test_fit_transform_no_error(self):
        proc = self.preprocessor.fit_transform(self.df.copy())
        self.assertIsInstance(proc, pd.DataFrame)

    def test_scaled_numeric_range(self):
        from src.preprocessor import NUMERIC_FEATURES
        proc = self.preprocessor.transform(self.df.copy())
        for col in NUMERIC_FEATURES:
            if col in proc.columns and col != 'risk_label':
                self.assertGreaterEqual(proc[col].min(), -0.01,
                    f"{col} scaled below 0: {proc[col].min():.4f}")
                self.assertLessEqual(proc[col].max(), 1.01,
                    f"{col} scaled above 1: {proc[col].max():.4f}")

    def test_imputation_fills_nan(self):
        from src.preprocessor import ASDPreprocessor
        df_missing = self.df.copy()
        # Introduce NaN
        df_missing.loc[0, 'iq_score']   = np.nan
        df_missing.loc[1, 'age']        = np.nan
        df_missing.loc[2, 'mood_state'] = np.nan

        pp = ASDPreprocessor()
        proc = pp.fit_transform(df_missing)
        self.assertEqual(proc.isnull().sum().sum(), 0, "NaN values remain after imputation.")

    def test_save_and_load(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, 'preprocessor.joblib')
            self.preprocessor.save(path)
            self.assertTrue(os.path.exists(path))

            from src.preprocessor import ASDPreprocessor
            loaded = ASDPreprocessor.load(path)
            self.assertTrue(loaded.fitted_)

    def test_fit_required_before_transform(self):
        from src.preprocessor import ASDPreprocessor
        pp = ASDPreprocessor()
        with self.assertRaises(RuntimeError):
            pp.transform(self.df)

    def test_ordinal_features_integer(self):
        from src.preprocessor import ORDINAL_FEATURES
        proc = self.preprocessor.transform(self.df.copy())
        for col in ORDINAL_FEATURES:
            if col in proc.columns:
                self.assertTrue(pd.api.types.is_integer_dtype(proc[col]),
                    f"{col} should be integer after transform.")


# ===========================================================================
# Test Feature Engineering
# ===========================================================================

class TestFeatureEngineering(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from src.data_generator import generate_asd_dataset
        from src.feature_engineering import ASDFeatureEngineer
        cls.df = generate_asd_dataset(200, random_state=7)
        cls.eng = ASDFeatureEngineer()

    def test_compute_composite_scores(self):
        enriched = self.eng.compute_composite_scores(self.df.copy())
        for col in ['caretaker_total_score', 'social_communication_composite',
                    'behavioral_composite', 'cognitive_composite', 'video_social_composite']:
            self.assertIn(col, enriched.columns, f"Missing composite: {col}")

    def test_caretaker_total_range(self):
        enriched = self.eng.compute_composite_scores(self.df.copy())
        self.assertTrue((enriched['caretaker_total_score'] >= 0).all())
        self.assertTrue((enriched['caretaker_total_score'] <= 60).all())

    def test_cognitive_composite_range(self):
        enriched = self.eng.compute_composite_scores(self.df.copy())
        self.assertTrue((enriched['cognitive_composite'] >= 0).all())
        self.assertTrue((enriched['cognitive_composite'] <= 1).all())

    def test_behavioral_aggregates(self):
        enriched = self.eng.extract_behavioral_aggregates(self.df.copy())
        for col in ['stimming_composite', 'social_deficit_index', 'sensory_behavioral_index']:
            self.assertIn(col, enriched.columns)
            self.assertFalse(enriched[col].isnull().any(), f"{col} has NaN values.")

    def test_normalize_cognitive_metrics(self):
        enriched = self.eng.normalize_cognitive_metrics(self.df.copy())
        if 'processing_speed_norm' in enriched.columns:
            self.assertTrue((enriched['processing_speed_norm'] >= 0).all())
            self.assertTrue((enriched['processing_speed_norm'] <= 1).all())

    def test_engineer_all_no_crash(self):
        enriched = self.eng.engineer_all(self.df.copy())
        self.assertGreater(enriched.shape[1], self.df.shape[1])

    def test_no_new_nan_values(self):
        enriched = self.eng.engineer_all(self.df.copy())
        added_cols = [c for c in enriched.columns if c not in self.df.columns]
        for col in added_cols:
            self.assertFalse(enriched[col].isnull().any(), f"New NaN in engineered col: {col}")


# ===========================================================================
# Test Module Processing
# ===========================================================================

class TestModuleProcessing(unittest.TestCase):

    def _valid_screening_data(self):
        return {
            'age': 4.5, 'gender': 0, 'family_history_asd': 1,
            'premature_birth': 0, 'birth_complications': 0,
            'developmental_delay_history': 1,
        }

    def _valid_caretaker_data(self):
        return {k: 2 for k in [
            'social_interaction_score', 'communication_verbal_score',
            'communication_nonverbal_score', 'repetitive_behavior_score',
            'sensory_sensitivity_score', 'play_skills_score',
            'emotional_regulation_score', 'routine_rigidity_score',
            'peer_relationship_score', 'attention_focus_score',
            'language_delay_score', 'motor_skills_score', 'self_care_score',
            'anxiety_level_score', 'adaptive_behavior_score',
        ]}

    def test_initial_screening_valid(self):
        from src.modules.initial_screening import InitialScreeningModule
        mod = InitialScreeningModule()
        result = mod.process(self._valid_screening_data())
        self.assertTrue(result['success'])
        self.assertIn('risk_score', result)
        self.assertGreaterEqual(result['risk_score'], 0)
        self.assertLessEqual(result['risk_score'], 1.0)

    def test_initial_screening_invalid_age(self):
        from src.modules.initial_screening import InitialScreeningModule
        mod = InitialScreeningModule()
        data = self._valid_screening_data()
        data['age'] = 15  # Out of range
        result = mod.process(data)
        self.assertFalse(result['success'])
        self.assertIn('errors', result)

    def test_caretaker_valid(self):
        from src.modules.caretaker_assessment import CaretakerAssessmentModule
        mod = CaretakerAssessmentModule()
        result = mod.process(self._valid_caretaker_data())
        self.assertTrue(result['success'])
        self.assertEqual(result['total_score'], 30)  # 2 * 15
        self.assertIn('subscale_scores', result)

    def test_caretaker_invalid_score(self):
        from src.modules.caretaker_assessment import CaretakerAssessmentModule
        mod = CaretakerAssessmentModule()
        data = self._valid_caretaker_data()
        data['social_interaction_score'] = 5  # Out of range
        result = mod.process(data)
        self.assertFalse(result['success'])

    def test_cognitive_assessment_valid(self):
        from src.modules.cognitive_assessment import CognitiveAssessmentModule
        mod = CognitiveAssessmentModule()
        data = {
            'iq_score': 85, 'processing_speed_ms': 500,
            'attention_task_accuracy': 0.70, 'working_memory_score': 60,
            'executive_function_score': 55, 'pattern_recognition_accuracy': 0.65,
            'imitation_task_score': 58, 'joint_attention_score': 50,
            'theory_of_mind_score': 48, 'mood_state': 1,
        }
        result = mod.process(data)
        self.assertTrue(result['success'])
        self.assertIn('cognitive_composite', result)

    def test_behavioral_observation_valid(self):
        from src.modules.behavioral_observation import BehavioralObservationModule
        mod = BehavioralObservationModule()
        data = {
            'gaze_duration_social_ms': 1500, 'gaze_aversion_count': 8,
            'eye_contact_percentage': 0.45, 'joint_attention_episodes': 6,
            'pointing_response_accuracy': 0.60, 'imitation_response_rate': 0.55,
            'facial_expression_recognition': 0.50, 'social_smile_frequency': 2.5,
            'self_stimulatory_behavior_count': 5, 'hand_flapping_detected': 0,
            'body_rocking_detected': 0, 'unusual_posture_detected': 0,
        }
        result = mod.process(data)
        self.assertTrue(result['success'])
        self.assertIn('social_engagement_score', result)


# ===========================================================================
# Test ML Models (lightweight — no actual training)
# ===========================================================================

class TestMLModels(unittest.TestCase):
    """Tests that verify model building and inference interfaces."""

    @classmethod
    def setUpClass(cls):
        from ml.train_models import build_models
        from src.data_generator import generate_asd_dataset
        from src.preprocessor import ASDPreprocessor
        from src.feature_engineering import ASDFeatureEngineer
        from ml.train_models import prepare_features, BASE_FEATURE_COLS

        cls.df = generate_asd_dataset(400, random_state=42)
        cls.engineer = ASDFeatureEngineer()
        cls.preprocessor = ASDPreprocessor()

        cls.X, cls.y, cls.feature_cols = prepare_features(
            cls.df, preprocessor=cls.preprocessor, engineer=cls.engineer, fit=True
        )

        # Quick train just Logistic Regression for tests
        from sklearn.linear_model import LogisticRegression
        cls.model = LogisticRegression(max_iter=500, random_state=42)
        cls.model.fit(cls.X, cls.y)

    def test_feature_matrix_shape(self):
        self.assertEqual(len(self.X), 400)
        self.assertGreater(self.X.shape[1], 40)

    def test_prediction_shape(self):
        y_pred = self.model.predict(self.X)
        self.assertEqual(len(y_pred), 400)

    def test_prediction_classes(self):
        y_pred = self.model.predict(self.X)
        self.assertTrue(np.all(np.isin(y_pred, [0, 1, 2])))

    def test_predict_proba_shape(self):
        proba = self.model.predict_proba(self.X)
        self.assertEqual(proba.shape, (400, 3))

    def test_proba_sums_to_one(self):
        proba = self.model.predict_proba(self.X)
        sums  = proba.sum(axis=1)
        np.testing.assert_allclose(sums, 1.0, atol=1e-5)

    def test_build_models_returns_dict(self):
        from ml.train_models import build_models
        models = build_models()
        self.assertIsInstance(models, dict)
        self.assertIn('Logistic Regression', models)
        self.assertIn('Random Forest', models)


# ===========================================================================
# Test Prediction API (ASDPredictor)
# ===========================================================================

class TestPredictionAPI(unittest.TestCase):
    """Tests for ASDPredictor without requiring trained models on disk."""

    @classmethod
    def setUpClass(cls):
        from src.data_generator import generate_asd_dataset
        from src.preprocessor import ASDPreprocessor
        from src.feature_engineering import ASDFeatureEngineer
        from ml.train_models import prepare_features
        from ml.predict import ASDPredictor
        from sklearn.linear_model import LogisticRegression
        import tempfile, joblib

        df = generate_asd_dataset(400, random_state=42)
        engineer = ASDFeatureEngineer()
        preprocessor = ASDPreprocessor()
        X, y, feature_cols = prepare_features(df, preprocessor=preprocessor,
                                              engineer=engineer, fit=True)

        model = LogisticRegression(max_iter=500, random_state=42)
        model.fit(X, y)

        # Save to temp dir
        cls.tmp = tempfile.mkdtemp()
        preprocessor.save(os.path.join(cls.tmp, 'preprocessor.joblib'))
        joblib.dump(feature_cols, os.path.join(cls.tmp, 'feature_cols.joblib'))
        joblib.dump(model, os.path.join(cls.tmp, 'logistic_regression.joblib'))

        cls.predictor = ASDPredictor(models_dir=cls.tmp)
        cls.predictor.load_models()

        cls.sample_features = df.drop(columns=['risk_label']).iloc[0].to_dict()

    def test_predictor_loaded(self):
        self.assertTrue(self.predictor.is_loaded())

    def test_predict_single_returns_dict(self):
        result = self.predictor.predict_single(self.sample_features, include_shap=False)
        self.assertIsInstance(result, dict)

    def test_predict_single_has_required_keys(self):
        result = self.predictor.predict_single(self.sample_features, include_shap=False)
        for key in ['risk_class', 'risk_label', 'probability', 'confidence',
                    'all_class_probabilities', 'recommendation']:
            self.assertIn(key, result, f"Missing key: {key}")

    def test_predict_single_class_valid(self):
        result = self.predictor.predict_single(self.sample_features, include_shap=False)
        self.assertIn(result['risk_class'], [0, 1, 2])

    def test_predict_single_label_valid(self):
        result = self.predictor.predict_single(self.sample_features, include_shap=False)
        self.assertIn(result['risk_label'], ['Low Risk', 'Moderate Risk', 'High Risk'])

    def test_predict_single_probability_range(self):
        result = self.predictor.predict_single(self.sample_features, include_shap=False)
        self.assertGreaterEqual(result['probability'], 0.0)
        self.assertLessEqual(result['probability'], 1.0)

    def test_predict_batch_returns_dataframe(self):
        from src.data_generator import generate_asd_dataset
        df_batch = generate_asd_dataset(10, random_state=5).drop(columns=['risk_label'])
        result = self.predictor.predict_batch(df_batch)
        self.assertIsInstance(result, pd.DataFrame)
        self.assertIn('risk_class', result.columns)
        self.assertEqual(len(result), 10)

    def test_predict_batch_classes_valid(self):
        from src.data_generator import generate_asd_dataset
        df_batch = generate_asd_dataset(20, random_state=8).drop(columns=['risk_label'])
        result = self.predictor.predict_batch(df_batch)
        self.assertTrue(result['risk_class'].isin([0, 1, 2]).all())


# ===========================================================================
# Test Edge Cases
# ===========================================================================

class TestEdgeCases(unittest.TestCase):
    """Tests for unusual inputs, extreme values, and boundary conditions."""

    @classmethod
    def setUpClass(cls):
        from src.data_generator import generate_asd_dataset
        from src.preprocessor import ASDPreprocessor
        from src.feature_engineering import ASDFeatureEngineer
        from ml.train_models import prepare_features
        from sklearn.linear_model import LogisticRegression
        from ml.predict import ASDPredictor
        import tempfile, joblib

        df = generate_asd_dataset(300, random_state=0)
        engineer = ASDFeatureEngineer()
        preprocessor = ASDPreprocessor()
        X, y, feature_cols = prepare_features(df, preprocessor=preprocessor,
                                              engineer=engineer, fit=True)

        model = LogisticRegression(max_iter=500, random_state=0)
        model.fit(X, y)

        cls.tmp = tempfile.mkdtemp()
        preprocessor.save(os.path.join(cls.tmp, 'preprocessor.joblib'))
        joblib.dump(feature_cols, os.path.join(cls.tmp, 'feature_cols.joblib'))
        joblib.dump(model, os.path.join(cls.tmp, 'logistic_regression.joblib'))

        cls.predictor = ASDPredictor(models_dir=cls.tmp)
        cls.predictor.load_models()
        cls.feature_cols = feature_cols

    def _make_features(self, overrides=None):
        """Create a default valid feature dict."""
        defaults = {
            'age': 5.0, 'gender': 0, 'family_history_asd': 0,
            'premature_birth': 0, 'birth_complications': 0,
            'developmental_delay_history': 0,
            'social_interaction_score': 2, 'communication_verbal_score': 2,
            'communication_nonverbal_score': 2, 'repetitive_behavior_score': 2,
            'sensory_sensitivity_score': 2, 'play_skills_score': 2,
            'emotional_regulation_score': 2, 'routine_rigidity_score': 2,
            'peer_relationship_score': 2, 'attention_focus_score': 2,
            'language_delay_score': 2, 'motor_skills_score': 2,
            'self_care_score': 2, 'anxiety_level_score': 2,
            'adaptive_behavior_score': 2,
            'iq_score': 85, 'processing_speed_ms': 500,
            'attention_task_accuracy': 0.70, 'working_memory_score': 60,
            'executive_function_score': 55, 'pattern_recognition_accuracy': 0.65,
            'imitation_task_score': 58, 'joint_attention_score': 50,
            'theory_of_mind_score': 48, 'mood_state': 1,
            'gaze_duration_social_ms': 1500, 'gaze_aversion_count': 8,
            'eye_contact_percentage': 0.45, 'joint_attention_episodes': 6,
            'pointing_response_accuracy': 0.60, 'imitation_response_rate': 0.55,
            'facial_expression_recognition': 0.50, 'social_smile_frequency': 2.5,
            'self_stimulatory_behavior_count': 5, 'hand_flapping_detected': 0,
            'body_rocking_detected': 0, 'unusual_posture_detected': 0,
        }
        if overrides:
            defaults.update(overrides)
        return defaults

    def test_low_risk_profile(self):
        """Clear low-risk profile should predict class 0 or 1."""
        features = self._make_features({
            'iq_score': 115, 'eye_contact_percentage': 0.9,
            'social_interaction_score': 0, 'communication_verbal_score': 0,
            'developmental_delay_history': 0, 'family_history_asd': 0,
        })
        result = self.predictor.predict_single(features, include_shap=False)
        self.assertIn(result['risk_class'], [0, 1],
                      f"Expected low risk, got {result['risk_label']}")

    def test_high_risk_profile(self):
        """Clear high-risk profile should predict class 1 or 2."""
        features = self._make_features({
            'iq_score': 55, 'eye_contact_percentage': 0.10,
            'social_interaction_score': 4, 'communication_verbal_score': 4,
            'repetitive_behavior_score': 4, 'developmental_delay_history': 1,
            'family_history_asd': 1, 'hand_flapping_detected': 1,
            'body_rocking_detected': 1, 'joint_attention_episodes': 1,
        })
        result = self.predictor.predict_single(features, include_shap=False)
        self.assertIn(result['risk_class'], [1, 2],
                      f"Expected high risk, got {result['risk_label']}")

    def test_missing_optional_features(self):
        """Missing optional features should not crash prediction."""
        features = {
            'age': 5.0, 'gender': 0, 'iq_score': 85,
            'eye_contact_percentage': 0.5,
        }
        try:
            result = self.predictor.predict_single(features, include_shap=False)
            self.assertIn(result['risk_class'], [0, 1, 2])
        except Exception as e:
            self.fail(f"Missing optional features caused crash: {e}")

    def test_extreme_iq_values(self):
        """Extreme IQ values at boundaries should not crash."""
        for iq in [40, 130]:
            features = self._make_features({'iq_score': iq})
            result = self.predictor.predict_single(features, include_shap=False)
            self.assertIn(result['risk_class'], [0, 1, 2])

    def test_all_zero_caretaker_scores(self):
        """All-zero caretaker scores (minimal concern) should work."""
        overrides = {k: 0 for k in [
            'social_interaction_score', 'communication_verbal_score',
            'communication_nonverbal_score', 'repetitive_behavior_score',
            'sensory_sensitivity_score', 'play_skills_score',
            'emotional_regulation_score', 'routine_rigidity_score',
            'peer_relationship_score', 'attention_focus_score',
            'language_delay_score', 'motor_skills_score', 'self_care_score',
            'anxiety_level_score', 'adaptive_behavior_score',
        ]}
        features = self._make_features(overrides)
        result = self.predictor.predict_single(features, include_shap=False)
        self.assertIn(result['risk_class'], [0, 1, 2])

    def test_all_max_caretaker_scores(self):
        """All-max caretaker scores (severe concern) should work."""
        overrides = {k: 4 for k in [
            'social_interaction_score', 'communication_verbal_score',
            'communication_nonverbal_score', 'repetitive_behavior_score',
            'sensory_sensitivity_score', 'play_skills_score',
            'emotional_regulation_score', 'routine_rigidity_score',
            'peer_relationship_score', 'attention_focus_score',
            'language_delay_score', 'motor_skills_score', 'self_care_score',
            'anxiety_level_score', 'adaptive_behavior_score',
        ]}
        features = self._make_features(overrides)
        result = self.predictor.predict_single(features, include_shap=False)
        self.assertIn(result['risk_class'], [0, 1, 2])

    def test_recommendation_present(self):
        """Each prediction should include a recommendation string."""
        features = self._make_features()
        result = self.predictor.predict_single(features, include_shap=False)
        self.assertIsInstance(result['recommendation'], str)
        self.assertGreater(len(result['recommendation']), 20)

    def test_evaluate_model_edge_cases(self):
        """Evaluate model edge case: single-class test set."""
        from ml.evaluate import evaluate_model
        from sklearn.linear_model import LogisticRegression
        from src.data_generator import generate_asd_dataset
        from src.preprocessor import ASDPreprocessor
        from src.feature_engineering import ASDFeatureEngineer
        from ml.train_models import prepare_features

        df = generate_asd_dataset(200, random_state=3)
        pp = ASDPreprocessor()
        eng = ASDFeatureEngineer()
        X, y, _ = prepare_features(df, preprocessor=pp, engineer=eng, fit=True)

        model = LogisticRegression(max_iter=300, random_state=0)
        model.fit(X, y)

        # Normal evaluation
        metrics = evaluate_model(model, X, y, model_name='Test LR')
        self.assertIn('accuracy', metrics)
        self.assertGreaterEqual(metrics['accuracy'], 0.0)

        # All same class
        y_single = np.zeros(50, dtype=int)
        X_sub    = X[:50]
        metrics_single = evaluate_model(model, X_sub, y_single, model_name='Single Class')
        self.assertIn('accuracy', metrics_single)


# ===========================================================================
# Test Report Generator
# ===========================================================================

class TestReportGenerator(unittest.TestCase):

    def setUp(self):
        from backend.utils.report_generator import DiagnosticReportGenerator
        self.gen = DiagnosticReportGenerator()
        self.patient_data = {
            'age': 4.5, 'gender': 0, 'iq_score': 72,
            'eye_contact_percentage': 0.20, 'family_history_asd': 1,
            'developmental_delay_history': 1,
            'hand_flapping_detected': 1, 'body_rocking_detected': 1,
            'caretaker_total_score': 42,
            'theory_of_mind_score': 35, 'mood_state': 1,
        }
        self.predictions = {
            'risk_class': 2, 'risk_label': 'High Risk',
            'probability': 0.85, 'confidence': 0.85,
            'all_class_probabilities': {'Low Risk': 0.05, 'Moderate Risk': 0.10, 'High Risk': 0.85},
            'recommendation': 'Urgent referral.',
            'primary_model': 'LightGBM',
        }

    def test_generate_report_structure(self):
        report = self.gen.generate_report(
            patient_data=self.patient_data,
            patient_info={'name': 'Test Child'},
            predictions=self.predictions,
            shap_values={},
        )
        for key in ['report_metadata', 'patient_info', 'risk_summary',
                    'module_scores', 'clinical_notes', 'recommendations']:
            self.assertIn(key, report)

    def test_format_risk_level(self):
        fmt = self.gen.format_risk_level(0.85, risk_class=2)
        self.assertEqual(fmt['risk_label'], 'High Risk')
        self.assertIn('URGENT', fmt['urgency'])

    def test_clinical_notes_non_empty(self):
        notes = self.gen.generate_clinical_notes(self.patient_data, risk=2)
        self.assertIsInstance(notes, list)
        self.assertGreater(len(notes), 0)

    def test_module_scores_keys(self):
        report = self.gen.generate_report(
            patient_data=self.patient_data, patient_info={},
            predictions=self.predictions, shap_values={},
        )
        module_keys = report['module_scores'].keys()
        self.assertGreater(len(list(module_keys)), 0)


# ===========================================================================
# Entry point
# ===========================================================================

if __name__ == '__main__':
    unittest.main(verbosity=2)
