"""
NeuroInsight - Module 3: Cognitive Assessment
Processes computerised cognitive task scores and normalises them.
"""
from typing import Dict, Any, List
import numpy as np


COGNITIVE_FEATURES = [
    ('iq_score',                     40.0,   130.0,  'float', 'Estimated IQ score'),
    ('processing_speed_ms',          200.0, 1500.0,  'float', 'Response time in milliseconds (lower is better)'),
    ('attention_task_accuracy',      0.0,    1.0,    'float', 'Proportion correct on attention task (0-1)'),
    ('working_memory_score',         0.0,   100.0,   'float', 'Working memory composite score'),
    ('executive_function_score',     0.0,   100.0,   'float', 'Executive function composite score'),
    ('pattern_recognition_accuracy', 0.0,    1.0,    'float', 'Pattern recognition task accuracy (0-1)'),
    ('imitation_task_score',         0.0,   100.0,   'float', 'Imitation task performance score'),
    ('joint_attention_score',        0.0,   100.0,   'float', 'Joint attention test score'),
    ('theory_of_mind_score',         0.0,   100.0,   'float', 'Theory of mind / false belief test score'),
    ('mood_state',                   0,      2,      'int',   'Mood during assessment (0=calm, 1=neutral, 2=agitated)'),
]

FEATURE_KEYS = [f[0] for f in COGNITIVE_FEATURES]

# Normative ranges for IQ interpretation
IQ_BANDS = [
    (130, float('inf'), 'Very Superior'),
    (120, 130,          'Superior'),
    (110, 120,          'High Average'),
    (90,  110,          'Average'),
    (80,  90,           'Low Average'),
    (70,  80,           'Borderline'),
    (55,  70,           'Mild Intellectual Disability'),
    (40,  55,           'Moderate Intellectual Disability'),
    (0,   40,           'Severe/Profound Intellectual Disability'),
]

MOOD_LABELS = {0: 'Calm', 1: 'Neutral', 2: 'Agitated'}


def _iq_band(iq: float) -> str:
    for lo, hi, label in IQ_BANDS:
        if lo <= iq < hi:
            return label
    return 'Below test range'


class CognitiveAssessmentModule:
    """
    Validates and interprets cognitive assessment results.
    """

    def validate(self, data: Dict[str, Any]) -> Dict[str, Any]:
        errors = []
        for key, lo, hi, dtype, desc in COGNITIVE_FEATURES:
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

    def normalise_scores(self, data: Dict[str, Any]) -> Dict[str, float]:
        """
        Return a dict of normalised scores (0-1) for each cognitive feature.
        For processing_speed_ms, invert so that faster = higher normalised score.
        """
        norms = {}
        for key, lo, hi, dtype, _ in COGNITIVE_FEATURES:
            if key == 'mood_state':
                continue
            val = float(data.get(key, (lo + hi) / 2))
            rng = hi - lo
            if key == 'processing_speed_ms':
                norms[key + '_norm'] = round(1.0 - (val - lo) / rng, 4)
            else:
                norms[key + '_norm'] = round((val - lo) / rng, 4)
        return norms

    def compute_composite(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Compute cognitive composite and domain sub-scores.
        """
        norms = self.normalise_scores(data)

        # Cognitive composite: exclude processing_speed (different unit) but include its norm
        composite_keys = [k for k in norms]
        composite = round(np.mean(list(norms.values())), 4)

        # Domain: attention & executive
        attn_exec = np.mean([
            norms.get('attention_task_accuracy_norm', 0.5),
            norms.get('executive_function_score_norm', 0.5),
            norms.get('working_memory_score_norm', 0.5),
            norms.get('processing_speed_ms_norm', 0.5),
        ])

        # Domain: social cognition
        social_cog = np.mean([
            norms.get('joint_attention_score_norm', 0.5),
            norms.get('theory_of_mind_score_norm', 0.5),
            norms.get('imitation_task_score_norm', 0.5),
        ])

        iq = float(data.get('iq_score', 85))
        mood = int(data.get('mood_state', 1))

        # Mood penalty: agitated sessions may under-represent true ability
        mood_adjustment = {0: 0.0, 1: -0.02, 2: -0.08}

        return {
            'cognitive_composite': composite,
            'attention_executive_domain': round(attn_exec, 4),
            'social_cognition_domain': round(social_cog, 4),
            'iq_band': _iq_band(iq),
            'mood_label': MOOD_LABELS.get(mood, 'Unknown'),
            'mood_adjustment': mood_adjustment.get(mood, 0.0),
            'adjusted_composite': round(composite + mood_adjustment.get(mood, 0.0), 4),
            'normalised_scores': norms,
        }

    def get_clinical_notes(self, data: Dict[str, Any]) -> List[str]:
        """Generate clinical observation notes based on cognitive scores."""
        notes = []
        iq = float(data.get('iq_score', 85))
        tom = float(data.get('theory_of_mind_score', 50))
        ja  = float(data.get('joint_attention_score', 50))
        ef  = float(data.get('executive_function_score', 50))
        ps  = float(data.get('processing_speed_ms', 600))
        mood = int(data.get('mood_state', 1))

        if iq < 70:
            notes.append("IQ below 70 — consider co-occurring intellectual disability.")
        if tom < 40:
            notes.append("Low theory of mind score — may indicate difficulty with perspective-taking.")
        if ja < 40:
            notes.append("Poor joint attention — core ASD marker; warrants further observation.")
        if ef < 40:
            notes.append("Reduced executive function — may impact daily adaptive behavior.")
        if ps > 1000:
            notes.append("Significantly slowed processing speed — may affect classroom learning.")
        if mood == 2:
            notes.append("Child was agitated during testing; scores may underestimate true ability.")

        return notes

    def process(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        validation = self.validate(raw_data)
        if not validation['valid']:
            return {
                'success': False,
                'errors': validation['errors'],
                'module': 'cognitive_assessment',
            }
        composite_info = self.compute_composite(raw_data)
        notes = self.get_clinical_notes(raw_data)
        return {
            'success': True,
            'module': 'cognitive_assessment',
            'features': {k: raw_data[k] for k in FEATURE_KEYS if k in raw_data},
            'clinical_notes': notes,
            **composite_info,
        }
