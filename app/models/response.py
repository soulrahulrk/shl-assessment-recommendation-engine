"""
Response models for the recommendation API.

Design Decisions:
- Score breakdown is always included for transparency
- Explanation is mandatory (not optional)
- All scores are floats between 0.0 and 1.0
- Final score uses locked weights: 0.4/0.2/0.2/0.2
"""

from typing import List

from pydantic import BaseModel, Field


class ScoreBreakdown(BaseModel):
    """
    Detailed breakdown of how the final score was computed.
    
    All component scores are normalized to [0.0, 1.0].
    Weights are fixed: competency=0.4, difficulty=0.2, time=0.2, industry=0.2
    """
    competency_match: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Skill match score (matched_skills / required_skills)"
    )
    difficulty_fit: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Experience-difficulty alignment score"
    )
    time_fit: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Duration fit score (1.0 if within limit, else penalized)"
    )
    industry_fit: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Industry match score (1.0=exact, 0.5=general, 0.0=none)"
    )


class AssessmentRecommendation(BaseModel):
    """
    A single assessment recommendation with full explainability.
    """
    assessment_id: str = Field(
        ...,
        description="Unique identifier for the assessment"
    )
    name: str = Field(
        ...,
        description="Human-readable assessment name"
    )
    final_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Weighted final score (0.4*comp + 0.2*diff + 0.2*time + 0.2*ind)"
    )
    score_breakdown: ScoreBreakdown = Field(
        ...,
        description="Component scores for transparency"
    )
    explanation: str = Field(
        ...,
        min_length=1,
        description="Human-readable explanation of the recommendation"
    )
    duration_minutes: int = Field(
        ...,
        gt=0,
        description="Assessment duration in minutes"
    )
    skills_measured: List[str] = Field(
        ...,
        description="Skills this assessment measures"
    )


class RecommendationResponse(BaseModel):
    """
    API response containing ranked assessment recommendations.
    """
    recommendations: List[AssessmentRecommendation] = Field(
        ...,
        description="Ranked list of assessment recommendations (best first)"
    )
    total_assessments_evaluated: int = Field(
        ...,
        ge=0,
        description="Total number of assessments in the catalogue"
    )
    request_summary: str = Field(
        ...,
        description="Summary of the input request for verification"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "recommendations": [
                        {
                            "assessment_id": "A01",
                            "name": "Numerical Reasoning Test",
                            "final_score": 0.85,
                            "score_breakdown": {
                                "competency_match": 0.67,
                                "difficulty_fit": 1.0,
                                "time_fit": 1.0,
                                "industry_fit": 1.0
                            },
                            "explanation": "Strong match: 2/3 skills matched, difficulty aligns with mid-level experience, fits within time limit, industry match.",
                            "duration_minutes": 30,
                            "skills_measured": ["numerical_reasoning", "problem_solving"]
                        }
                    ],
                    "total_assessments_evaluated": 10,
                    "request_summary": "Skills: python, data_analysis, sql | Level: mid | Industry: technology | Max duration: 60 min"
                }
            ]
        }
    }
