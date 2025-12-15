"""
Scoring functions for assessment recommendation.

Design Decisions:
- All functions are pure (no side effects, deterministic)
- Each component scorer returns a float in [0.0, 1.0]
- Weights are defined as constants (locked per requirements)
- Skill normalization uses an explicit mapping (no ML, no fuzzy matching)

Scoring Formula (LOCKED):
    final_score = 0.4 * competency_match 
                + 0.2 * difficulty_fit 
                + 0.2 * time_fit 
                + 0.2 * industry_fit
"""

from typing import Dict, List, Set

# =============================================================================
# LOCKED CONSTANTS
# =============================================================================

# Scoring weights (MUST NOT BE CHANGED)
WEIGHT_COMPETENCY = 0.4
WEIGHT_DIFFICULTY = 0.2
WEIGHT_TIME = 0.2
WEIGHT_INDUSTRY = 0.2

# Skill synonym normalization map
# Keys are variants, values are canonical forms
SKILL_SYNONYMS: Dict[str, str] = {
    "js": "javascript",
    "py": "python",
    "ml": "machine_learning",
    "ai": "artificial_intelligence",
    "dl": "deep_learning",
    "ds": "data_science",
    "stats": "statistics",
    "bi": "business_intelligence",
    "pm": "project_management",
    "ux": "user_experience",
    "ui": "user_interface",
    "qa": "quality_assurance",
    "db": "database",
    "sql server": "sql",
    "postgresql": "sql",
    "mysql": "sql",
}

# Difficulty fit matrix
# experience_level -> difficulty_level -> score
DIFFICULTY_FIT_MATRIX: Dict[str, Dict[str, float]] = {
    "entry": {"easy": 1.0, "medium": 0.5, "hard": 0.0},
    "mid": {"easy": 0.5, "medium": 1.0, "hard": 0.5},
    "senior": {"easy": 0.0, "medium": 0.5, "hard": 1.0},
}

# Industry matching constants
GENERAL_INDUSTRY = "general"
INDUSTRY_EXACT_MATCH_SCORE = 1.0
INDUSTRY_GENERAL_MATCH_SCORE = 0.5
INDUSTRY_NO_MATCH_SCORE = 0.0


# =============================================================================
# SKILL NORMALIZATION
# =============================================================================

def normalize_skill(skill: str) -> str:
    """
    Normalize a skill string to its canonical form.
    
    Args:
        skill: Raw skill string (already expected to be lowercase/stripped)
        
    Returns:
        Canonical skill name
        
    Example:
        >>> normalize_skill("js")
        'javascript'
        >>> normalize_skill("python")
        'python'
    """
    return SKILL_SYNONYMS.get(skill, skill)


def normalize_skills(skills: List[str]) -> Set[str]:
    """
    Normalize a list of skills to a set of canonical forms.
    
    Args:
        skills: List of skill strings
        
    Returns:
        Set of normalized skill names (duplicates removed)
    """
    return {normalize_skill(s) for s in skills}


# =============================================================================
# COMPONENT SCORERS
# =============================================================================

def compute_competency_match(
    required_skills: List[str],
    assessment_skills: List[str]
) -> float:
    """
    Compute skill match score as ratio of matched skills to required skills.
    
    Formula: matched_count / required_count
    
    Args:
        required_skills: Skills required by the job role
        assessment_skills: Skills measured by the assessment
        
    Returns:
        Float in [0.0, 1.0]
        
    Edge Cases:
        - Empty required_skills: returns 0.0 (should not happen due to validation)
        - No matches: returns 0.0
        - All match: returns 1.0
        
    Example:
        >>> compute_competency_match(["python", "sql", "ml"], ["python", "statistics"])
        0.333...  # 1 match out of 3 required
    """
    if not required_skills:
        return 0.0
    
    # Normalize both sets
    required_normalized = normalize_skills(required_skills)
    assessment_normalized = normalize_skills(assessment_skills)
    
    # Count matches
    matched = required_normalized & assessment_normalized
    
    return len(matched) / len(required_normalized)


def compute_difficulty_fit(
    experience_level: str,
    difficulty_level: str
) -> float:
    """
    Compute difficulty fit score using the locked matrix.
    
    Args:
        experience_level: One of 'entry', 'mid', 'senior'
        difficulty_level: One of 'easy', 'medium', 'hard'
        
    Returns:
        Float in [0.0, 1.0]
        
    Raises:
        ValueError: If experience_level or difficulty_level is invalid
        
    Matrix (LOCKED):
        Experience  | Easy | Medium | Hard
        ------------|------|--------|------
        entry       | 1.0  | 0.5    | 0.0
        mid         | 0.5  | 1.0    | 0.5
        senior      | 0.0  | 0.5    | 1.0
    """
    exp_lower = experience_level.lower()
    diff_lower = difficulty_level.lower()
    
    if exp_lower not in DIFFICULTY_FIT_MATRIX:
        raise ValueError(f"Invalid experience_level: '{experience_level}'. Must be one of: {list(DIFFICULTY_FIT_MATRIX.keys())}")
    
    difficulty_map = DIFFICULTY_FIT_MATRIX[exp_lower]
    
    if diff_lower not in difficulty_map:
        raise ValueError(f"Invalid difficulty_level: '{difficulty_level}'. Must be one of: {list(difficulty_map.keys())}")
    
    return difficulty_map[diff_lower]


def compute_time_fit(
    max_duration_minutes: int,
    assessment_duration_minutes: int
) -> float:
    """
    Compute time fit score.
    
    Formula:
        - If assessment_duration <= max_duration: 1.0
        - Else: max_duration / assessment_duration
    
    Args:
        max_duration_minutes: Maximum allowed duration
        assessment_duration_minutes: Actual assessment duration
        
    Returns:
        Float in [0.0, 1.0]
        
    Edge Cases:
        - max_duration <= 0: returns 0.0 (defensive)
        - assessment_duration <= 0: returns 0.0 (defensive)
        
    Example:
        >>> compute_time_fit(60, 30)
        1.0
        >>> compute_time_fit(60, 90)
        0.666...
    """
    if max_duration_minutes <= 0 or assessment_duration_minutes <= 0:
        return 0.0
    
    if assessment_duration_minutes <= max_duration_minutes:
        return 1.0
    
    return max_duration_minutes / assessment_duration_minutes


def compute_industry_fit(
    target_industry: str,
    assessment_industries: List[str]
) -> float:
    """
    Compute industry fit score using tiered matching.
    
    Matching Rules:
        - Exact match with any assessment industry: 1.0
        - Assessment has 'general' industry: 0.5
        - No match: 0.0
    
    Args:
        target_industry: Industry for the job role (normalized to lowercase)
        assessment_industries: Industries the assessment is designed for
        
    Returns:
        Float in [0.0, 0.5, 1.0]
        
    Example:
        >>> compute_industry_fit("technology", ["technology", "finance"])
        1.0
        >>> compute_industry_fit("healthcare", ["general"])
        0.5
        >>> compute_industry_fit("healthcare", ["finance"])
        0.0
    """
    target_lower = target_industry.lower()
    assessment_lower = {i.lower() for i in assessment_industries}
    
    # Check exact match
    if target_lower in assessment_lower:
        return INDUSTRY_EXACT_MATCH_SCORE
    
    # Check general industry
    if GENERAL_INDUSTRY in assessment_lower:
        return INDUSTRY_GENERAL_MATCH_SCORE
    
    return INDUSTRY_NO_MATCH_SCORE


# =============================================================================
# FINAL SCORE COMPUTATION
# =============================================================================

def compute_final_score(
    competency_match: float,
    difficulty_fit: float,
    time_fit: float,
    industry_fit: float
) -> float:
    """
    Compute weighted final score from component scores.
    
    Formula (LOCKED):
        final = 0.4 * competency_match 
              + 0.2 * difficulty_fit 
              + 0.2 * time_fit 
              + 0.2 * industry_fit
    
    Args:
        competency_match: Skill match score [0.0, 1.0]
        difficulty_fit: Difficulty alignment score [0.0, 1.0]
        time_fit: Time constraint score [0.0, 1.0]
        industry_fit: Industry match score [0.0, 1.0]
        
    Returns:
        Weighted final score [0.0, 1.0]
    """
    return (
        WEIGHT_COMPETENCY * competency_match
        + WEIGHT_DIFFICULTY * difficulty_fit
        + WEIGHT_TIME * time_fit
        + WEIGHT_INDUSTRY * industry_fit
    )


def score_assessment(
    required_skills: List[str],
    experience_level: str,
    target_industry: str,
    max_duration_minutes: int,
    assessment: Dict
) -> Dict[str, float]:
    """
    Compute all scores for a single assessment.
    
    This is the main entry point for scoring an assessment against a job role.
    
    Args:
        required_skills: Skills required by the job
        experience_level: Candidate experience level
        target_industry: Target industry
        max_duration_minutes: Maximum assessment duration
        assessment: Assessment dict from catalogue
        
    Returns:
        Dict with keys:
            - competency_match: float
            - difficulty_fit: float
            - time_fit: float
            - industry_fit: float
            - final_score: float
    """
    competency = compute_competency_match(
        required_skills,
        assessment["skills_measured"]
    )
    
    difficulty = compute_difficulty_fit(
        experience_level,
        assessment["difficulty_level"]
    )
    
    time = compute_time_fit(
        max_duration_minutes,
        assessment["duration_minutes"]
    )
    
    industry = compute_industry_fit(
        target_industry,
        assessment["industries"]
    )
    
    final = compute_final_score(competency, difficulty, time, industry)
    
    return {
        "competency_match": competency,
        "difficulty_fit": difficulty,
        "time_fit": time,
        "industry_fit": industry,
        "final_score": final,
    }
