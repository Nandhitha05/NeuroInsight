"""
NeuroInsight - Module 4: Behavioral Video Observation
Processes 12 features extracted from video-based behavioral observation.
"""
from typing import Dict, Any, List
import numpy as np


BEHAVIORAL_FEATURES = [
    ('gaze_duration_social_ms',        200.0,  5000.0, 'float', 'Time spent looking at faces/eyes (ms)'),
    ('gaze_aversion_count',            0,      30,     'int',   'Number of gaze aversions during session'),
    ('eye_contact_percentage',         0.0,    1.0,    'float', 'Proportion of time maintaining eye contact'),
    ('joint_attention_episodes',       0,      25,     'int',   'Number of joint attention episodes observed'),
    ('pointing_response_accuracy',     0.0,    1.0,    'float', 'Accuracy in responding to pointing gestures'),
    ('imitation_response_rate',        0.0,    1.0,    'float', 'Rate of successful imitation responses'),
    ('facial_expression_recognition',  0.0,    1.0,    'float', 'Facial emotion recognition accuracy'),
    ('social_smile_frequency',         0.0,    10.0,   'float', 'Social smiles per minute'),
    ('self_stimulatory_behavior_count',0,      25,     'int',   'Count of self-stimulatory behaviors observed'),
    ('hand_flapping_detected',         0,      1,      'int',   'Whether hand flapping was observed (0/1)'),
    ('body_rocking_detected',          0,      1,      'int',   'Whether body rocking was observed (0/1)'),
    ('unusual_posture_detected',       0,      1,      'int',   'Whether unusual posture was observed (0/1)'),
]

FEATURE_KEYS = [f[0] for f in BEHAVIORAL_FEATURES]

# Features where higher = better (social engagement)
POSITIVE_FEATURES = [
    'gaze_duration_social_ms', 'eye_contact_percentage',
    'joint_attention_episodes', 'pointing_response_accuracy',
    'imitation_response_rate', 'facial_expression_recognition',
    'social_smile_frequency',
]

# Features where higher = worse (concerning behaviors)
NEGATIVE_FEATURES = [
    'gaze_aversion_count', 'self_stimulatory_behavior_count',
    'hand_flapping_detected', 'body_rocking_detected',
    'unusual_posture_detected',
]


class BehavioralObservationModule:
    """
    Validates and scores behavioral video observation features.
    """

    def validate(self, data: Dict[str, Any]) -> Dict[str, Any]:
        errors = []
        for key, lo, hi, dtype, desc in BEHAVIORAL_FEATURES:
            val = data.get(key)
            if val is None:
                errors.append(f"'{key}' is required ({desc}).")
                continue
            try:
                cast_val = float(val) if dtype == 'float' else int(val)
                if not (lo <= cast_val <= hi):
                    errors.append(f"'{key}' must be between {lo} and {hi} (got {cast_val}).")
            except (ValueError, TypeError):
                errors.append(f"'{key}' must be numeric.")
        return {'valid': len(errors) == 0, 'errors': errors}

    def normalise_features(self, data: Dict[str, Any]) -> Dict[str, float]:
        """Normalise all behavioral features to 0-1 range."""
        norms = {}
        bounds = {f[0]: (f[1], f[2]) for f in BEHAVIORAL_FEATURES}
        for key, (lo, hi) in bounds.items():
            val = float(data.get(key, (lo + hi) / 2))
            rng = hi - lo
            norms[key] = round((val - lo) / rng, 4) if rng != 0 else 0.0
        return norms

    def compute_social_engagement_score(self, data: Dict[str, Any]) -> float:
        """
        Composite social engagement score (0-1, higher = more engaged).
        Averages normalised positive features; inverts normalised negative features.
        """
        norms = self.normalise_features(data)

        pos_scores = [norms[k] for k in POSITIVE_FEATURES if k in norms]
        neg_scores = [1.0 - norms[k] for k in NEGATIVE_FEATURES if k in norms]

        all_scores = pos_scores + neg_scores
        return round(np.mean(all_scores), 4) if all_scores else 0.5

    def detect_concerning_behaviors(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify behavioral red flags based on clinical thresholds."""
        flags = []

        ec = float(data.get('eye_contact_percentage', 0.5))
        if ec < 0.25:
            flags.append({
                'feature': 'eye_contact_percentage',
                'value': ec,
                'concern': 'Very low eye contact (<25%) — strong ASD indicator.',
                'severity': 'High',
            })
        elif ec < 0.45:
            flags.append({
                'feature': 'eye_contact_percentage',
                'value': ec,
                'concern': 'Reduced eye contact (<45%) — warrants monitoring.',
                'severity': 'Moderate',
            })

        ja_eps = int(data.get('joint_attention_episodes', 5))
        if ja_eps <= 2:
            flags.append({
                'feature': 'joint_attention_episodes',
                'value': ja_eps,
                'concern': 'Very few joint attention episodes — core ASD marker.',
                'severity': 'High',
            })

        hf = int(data.get('hand_flapping_detected', 0))
        br = int(data.get('body_rocking_detected', 0))
        ssb = int(data.get('self_stimulatory_behavior_count', 0))
        if hf + br >= 2 or ssb >= 8:
            flags.append({
                'feature': 'repetitive_motor_behaviors',
                'value': {'hand_flapping': hf, 'body_rocking': br, 'ssb_count': ssb},
                'concern': 'Multiple repetitive motor behaviors detected.',
                'severity': 'High',
            })

        fer = float(data.get('facial_expression_recognition', 0.5))
        if fer < 0.40:
            flags.append({
                'feature': 'facial_expression_recognition',
                'value': fer,
                'concern': 'Poor facial expression recognition — social-emotional deficit.',
                'severity': 'Moderate',
            })

        return flags

    def compute_video_social_composite(self, data: Dict[str, Any]) -> float:
        """Compute the video_social_composite feature used by the ML model."""
        social_features = {
            'eye_contact_percentage':       (0.0, 1.0),
            'pointing_response_accuracy':   (0.0, 1.0),
            'imitation_response_rate':      (0.0, 1.0),
            'facial_expression_recognition':(0.0, 1.0),
            'social_smile_frequency':       (0.0, 10.0),
        }
        scores = []
        for feat, (lo, hi) in social_features.items():
            val = float(data.get(feat, (lo + hi) / 2))
            norm = (val - lo) / (hi - lo) if hi != lo else 0.5
            scores.append(norm)
        return round(np.mean(scores), 4)

    def process(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        validation = self.validate(raw_data)
        if not validation['valid']:
            return {
                'success': False,
                'errors': validation['errors'],
                'module': 'behavioral_observation',
            }

        social_score = self.compute_social_engagement_score(raw_data)
        flags = self.detect_concerning_behaviors(raw_data)
        vsc = self.compute_video_social_composite(raw_data)
        n_stimming = sum([
            int(raw_data.get('hand_flapping_detected', 0)),
            int(raw_data.get('body_rocking_detected', 0)),
            int(raw_data.get('unusual_posture_detected', 0)),
        ])

        return {
            'success': True,
            'module': 'behavioral_observation',
            'features': {k: raw_data[k] for k in FEATURE_KEYS if k in raw_data},
            'social_engagement_score': social_score,
            'video_social_composite': vsc,
            'concerning_behaviors': flags,
            'n_concerning_behaviors': len(flags),
            'n_stimming_indicators': n_stimming,
        }
