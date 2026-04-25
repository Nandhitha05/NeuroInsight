"""
NeuroInsight - Module 1: Initial Screening
Collects and validates basic demographic and birth history information.
"""
from dataclasses import dataclass, field
from typing import Dict, Any, Optional
import numpy as np


@dataclass
class InitialScreeningData:
    """Container for Module 1 – Initial Screening data."""
    age: float = 0.0                        # 2.0 – 12.0 years
    gender: int = 0                         # 0=Male, 1=Female
    family_history_asd: int = 0             # 0/1
    premature_birth: int = 0                # 0/1
    birth_complications: int = 0            # 0/1
    developmental_delay_history: int = 0   # 0/1

    def to_dict(self) -> Dict[str, Any]:
        return {
            'age': self.age,
            'gender': self.gender,
            'family_history_asd': self.family_history_asd,
            'premature_birth': self.premature_birth,
            'birth_complications': self.birth_complications,
            'developmental_delay_history': self.developmental_delay_history,
        }


class InitialScreeningModule:
    """
    Validates and scores the initial screening module.

    Scoring rationale:
    - Male gender slightly increases risk weight
    - Family history, developmental delay, and birth complications each add risk
    - Younger age (2-4) with other risk factors elevates concern
    """

    AGE_MIN = 2.0
    AGE_MAX = 12.0

    def validate(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate incoming screening data.

        Returns
        -------
        dict with keys 'valid' (bool), 'errors' (list of str), 'data' (dict)
        """
        errors = []

        age = data.get('age')
        if age is None:
            errors.append("Age is required.")
        else:
            try:
                age = float(age)
                if not (self.AGE_MIN <= age <= self.AGE_MAX):
                    errors.append(f"Age must be between {self.AGE_MIN} and {self.AGE_MAX}.")
            except (ValueError, TypeError):
                errors.append("Age must be a numeric value.")

        for binary_field in ['gender', 'family_history_asd', 'premature_birth',
                              'birth_complications', 'developmental_delay_history']:
            val = data.get(binary_field)
            if val is None:
                errors.append(f"Field '{binary_field}' is required.")
            elif int(val) not in (0, 1):
                errors.append(f"Field '{binary_field}' must be 0 or 1.")

        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'data': data,
        }

    def compute_risk_score(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Compute a preliminary risk score from initial screening data.

        Returns
        -------
        dict with keys: risk_score (0.0-1.0), risk_flags (list)
        """
        score = 0.0
        flags = []

        age = float(data.get('age', 6))
        if age <= 4:
            score += 0.10
            flags.append("Early presentation (age ≤ 4)")

        if int(data.get('gender', 0)) == 0:  # Male
            score += 0.08
            flags.append("Male gender (higher prevalence)")

        if int(data.get('family_history_asd', 0)) == 1:
            score += 0.20
            flags.append("Positive family history of ASD")

        if int(data.get('developmental_delay_history', 0)) == 1:
            score += 0.25
            flags.append("History of developmental delay")

        if int(data.get('premature_birth', 0)) == 1:
            score += 0.10
            flags.append("Premature birth")

        if int(data.get('birth_complications', 0)) == 1:
            score += 0.10
            flags.append("Birth complications")

        # Cap at 1.0
        score = min(score, 1.0)

        return {
            'risk_score': round(score, 3),
            'risk_flags': flags,
            'n_risk_factors': len(flags),
        }

    def process(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Full processing pipeline: validate then score."""
        validation = self.validate(raw_data)
        if not validation['valid']:
            return {
                'success': False,
                'errors': validation['errors'],
                'module': 'initial_screening',
            }
        risk = self.compute_risk_score(raw_data)
        return {
            'success': True,
            'module': 'initial_screening',
            'features': {k: raw_data[k] for k in InitialScreeningData().to_dict()
                         if k in raw_data},
            **risk,
        }
