"""
Request models for the recommendation API.

Design Decisions:
- Pydantic enforces validation at API boundary
- All fields have explicit types and constraints
- Experience level is an enum to prevent invalid values
- Skills and industry are normalized to lowercase in validators
"""

from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class ExperienceLevel(str, Enum):
    """
    Supported experience levels.
    Locked to three levels for clear difficulty mapping.
    """
    ENTRY = "entry"
    MID = "mid"
    SENIOR = "senior"


class RecommendationRequest(BaseModel):
    """
    Input schema for assessment recommendation.
    
    Attributes:
        skills: List of required skills for the job role (minimum 1)
        experience_level: Candidate experience level
        industry: Target industry for the role
        max_duration_minutes: Maximum allowed assessment duration
        job_family: Optional job family for better matching
    """
    skills: List[str] = Field(
        ...,
        min_length=1,
        description="List of required skills (at least one)"
    )
    experience_level: ExperienceLevel = Field(
        ...,
        description="Candidate experience level: entry, mid, or senior"
    )
    industry: str = Field(
        ...,
        min_length=1,
        description="Target industry for the job role"
    )
    max_duration_minutes: int = Field(
        ...,
        gt=0,
        description="Maximum assessment duration in minutes (must be positive)"
    )
    job_family: Optional[str] = Field(
        default=None,
        description="Optional job family for improved matching"
    )

    @field_validator("skills", mode="before")
    @classmethod
    def normalize_skills(cls, v: List[str]) -> List[str]:
        """Normalize skills to lowercase and strip whitespace."""
        if not isinstance(v, list):
            raise ValueError("skills must be a list")
        normalized = [s.strip().lower() for s in v if isinstance(s, str) and s.strip()]
        if not normalized:
            raise ValueError("skills must contain at least one non-empty string")
        return normalized

    @field_validator("industry", mode="before")
    @classmethod
    def normalize_industry(cls, v: str) -> str:
        """Normalize industry to lowercase and strip whitespace."""
        if not isinstance(v, str):
            raise ValueError("industry must be a string")
        normalized = v.strip().lower()
        if not normalized:
            raise ValueError("industry must be a non-empty string")
        return normalized

    @field_validator("job_family", mode="before")
    @classmethod
    def normalize_job_family(cls, v: Optional[str]) -> Optional[str]:
        """Normalize job_family to lowercase if provided."""
        if v is None:
            return None
        if not isinstance(v, str):
            raise ValueError("job_family must be a string")
        normalized = v.strip().lower()
        return normalized if normalized else None

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "skills": ["python", "data_analysis", "sql"],
                    "experience_level": "mid",
                    "industry": "technology",
                    "max_duration_minutes": 60,
                    "job_family": "data_analytics"
                }
            ]
        }
    }
