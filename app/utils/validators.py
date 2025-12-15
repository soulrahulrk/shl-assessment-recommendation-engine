"""
Input validation utilities.

Design Decisions:
- Validators are pure functions
- Used for additional validation beyond Pydantic
- Provides clear error messages for debugging
"""

from typing import List, Optional

# Minimum and maximum constraints
MIN_SKILLS = 1
MAX_SKILLS = 20
MIN_DURATION = 5
MAX_DURATION = 480  # 8 hours
MIN_TOP_N = 1
MAX_TOP_N = 50


class ValidationError(Exception):
    """Custom validation error with clear message."""
    pass


def validate_top_n(top_n: int) -> int:
    """
    Validate and constrain top_n parameter.
    
    Args:
        top_n: Requested number of results
        
    Returns:
        Validated top_n value
        
    Raises:
        ValidationError: If top_n is invalid
    """
    if not isinstance(top_n, int):
        raise ValidationError(f"top_n must be an integer, got {type(top_n).__name__}")
    
    if top_n < MIN_TOP_N:
        raise ValidationError(f"top_n must be at least {MIN_TOP_N}")
    
    if top_n > MAX_TOP_N:
        raise ValidationError(f"top_n cannot exceed {MAX_TOP_N}")
    
    return top_n


def validate_skills_count(skills: List[str]) -> None:
    """
    Validate skills list length.
    
    Args:
        skills: List of skills
        
    Raises:
        ValidationError: If skills count is out of bounds
    """
    if len(skills) < MIN_SKILLS:
        raise ValidationError(f"At least {MIN_SKILLS} skill is required")
    
    if len(skills) > MAX_SKILLS:
        raise ValidationError(f"Cannot exceed {MAX_SKILLS} skills")


def validate_duration(duration: int) -> None:
    """
    Validate duration is within reasonable bounds.
    
    Args:
        duration: Duration in minutes
        
    Raises:
        ValidationError: If duration is out of bounds
    """
    if duration < MIN_DURATION:
        raise ValidationError(f"Duration must be at least {MIN_DURATION} minutes")
    
    if duration > MAX_DURATION:
        raise ValidationError(f"Duration cannot exceed {MAX_DURATION} minutes")


def sanitize_string(value: str, field_name: str, max_length: int = 100) -> str:
    """
    Sanitize a string input.
    
    Args:
        value: Input string
        field_name: Name of field (for error messages)
        max_length: Maximum allowed length
        
    Returns:
        Sanitized string
        
    Raises:
        ValidationError: If string is invalid
    """
    if not isinstance(value, str):
        raise ValidationError(f"{field_name} must be a string")
    
    sanitized = value.strip()
    
    if not sanitized:
        raise ValidationError(f"{field_name} cannot be empty")
    
    if len(sanitized) > max_length:
        raise ValidationError(f"{field_name} cannot exceed {max_length} characters")
    
    return sanitized
