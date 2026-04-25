"""
NeuroInsight - Feature Engineering for ASD Assessment
Computes composite scores, aggregates, and normalized metrics.
"""
import numpy as np
import pandas as pd
from typing import List


class ASDFeatureEngineer:
    """
    Feature engineering pipeline for ASD assessment data.

    Responsibilities:
    - Compute composite/derived features from raw module data
    - Aggregate behavioral sub-scores
    - Normalize cognitive timing metrics
    - Return an enriched DataFrame with all 47+ features
    """

    # -----------------------------------------------------------------------
    # Feature group definitions
    # -----------------------------------------------------------------------
    SOCIAL_COMM_COLS = [
        'social_interaction_score', 'communication_verbal_score',
        'communication_nonverbal_score', 'peer_relationship_score',
        'language_delay_score',
    ]
    BEHAVIORAL_COLS = [
        'repetitive_behavior_score', 'routine_rigidity_score',
        'anxiety_level_score', 'emotional_regulation_score',
    ]
    CARETAKER_ALL_COLS = [
        'social_interaction_score', 'communication_verbal_score',
        'communication_nonverbal_score', 'repetitive_behavior_score',
        'sensory_sensitivity_score', 'play_skills_score',
        'emotional_regulation_score', 'routine_rigidity_score',
        'peer_relationship_score', 'attention_focus_score',
        'language_delay_score', 'motor_skills_score', 'self_care_score',
        'anxiety_level_score', 'adaptive_behavior_score',
    ]
    VIDEO_SOCIAL_COLS = [
        'eye_contact_percentage', 'pointing_response_accuracy',
        'imitation_response_rate', 'facial_expression_recognition',
    ]
    COGNITIVE_COLS = [
        'iq_score', 'attention_task_accuracy', 'working_memory_score',
        'executive_function_score', 'pattern_recognition_accuracy',
        'imitation_task_score', 'joint_attention_score', 'theory_of_mind_score',
    ]

    # -----------------------------------------------------------------------
    # Core public methods
    # -----------------------------------------------------------------------

    def compute_composite_scores(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Compute all composite/derived features.

        Adds the following columns (if not already present):
        - caretaker_total_score
        - social_communication_composite
        - behavioral_composite
        - cognitive_composite
        - video_social_composite

        Parameters
        ----------
        df : pd.DataFrame
            Raw or partially engineered feature DataFrame.

        Returns
        -------
        pd.DataFrame
            Enriched DataFrame.
        """
        df = df.copy()

        # Caretaker total score
        care_present = [c for c in self.CARETAKER_ALL_COLS if c in df.columns]
        if care_present:
            df['caretaker_total_score'] = df[care_present].sum(axis=1).astype(float)

        # Social-communication composite (mean of relevant caretaker subscores)
        sc_present = [c for c in self.SOCIAL_COMM_COLS if c in df.columns]
        if sc_present:
            df['social_communication_composite'] = df[sc_present].mean(axis=1).round(4)

        # Behavioral composite
        beh_present = [c for c in self.BEHAVIORAL_COLS if c in df.columns]
        beh_bin = ['hand_flapping_detected', 'body_rocking_detected']
        beh_all_present = [c for c in beh_present + beh_bin if c in df.columns]
        if beh_all_present:
            df['behavioral_composite'] = df[beh_all_present].mean(axis=1).round(4)

        # Cognitive composite (normalised IQ as anchor)
        if 'iq_score' in df.columns:
            df['cognitive_composite'] = ((df['iq_score'] - 40) / 90.0).clip(0.0, 1.0).round(4)

        # Video social composite
        vs_present = [c for c in self.VIDEO_SOCIAL_COLS if c in df.columns]
        if 'social_smile_frequency' in df.columns:
            df['_smile_norm'] = (df['social_smile_frequency'] / 10.0).clip(0, 1)
            vs_present_ext = vs_present + ['_smile_norm']
        else:
            vs_present_ext = vs_present
        if vs_present_ext:
            df['video_social_composite'] = df[vs_present_ext].mean(axis=1).round(4)
            if '_smile_norm' in df.columns:
                df.drop(columns=['_smile_norm'], inplace=True)

        return df

    def extract_behavioral_aggregates(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Aggregate behavioral sub-scores into additional summary features.

        Adds:
        - stimming_composite: normalised sum of self-stimulatory behaviors
        - social_deficit_index: inverse of social/communication performance
        - sensory_behavioral_index: combined sensory + behavioral burden

        Parameters
        ----------
        df : pd.DataFrame

        Returns
        -------
        pd.DataFrame
        """
        df = df.copy()

        # Stimming composite: hand flapping + body rocking + unusual posture +
        # self_stimulatory_behavior_count (normalised to 25)
        stim_parts = []
        if 'hand_flapping_detected' in df.columns:
            stim_parts.append(df['hand_flapping_detected'].astype(float))
        if 'body_rocking_detected' in df.columns:
            stim_parts.append(df['body_rocking_detected'].astype(float))
        if 'unusual_posture_detected' in df.columns:
            stim_parts.append(df['unusual_posture_detected'].astype(float))
        if 'self_stimulatory_behavior_count' in df.columns:
            stim_parts.append((df['self_stimulatory_behavior_count'] / 25.0).clip(0, 1))
        if stim_parts:
            df['stimming_composite'] = pd.concat(stim_parts, axis=1).mean(axis=1).round(4)

        # Social deficit index: 1 - mean(eye_contact, social_smile_norm, joint_attention_norm)
        sdi_parts = []
        if 'eye_contact_percentage' in df.columns:
            sdi_parts.append(df['eye_contact_percentage'])
        if 'social_smile_frequency' in df.columns:
            sdi_parts.append((df['social_smile_frequency'] / 10.0).clip(0, 1))
        if 'joint_attention_score' in df.columns:
            sdi_parts.append((df['joint_attention_score'] / 100.0).clip(0, 1))
        if sdi_parts:
            df['social_deficit_index'] = (1.0 - pd.concat(sdi_parts, axis=1).mean(axis=1)).round(4)

        # Sensory + behavioral burden
        sb_parts = []
        if 'sensory_sensitivity_score' in df.columns:
            sb_parts.append(df['sensory_sensitivity_score'] / 4.0)
        if 'behavioral_composite' in df.columns:
            sb_parts.append(df['behavioral_composite'] / 4.0)
        elif self.BEHAVIORAL_COLS and all(c in df.columns for c in self.BEHAVIORAL_COLS):
            sb_parts.append(df[self.BEHAVIORAL_COLS].mean(axis=1) / 4.0)
        if sb_parts:
            df['sensory_behavioral_index'] = pd.concat(sb_parts, axis=1).mean(axis=1).round(4)

        return df

    def normalize_cognitive_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normalize cognitive timing and score metrics to a common 0-1 scale.

        - processing_speed_norm: inverted and normalised (faster = higher score)
        - cognitive_battery_mean: mean of all normalised cognitive subscores

        Parameters
        ----------
        df : pd.DataFrame

        Returns
        -------
        pd.DataFrame
        """
        df = df.copy()

        # Processing speed: lower ms = better; invert and normalise to 0-1
        if 'processing_speed_ms' in df.columns:
            ps = df['processing_speed_ms'].clip(200, 1500)
            df['processing_speed_norm'] = 1.0 - (ps - 200) / 1300.0
            df['processing_speed_norm'] = df['processing_speed_norm'].clip(0, 1).round(4)

        # Build normalised cognitive battery
        cog_norm_parts = {}
        norm_map = {
            'iq_score':                     (40,  130),
            'attention_task_accuracy':      (0,   1),
            'working_memory_score':         (0,   100),
            'executive_function_score':     (0,   100),
            'pattern_recognition_accuracy': (0,   1),
            'imitation_task_score':         (0,   100),
            'joint_attention_score':        (0,   100),
            'theory_of_mind_score':         (0,   100),
        }
        for col, (lo, hi) in norm_map.items():
            if col in df.columns:
                normed = (df[col] - lo) / (hi - lo)
                cog_norm_parts[col + '_norm'] = normed.clip(0, 1)

        if 'processing_speed_norm' in df.columns:
            cog_norm_parts['processing_speed_norm'] = df['processing_speed_norm']

        if cog_norm_parts:
            df['cognitive_battery_mean'] = pd.DataFrame(cog_norm_parts).mean(axis=1).round(4)

        return df

    def engineer_all(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Apply all feature engineering steps in sequence.

        Parameters
        ----------
        df : pd.DataFrame
            Raw input DataFrame.

        Returns
        -------
        pd.DataFrame
            Fully enriched DataFrame.
        """
        df = self.compute_composite_scores(df)
        df = self.extract_behavioral_aggregates(df)
        df = self.normalize_cognitive_metrics(df)
        return df

    def get_feature_names_out(self, input_features: List[str]) -> List[str]:
        """Return all feature names after engineering (for pipeline compatibility)."""
        engineered = [
            'caretaker_total_score', 'social_communication_composite',
            'behavioral_composite', 'cognitive_composite', 'video_social_composite',
            'stimming_composite', 'social_deficit_index', 'sensory_behavioral_index',
            'processing_speed_norm', 'cognitive_battery_mean',
        ]
        existing = list(input_features)
        for feat in engineered:
            if feat not in existing:
                existing.append(feat)
        return existing
