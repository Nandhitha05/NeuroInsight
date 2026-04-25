"""
NeuroInsight - Synthetic ASD Dataset Generator
Generates realistic, research-grade synthetic data for ASD assessment.
"""
import numpy as np
import pandas as pd
import os
from typing import Tuple


def generate_asd_dataset(n_samples: int, random_state: int = 42) -> pd.DataFrame:
    """
    Generate a comprehensive synthetic ASD assessment dataset.

    Parameters
    ----------
    n_samples : int
        Number of samples to generate.
    random_state : int
        Random seed for reproducibility.

    Returns
    -------
    pd.DataFrame
        DataFrame with 47 features and risk_label column.
    """
    rng = np.random.default_rng(random_state)

    # -----------------------------------------------------------------------
    # Determine per-sample risk class first so we can draw correlated features
    # Distribution: 35% Low Risk (0), 35% Moderate Risk (1), 30% High Risk (2)
    # -----------------------------------------------------------------------
    risk_probs = [0.35, 0.35, 0.30]
    risk_labels = rng.choice([0, 1, 2], size=n_samples, p=risk_probs)

    # Helper to clip values to valid range
    def clip(arr, lo, hi):
        return np.clip(arr, lo, hi)

    # -----------------------------------------------------------------------
    # MODULE 1 – Initial Screening (6 features)
    # -----------------------------------------------------------------------

    # Age: 2–12 years; ASD cases cluster around 3-5
    age_base = np.where(risk_labels == 0,
                        rng.uniform(5, 12, n_samples),        # Low risk: older
                        np.where(risk_labels == 1,
                                 rng.uniform(3, 9, n_samples), # Moderate
                                 rng.uniform(2, 7, n_samples))) # High: younger
    age = clip(age_base + rng.normal(0, 0.3, n_samples), 2.0, 12.0).round(1)

    # Gender: 0=Male (70% ASD), 1=Female (30% ASD)
    # Low risk: equal, High risk: skewed male
    gender_p_male = np.where(risk_labels == 0, 0.50,
                    np.where(risk_labels == 1, 0.60, 0.70))
    gender = (rng.uniform(size=n_samples) > gender_p_male).astype(int)

    # Family history ASD: 40% positive in ASD cases
    fam_hist_p = np.where(risk_labels == 0, 0.10,
                 np.where(risk_labels == 1, 0.25, 0.40))
    family_history_asd = (rng.uniform(size=n_samples) < fam_hist_p).astype(int)

    # Premature birth: 15% overall, slightly higher in ASD
    prem_p = np.where(risk_labels == 0, 0.08,
             np.where(risk_labels == 1, 0.13, 0.20))
    premature_birth = (rng.uniform(size=n_samples) < prem_p).astype(int)

    # Birth complications: 20% in ASD
    comp_p = np.where(risk_labels == 0, 0.08,
             np.where(risk_labels == 1, 0.15, 0.22))
    birth_complications = (rng.uniform(size=n_samples) < comp_p).astype(int)

    # Developmental delay history: 60% in ASD cases
    dev_p = np.where(risk_labels == 0, 0.10,
            np.where(risk_labels == 1, 0.35, 0.60))
    developmental_delay_history = (rng.uniform(size=n_samples) < dev_p).astype(int)

    # -----------------------------------------------------------------------
    # MODULE 2 – Caretaker Assessment (15 ordinal features, 0-4)
    # Mean for Low Risk ~1.0, Moderate ~2.0, High ~3.0
    # -----------------------------------------------------------------------
    caretaker_means = {
        0: 1.0,   # Low risk
        1: 2.0,   # Moderate risk
        2: 3.2,   # High risk
    }
    caretaker_stds = {0: 0.6, 1: 0.7, 2: 0.6}

    def ordinal_feature(base_mean_arr, base_std_arr):
        raw = rng.normal(base_mean_arr, base_std_arr)
        return clip(np.round(raw), 0, 4).astype(int)

    mean_arr = np.array([caretaker_means[r] for r in risk_labels])
    std_arr  = np.array([caretaker_stds[r]  for r in risk_labels])

    social_interaction_score      = ordinal_feature(mean_arr,           std_arr)
    communication_verbal_score    = ordinal_feature(mean_arr - 0.1,     std_arr)
    communication_nonverbal_score = ordinal_feature(mean_arr,           std_arr)
    repetitive_behavior_score     = ordinal_feature(mean_arr + 0.2,     std_arr)
    sensory_sensitivity_score     = ordinal_feature(mean_arr + 0.1,     std_arr)
    play_skills_score             = ordinal_feature(mean_arr - 0.2,     std_arr)
    emotional_regulation_score    = ordinal_feature(mean_arr + 0.1,     std_arr)
    routine_rigidity_score        = ordinal_feature(mean_arr + 0.2,     std_arr)
    peer_relationship_score       = ordinal_feature(mean_arr,           std_arr)
    attention_focus_score         = ordinal_feature(mean_arr - 0.1,     std_arr)
    language_delay_score          = ordinal_feature(mean_arr + 0.1,     std_arr)
    motor_skills_score            = ordinal_feature(mean_arr - 0.3,     std_arr)
    self_care_score               = ordinal_feature(mean_arr - 0.2,     std_arr)
    anxiety_level_score           = ordinal_feature(mean_arr + 0.2,     std_arr)
    adaptive_behavior_score       = ordinal_feature(mean_arr,           std_arr)

    # -----------------------------------------------------------------------
    # MODULE 3 – Cognitive Assessment (10 features)
    # -----------------------------------------------------------------------

    # IQ: Low risk ~110, Moderate ~90, High ~72
    iq_mean = np.where(risk_labels == 0, 110,
              np.where(risk_labels == 1, 90, 72))
    iq_std  = np.where(risk_labels == 0, 12,
              np.where(risk_labels == 1, 14, 15))
    iq_score = clip(rng.normal(iq_mean, iq_std), 40, 130).round(1)

    # Processing speed: Low risk fast (~350ms), High risk slow (~900ms)
    ps_mean = np.where(risk_labels == 0, 380,
              np.where(risk_labels == 1, 650, 950))
    ps_std  = np.where(risk_labels == 0, 80,
              np.where(risk_labels == 1, 120, 150))
    processing_speed_ms = clip(rng.normal(ps_mean, ps_std), 200, 1500).round(0)

    # Attention task accuracy
    att_mean = np.where(risk_labels == 0, 0.88,
               np.where(risk_labels == 1, 0.70, 0.52))
    att_std  = 0.10
    attention_task_accuracy = clip(rng.normal(att_mean, att_std), 0.0, 1.0).round(3)

    # Working memory
    wm_mean = np.where(risk_labels == 0, 80,
              np.where(risk_labels == 1, 62, 45))
    working_memory_score = clip(rng.normal(wm_mean, 12), 0, 100).round(1)

    # Executive function
    ef_mean = np.where(risk_labels == 0, 78,
              np.where(risk_labels == 1, 58, 40))
    executive_function_score = clip(rng.normal(ef_mean, 13), 0, 100).round(1)

    # Pattern recognition
    pr_mean = np.where(risk_labels == 0, 0.85,
              np.where(risk_labels == 1, 0.68, 0.50))
    pattern_recognition_accuracy = clip(rng.normal(pr_mean, 0.10), 0.0, 1.0).round(3)

    # Imitation task
    it_mean = np.where(risk_labels == 0, 82,
              np.where(risk_labels == 1, 62, 44))
    imitation_task_score = clip(rng.normal(it_mean, 14), 0, 100).round(1)

    # Joint attention
    ja_mean = np.where(risk_labels == 0, 85,
              np.where(risk_labels == 1, 60, 38))
    joint_attention_score = clip(rng.normal(ja_mean, 13), 0, 100).round(1)

    # Theory of mind
    tom_mean = np.where(risk_labels == 0, 80,
               np.where(risk_labels == 1, 58, 38))
    theory_of_mind_score = clip(rng.normal(tom_mean, 14), 0, 100).round(1)

    # Mood state: 0=calm, 1=neutral, 2=agitated
    mood_p_calm    = np.where(risk_labels == 0, 0.60,
                    np.where(risk_labels == 1, 0.35, 0.15))
    mood_p_neutral = np.where(risk_labels == 0, 0.35,
                    np.where(risk_labels == 1, 0.45, 0.40))
    # p_agitated = 1 - calm - neutral
    mood_rand = rng.uniform(size=n_samples)
    mood_state = np.where(mood_rand < mood_p_calm, 0,
                 np.where(mood_rand < mood_p_calm + mood_p_neutral, 1, 2)).astype(int)

    # -----------------------------------------------------------------------
    # MODULE 4 – Behavioral / Video Analysis (12 features)
    # -----------------------------------------------------------------------

    # Gaze duration social (ms): more gaze = lower risk
    gd_mean = np.where(risk_labels == 0, 2800,
              np.where(risk_labels == 1, 1600, 800))
    gd_std  = np.where(risk_labels == 0, 400,
              np.where(risk_labels == 1, 350, 300))
    gaze_duration_social_ms = clip(rng.normal(gd_mean, gd_std), 200, 5000).round(0)

    # Gaze aversion count
    ga_mean = np.where(risk_labels == 0, 3,
              np.where(risk_labels == 1, 8, 15))
    ga_std  = np.where(risk_labels == 0, 2,
              np.where(risk_labels == 1, 3, 4))
    gaze_aversion_count = clip(np.round(rng.normal(ga_mean, ga_std)), 0, 30).astype(int)

    # Eye contact percentage
    ec_mean = np.where(risk_labels == 0, 0.75,
              np.where(risk_labels == 1, 0.50, 0.28))
    eye_contact_percentage = clip(rng.normal(ec_mean, 0.10), 0.0, 1.0).round(3)

    # Joint attention episodes
    jae_mean = np.where(risk_labels == 0, 12,
               np.where(risk_labels == 1, 7, 3))
    joint_attention_episodes = clip(np.round(rng.normal(jae_mean, 3)), 0, 25).astype(int)

    # Pointing response accuracy
    pra_mean = np.where(risk_labels == 0, 0.85,
               np.where(risk_labels == 1, 0.62, 0.38))
    pointing_response_accuracy = clip(rng.normal(pra_mean, 0.10), 0.0, 1.0).round(3)

    # Imitation response rate
    irr_mean = np.where(risk_labels == 0, 0.82,
               np.where(risk_labels == 1, 0.60, 0.38))
    imitation_response_rate = clip(rng.normal(irr_mean, 0.10), 0.0, 1.0).round(3)

    # Facial expression recognition
    fer_mean = np.where(risk_labels == 0, 0.80,
               np.where(risk_labels == 1, 0.60, 0.40))
    facial_expression_recognition = clip(rng.normal(fer_mean, 0.10), 0.0, 1.0).round(3)

    # Social smile frequency (smiles/min)
    ssf_mean = np.where(risk_labels == 0, 4.5,
               np.where(risk_labels == 1, 2.5, 1.0))
    social_smile_frequency = clip(rng.normal(ssf_mean, 0.8), 0.0, 10.0).round(2)

    # Self-stimulatory behavior count
    ssb_mean = np.where(risk_labels == 0, 1,
               np.where(risk_labels == 1, 5, 12))
    self_stimulatory_behavior_count = clip(np.round(rng.normal(ssb_mean, 2)), 0, 25).astype(int)

    # Hand flapping detected
    hf_p = np.where(risk_labels == 0, 0.05,
           np.where(risk_labels == 1, 0.25, 0.60))
    hand_flapping_detected = (rng.uniform(size=n_samples) < hf_p).astype(int)

    # Body rocking detected
    br_p = np.where(risk_labels == 0, 0.04,
           np.where(risk_labels == 1, 0.20, 0.55))
    body_rocking_detected = (rng.uniform(size=n_samples) < br_p).astype(int)

    # Unusual posture detected
    up_p = np.where(risk_labels == 0, 0.05,
           np.where(risk_labels == 1, 0.22, 0.50))
    unusual_posture_detected = (rng.uniform(size=n_samples) < up_p).astype(int)

    # -----------------------------------------------------------------------
    # DERIVED / ENGINEERED FEATURES
    # -----------------------------------------------------------------------
    caretaker_features = np.column_stack([
        social_interaction_score, communication_verbal_score,
        communication_nonverbal_score, repetitive_behavior_score,
        sensory_sensitivity_score, play_skills_score,
        emotional_regulation_score, routine_rigidity_score,
        peer_relationship_score, attention_focus_score,
        language_delay_score, motor_skills_score, self_care_score,
        anxiety_level_score, adaptive_behavior_score
    ])
    caretaker_total_score = caretaker_features.sum(axis=1).astype(float)

    social_comm_features = np.column_stack([
        social_interaction_score, communication_verbal_score,
        communication_nonverbal_score, peer_relationship_score,
        language_delay_score
    ])
    social_communication_composite = social_comm_features.mean(axis=1).round(3)

    behavioral_features = np.column_stack([
        repetitive_behavior_score, routine_rigidity_score,
        anxiety_level_score, emotional_regulation_score,
        hand_flapping_detected, body_rocking_detected
    ])
    behavioral_composite = behavioral_features.mean(axis=1).round(3)

    # Normalized cognitive score (0-1)
    cog_raw = (iq_score - 40) / 90.0
    cognitive_composite = clip(cog_raw, 0.0, 1.0).round(3)

    video_social_features = np.column_stack([
        eye_contact_percentage, pointing_response_accuracy,
        imitation_response_rate, facial_expression_recognition,
        social_smile_frequency / 10.0  # normalise to 0-1
    ])
    video_social_composite = video_social_features.mean(axis=1).round(3)

    # -----------------------------------------------------------------------
    # ADD REALISTIC NOISE (5%)
    # -----------------------------------------------------------------------
    def add_noise_ordinal(arr, noise_prob=0.05):
        noise_mask = rng.uniform(size=len(arr)) < noise_prob
        noise_delta = rng.choice([-1, 1], size=len(arr))
        noisy = arr + noise_mask.astype(int) * noise_delta
        return clip(noisy, 0, 4).astype(int)

    social_interaction_score      = add_noise_ordinal(social_interaction_score)
    communication_verbal_score    = add_noise_ordinal(communication_verbal_score)
    communication_nonverbal_score = add_noise_ordinal(communication_nonverbal_score)
    repetitive_behavior_score     = add_noise_ordinal(repetitive_behavior_score)
    sensory_sensitivity_score     = add_noise_ordinal(sensory_sensitivity_score)

    # -----------------------------------------------------------------------
    # ASSEMBLE DATAFRAME
    # -----------------------------------------------------------------------
    df = pd.DataFrame({
        # Module 1
        'age':                           age,
        'gender':                        gender,
        'family_history_asd':            family_history_asd,
        'premature_birth':               premature_birth,
        'birth_complications':           birth_complications,
        'developmental_delay_history':   developmental_delay_history,
        # Module 2
        'social_interaction_score':      social_interaction_score,
        'communication_verbal_score':    communication_verbal_score,
        'communication_nonverbal_score': communication_nonverbal_score,
        'repetitive_behavior_score':     repetitive_behavior_score,
        'sensory_sensitivity_score':     sensory_sensitivity_score,
        'play_skills_score':             play_skills_score,
        'emotional_regulation_score':    emotional_regulation_score,
        'routine_rigidity_score':        routine_rigidity_score,
        'peer_relationship_score':       peer_relationship_score,
        'attention_focus_score':         attention_focus_score,
        'language_delay_score':          language_delay_score,
        'motor_skills_score':            motor_skills_score,
        'self_care_score':               self_care_score,
        'anxiety_level_score':           anxiety_level_score,
        'adaptive_behavior_score':       adaptive_behavior_score,
        # Module 3
        'iq_score':                      iq_score,
        'processing_speed_ms':           processing_speed_ms,
        'attention_task_accuracy':       attention_task_accuracy,
        'working_memory_score':          working_memory_score,
        'executive_function_score':      executive_function_score,
        'pattern_recognition_accuracy':  pattern_recognition_accuracy,
        'imitation_task_score':          imitation_task_score,
        'joint_attention_score':         joint_attention_score,
        'theory_of_mind_score':          theory_of_mind_score,
        'mood_state':                    mood_state,
        # Module 4
        'gaze_duration_social_ms':       gaze_duration_social_ms,
        'gaze_aversion_count':           gaze_aversion_count,
        'eye_contact_percentage':        eye_contact_percentage,
        'joint_attention_episodes':      joint_attention_episodes,
        'pointing_response_accuracy':    pointing_response_accuracy,
        'imitation_response_rate':       imitation_response_rate,
        'facial_expression_recognition': facial_expression_recognition,
        'social_smile_frequency':        social_smile_frequency,
        'self_stimulatory_behavior_count': self_stimulatory_behavior_count,
        'hand_flapping_detected':        hand_flapping_detected,
        'body_rocking_detected':         body_rocking_detected,
        'unusual_posture_detected':      unusual_posture_detected,
        # Derived
        'caretaker_total_score':         caretaker_total_score,
        'social_communication_composite': social_communication_composite,
        'behavioral_composite':          behavioral_composite,
        'cognitive_composite':           cognitive_composite,
        'video_social_composite':        video_social_composite,
        # Target
        'risk_label':                    risk_labels,
    })

    return df


def generate_and_save_datasets(
    train_path: str = None,
    test_path: str = None,
    n_train: int = 1600,
    n_test: int = 400
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Generate synthetic ASD datasets and save them to CSV files.

    Parameters
    ----------
    train_path : str, optional
        Path for training CSV. Defaults to data/train.csv relative to project root.
    test_path : str, optional
        Path for test CSV. Defaults to data/test.csv relative to project root.
    n_train : int
        Number of training samples.
    n_test : int
        Number of test samples.

    Returns
    -------
    Tuple[pd.DataFrame, pd.DataFrame]
        (train_df, test_df)
    """
    # Determine project root (parent of src/)
    src_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(src_dir)

    if train_path is None:
        train_path = os.path.join(project_root, 'data', 'train.csv')
    if test_path is None:
        test_path = os.path.join(project_root, 'data', 'test.csv')

    os.makedirs(os.path.dirname(train_path), exist_ok=True)
    os.makedirs(os.path.dirname(test_path), exist_ok=True)

    print(f"Generating {n_train} training samples...")
    train_df = generate_asd_dataset(n_train, random_state=42)

    print(f"Generating {n_test} test samples...")
    test_df = generate_asd_dataset(n_test, random_state=99)

    train_df.to_csv(train_path, index=False)
    test_df.to_csv(test_path, index=False)

    print(f"Train dataset saved: {train_path}  shape={train_df.shape}")
    print(f"Test  dataset saved: {test_path}  shape={test_df.shape}")
    print("\nTrain label distribution:")
    label_map = {0: 'Low Risk', 1: 'Moderate Risk', 2: 'High Risk'}
    for k, v in train_df['risk_label'].value_counts().sort_index().items():
        print(f"  {label_map[k]}: {v} ({v/len(train_df)*100:.1f}%)")

    return train_df, test_df


if __name__ == '__main__':
    generate_and_save_datasets()
