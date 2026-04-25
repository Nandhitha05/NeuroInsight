"""
NeuroInsight - Module 2: Caretaker Assessment
Processes the 15-item caretaker questionnaire (ordinal 0-4 scale).
"""
from typing import Dict, Any, List, Tuple
import numpy as np


CARETAKER_ITEMS = [
    ('social_interaction_score',       'Social Interaction',       'Eye contact, sharing interest, social reciprocity'),
    ('communication_verbal_score',     'Verbal Communication',     'Speech development, vocabulary, sentence structure'),
    ('communication_nonverbal_score',  'Non-verbal Communication', 'Gestures, pointing, facial expressions'),
    ('repetitive_behavior_score',      'Repetitive Behaviors',     'Stereotyped movements, restricted interests'),
    ('sensory_sensitivity_score',      'Sensory Sensitivity',      'Over/under-sensitivity to sound, light, touch, texture'),
    ('play_skills_score',              'Play Skills',              'Imaginative play, symbolic play, play with peers'),
    ('emotional_regulation_score',     'Emotional Regulation',     'Tantrums, meltdowns, self-soothing ability'),
    ('routine_rigidity_score',         'Routine Rigidity',         'Insistence on sameness, distress at change'),
    ('peer_relationship_score',        'Peer Relationships',       'Friendship quality, interest in peers'),
    ('attention_focus_score',          'Attention & Focus',        'Sustained attention, shifting attention'),
    ('language_delay_score',           'Language Delay',           'Language milestone delays, regression'),
    ('motor_skills_score',             'Motor Skills',             'Gross/fine motor coordination, gait'),
    ('self_care_score',                'Self-Care',                'Daily living skills: dressing, hygiene, eating'),
    ('anxiety_level_score',            'Anxiety Level',            'Anxiety behaviors, phobias, worry'),
    ('adaptive_behavior_score',        'Adaptive Behavior',        'Adapting to change, flexible thinking'),
]

ITEM_KEYS = [item[0] for item in CARETAKER_ITEMS]

# Subscale groupings for domain scores
SUBSCALES = {
    'Social_Communication': [
        'social_interaction_score', 'communication_verbal_score',
        'communication_nonverbal_score', 'peer_relationship_score',
        'language_delay_score',
    ],
    'Repetitive_Restrictive': [
        'repetitive_behavior_score', 'routine_rigidity_score',
        'sensory_sensitivity_score',
    ],
    'Emotional_Behavioral': [
        'emotional_regulation_score', 'anxiety_level_score',
        'attention_focus_score',
    ],
    'Adaptive_Daily': [
        'play_skills_score', 'motor_skills_score',
        'self_care_score', 'adaptive_behavior_score',
    ],
}

# Severity thresholds based on total score (max = 60)
SEVERITY_THRESHOLDS = {
    'Minimal': (0, 15),
    'Mild':    (15, 25),
    'Moderate':(25, 40),
    'Severe':  (40, 60),
}


class CaretakerAssessmentModule:
    """
    Validates, scores, and interprets the 15-item caretaker questionnaire.
    """

    def validate(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate all 15 caretaker questionnaire items (0-4 scale)."""
        errors = []
        for key, label, _ in CARETAKER_ITEMS:
            val = data.get(key)
            if val is None:
                errors.append(f"'{key}' ({label}) is required.")
            else:
                try:
                    ival = int(val)
                    if ival not in range(5):  # 0, 1, 2, 3, 4
                        errors.append(f"'{key}' must be an integer 0–4 (got {ival}).")
                except (ValueError, TypeError):
                    errors.append(f"'{key}' must be an integer 0–4.")

        return {'valid': len(errors) == 0, 'errors': errors}

    def compute_subscale_scores(self, data: Dict[str, Any]) -> Dict[str, float]:
        """Compute mean score per subscale domain."""
        subscale_scores = {}
        for subscale, keys in SUBSCALES.items():
            values = [int(data[k]) for k in keys if k in data]
            subscale_scores[subscale] = round(np.mean(values), 3) if values else 0.0
        return subscale_scores

    def interpret_severity(self, total_score: int) -> str:
        """Return severity label based on total caretaker score."""
        for severity, (lo, hi) in SEVERITY_THRESHOLDS.items():
            if lo <= total_score < hi:
                return severity
        return 'Severe'

    def compute_risk_score(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Compute normalised risk score and subscale breakdown.

        Returns
        -------
        dict with total_score, normalised_score, subscale_scores, severity,
        high_concern_items
        """
        total = sum(int(data.get(k, 0)) for k in ITEM_KEYS)
        max_score = 4 * len(ITEM_KEYS)  # 60
        normalised_score = round(total / max_score, 4)

        subscale_scores = self.compute_subscale_scores(data)
        severity = self.interpret_severity(total)

        # Identify items scoring 3 or 4 (high concern)
        high_concern = []
        for key, label, description in CARETAKER_ITEMS:
            if int(data.get(key, 0)) >= 3:
                high_concern.append({
                    'item': key,
                    'label': label,
                    'score': int(data[key]),
                    'description': description,
                })

        return {
            'total_score': total,
            'max_score': max_score,
            'normalised_score': normalised_score,
            'severity': severity,
            'subscale_scores': subscale_scores,
            'high_concern_items': high_concern,
            'n_high_concern': len(high_concern),
        }

    def get_item_metadata(self) -> List[Dict[str, str]]:
        """Return metadata for all questionnaire items."""
        return [
            {'key': key, 'label': label, 'description': desc}
            for key, label, desc in CARETAKER_ITEMS
        ]

    def process(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Full processing pipeline: validate then score."""
        validation = self.validate(raw_data)
        if not validation['valid']:
            return {
                'success': False,
                'errors': validation['errors'],
                'module': 'caretaker_assessment',
            }
        risk = self.compute_risk_score(raw_data)
        return {
            'success': True,
            'module': 'caretaker_assessment',
            'features': {k: int(raw_data[k]) for k in ITEM_KEYS if k in raw_data},
            **risk,
        }
