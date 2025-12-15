"""
Recommendation engine that orchestrates scoring, ranking, and explanation.

Design Decisions:
- Uses pure functions from scorer.py
- Explanation generation is tightly coupled to scoring (same module)
- Deterministic ordering: final_score DESC, assessment_id ASC
- No randomness, no sampling
"""

from typing import Dict, List

from app.core.scorer import (
    score_assessment,
    WEIGHT_COMPETENCY,
    WEIGHT_DIFFICULTY,
    WEIGHT_TIME,
    WEIGHT_INDUSTRY,
)
from app.data.catalogue import load_catalogue, get_catalogue_size
from app.models.request import RecommendationRequest
from app.models.response import (
    AssessmentRecommendation,
    RecommendationResponse,
    ScoreBreakdown,
)


# =============================================================================
# EXPLANATION GENERATION
# =============================================================================

def _format_percentage(score: float) -> str:
    """Format a score as a percentage string."""
    return f"{score * 100:.0f}%"


def _describe_competency(score: float, matched: int, total: int) -> str:
    """Generate explanation for competency match."""
    if score >= 0.8:
        return f"Excellent skill coverage ({matched}/{total} skills matched)"
    elif score >= 0.5:
        return f"Good skill coverage ({matched}/{total} skills matched)"
    elif score > 0:
        return f"Partial skill coverage ({matched}/{total} skills matched)"
    else:
        return "No direct skill match"


def _describe_difficulty(score: float, experience: str, difficulty: str) -> str:
    """Generate explanation for difficulty fit."""
    if score >= 1.0:
        return f"Difficulty level ({difficulty}) perfectly matches {experience}-level candidates"
    elif score >= 0.5:
        return f"Difficulty level ({difficulty}) is acceptable for {experience}-level candidates"
    else:
        return f"Difficulty level ({difficulty}) may be inappropriate for {experience}-level candidates"


def _describe_time(score: float, max_duration: int, actual_duration: int) -> str:
    """Generate explanation for time fit."""
    if score >= 1.0:
        return f"Duration ({actual_duration} min) fits within {max_duration} min limit"
    else:
        overage = actual_duration - max_duration
        return f"Duration ({actual_duration} min) exceeds limit by {overage} min"


def _describe_industry(score: float, target: str) -> str:
    """Generate explanation for industry fit."""
    if score >= 1.0:
        return f"Directly applicable to {target} industry"
    elif score >= 0.5:
        return "General-purpose assessment applicable across industries"
    else:
        return f"Not specifically designed for {target} industry"


def generate_explanation(
    scores: Dict[str, float],
    required_skills: List[str],
    assessment_skills: List[str],
    experience_level: str,
    difficulty_level: str,
    max_duration: int,
    actual_duration: int,
    target_industry: str
) -> str:
    """
    Generate a human-readable explanation for the recommendation.
    
    The explanation summarizes all four scoring components in a single,
    coherent sentence structure.
    
    Args:
        scores: Dict containing all component scores
        required_skills: Job skills list
        assessment_skills: Assessment skills list
        experience_level: Candidate level
        difficulty_level: Assessment difficulty
        max_duration: Max allowed duration
        actual_duration: Assessment duration
        target_industry: Target industry
        
    Returns:
        Human-readable explanation string
    """
    # Calculate matched skills count for explanation
    from app.core.scorer import normalize_skills
    required_norm = normalize_skills(required_skills)
    assessment_norm = normalize_skills(assessment_skills)
    matched_count = len(required_norm & assessment_norm)
    
    # Build component descriptions
    competency_desc = _describe_competency(
        scores["competency_match"],
        matched_count,
        len(required_norm)
    )
    
    difficulty_desc = _describe_difficulty(
        scores["difficulty_fit"],
        experience_level,
        difficulty_level
    )
    
    time_desc = _describe_time(
        scores["time_fit"],
        max_duration,
        actual_duration
    )
    
    industry_desc = _describe_industry(
        scores["industry_fit"],
        target_industry
    )
    
    # Combine into explanation
    # Lead with the strongest or most relevant aspect
    parts = [competency_desc, difficulty_desc, time_desc, industry_desc]
    
    # Format final score
    final_pct = _format_percentage(scores["final_score"])
    
    return f"Overall fit: {final_pct}. {'. '.join(parts)}."


# =============================================================================
# RECOMMENDATION ENGINE
# =============================================================================

def recommend_assessments(
    request: RecommendationRequest,
    top_n: int = 5
) -> RecommendationResponse:
    """
    Generate ranked assessment recommendations for a job role.
    
    This is the main entry point for the recommendation engine.
    
    Process:
        1. Load assessment catalogue
        2. Score each assessment against the job requirements
        3. Sort by final_score (DESC), then assessment_id (ASC)
        4. Generate explanations for top-N results
        5. Build response
    
    Args:
        request: Validated RecommendationRequest
        top_n: Maximum number of recommendations to return (default: 5)
        
    Returns:
        RecommendationResponse with ranked recommendations
    """
    # Load catalogue
    catalogue = load_catalogue()
    total_count = len(catalogue)
    
    # Score all assessments
    scored_assessments = []
    
    for assessment in catalogue:
        scores = score_assessment(
            required_skills=request.skills,
            experience_level=request.experience_level.value,
            target_industry=request.industry,
            max_duration_minutes=request.max_duration_minutes,
            assessment=assessment
        )
        
        scored_assessments.append({
            "assessment": assessment,
            "scores": scores
        })
    
    # Sort: final_score DESC, assessment_id ASC (deterministic)
    scored_assessments.sort(
        key=lambda x: (-x["scores"]["final_score"], x["assessment"]["assessment_id"])
    )
    
    # Take top-N
    top_results = scored_assessments[:top_n]
    
    # Build recommendations with explanations
    recommendations = []
    
    for item in top_results:
        assessment = item["assessment"]
        scores = item["scores"]
        
        # Generate explanation
        explanation = generate_explanation(
            scores=scores,
            required_skills=request.skills,
            assessment_skills=assessment["skills_measured"],
            experience_level=request.experience_level.value,
            difficulty_level=assessment["difficulty_level"],
            max_duration=request.max_duration_minutes,
            actual_duration=assessment["duration_minutes"],
            target_industry=request.industry
        )
        
        # Build recommendation object
        rec = AssessmentRecommendation(
            assessment_id=assessment["assessment_id"],
            name=assessment["name"],
            final_score=round(scores["final_score"], 4),
            score_breakdown=ScoreBreakdown(
                competency_match=round(scores["competency_match"], 4),
                difficulty_fit=round(scores["difficulty_fit"], 4),
                time_fit=round(scores["time_fit"], 4),
                industry_fit=round(scores["industry_fit"], 4)
            ),
            explanation=explanation,
            duration_minutes=assessment["duration_minutes"],
            skills_measured=assessment["skills_measured"]
        )
        
        recommendations.append(rec)
    
    # Build request summary
    request_summary = (
        f"Skills: {', '.join(request.skills)} | "
        f"Level: {request.experience_level.value} | "
        f"Industry: {request.industry} | "
        f"Max duration: {request.max_duration_minutes} min"
    )
    
    return RecommendationResponse(
        recommendations=recommendations,
        total_assessments_evaluated=total_count,
        request_summary=request_summary
    )


def get_single_assessment_score(
    assessment_id: str,
    request: RecommendationRequest
) -> AssessmentRecommendation:
    """
    Score a specific assessment against job requirements.
    
    Useful for debugging or detailed single-assessment analysis.
    
    Args:
        assessment_id: ID of the assessment to score
        request: Job requirements
        
    Returns:
        AssessmentRecommendation for the specific assessment
        
    Raises:
        ValueError: If assessment_id not found
    """
    from app.data.catalogue import get_assessment_by_id
    
    assessment = get_assessment_by_id(assessment_id)
    if assessment is None:
        raise ValueError(f"Assessment not found: {assessment_id}")
    
    scores = score_assessment(
        required_skills=request.skills,
        experience_level=request.experience_level.value,
        target_industry=request.industry,
        max_duration_minutes=request.max_duration_minutes,
        assessment=assessment
    )
    
    explanation = generate_explanation(
        scores=scores,
        required_skills=request.skills,
        assessment_skills=assessment["skills_measured"],
        experience_level=request.experience_level.value,
        difficulty_level=assessment["difficulty_level"],
        max_duration=request.max_duration_minutes,
        actual_duration=assessment["duration_minutes"],
        target_industry=request.industry
    )
    
    return AssessmentRecommendation(
        assessment_id=assessment["assessment_id"],
        name=assessment["name"],
        final_score=round(scores["final_score"], 4),
        score_breakdown=ScoreBreakdown(
            competency_match=round(scores["competency_match"], 4),
            difficulty_fit=round(scores["difficulty_fit"], 4),
            time_fit=round(scores["time_fit"], 4),
            industry_fit=round(scores["industry_fit"], 4)
        ),
        explanation=explanation,
        duration_minutes=assessment["duration_minutes"],
        skills_measured=assessment["skills_measured"]
    )
