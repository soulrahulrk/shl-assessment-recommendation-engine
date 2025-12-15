from app.core.scorer import (
    compute_competency_match,
    compute_difficulty_fit,
    compute_time_fit,
    compute_industry_fit,
    compute_final_score,
    score_assessment,
    normalize_skill,
    normalize_skills,
    WEIGHT_COMPETENCY,
    WEIGHT_DIFFICULTY,
    WEIGHT_TIME,
    WEIGHT_INDUSTRY,
)
from app.core.recommender import (
    recommend_assessments,
    get_single_assessment_score,
    generate_explanation,
)

__all__ = [
    # Scorer functions
    "compute_competency_match",
    "compute_difficulty_fit",
    "compute_time_fit",
    "compute_industry_fit",
    "compute_final_score",
    "score_assessment",
    "normalize_skill",
    "normalize_skills",
    # Scorer constants
    "WEIGHT_COMPETENCY",
    "WEIGHT_DIFFICULTY",
    "WEIGHT_TIME",
    "WEIGHT_INDUSTRY",
    # Recommender functions
    "recommend_assessments",
    "get_single_assessment_score",
    "generate_explanation",
]
