"""
Assessment catalogue loader.

Design Decisions:
- Load once at startup, immutable thereafter (no runtime modifications)
- Validates JSON structure on load
- Returns copies to prevent accidental mutation
- Singleton pattern via module-level caching
"""

import json
from pathlib import Path
from typing import Dict, List, Optional

# Type alias for assessment data
Assessment = Dict[str, any]

# Module-level cache (loaded once)
_catalogue_cache: Optional[List[Assessment]] = None

# Path to assessment data file (relative to this module)
_DATA_FILE = Path(__file__).parent / "assessments.json"

# Required fields in each assessment (for validation)
_REQUIRED_FIELDS = {
    "assessment_id": str,
    "name": str,
    "skills_measured": list,
    "difficulty_level": str,
    "duration_minutes": int,
    "industries": list,
    "job_families": list,
    "description": str,
}

# Valid difficulty levels
_VALID_DIFFICULTY_LEVELS = {"easy", "medium", "hard"}


class CatalogueLoadError(Exception):
    """Raised when catalogue fails to load or validate."""
    pass


def _validate_assessment(assessment: Dict, index: int) -> None:
    """
    Validate a single assessment entry.
    
    Raises:
        CatalogueLoadError: If validation fails
    """
    for field, expected_type in _REQUIRED_FIELDS.items():
        if field not in assessment:
            raise CatalogueLoadError(
                f"Assessment at index {index} missing required field: '{field}'"
            )
        if not isinstance(assessment[field], expected_type):
            raise CatalogueLoadError(
                f"Assessment at index {index}: field '{field}' must be {expected_type.__name__}, "
                f"got {type(assessment[field]).__name__}"
            )
    
    # Validate difficulty level
    if assessment["difficulty_level"] not in _VALID_DIFFICULTY_LEVELS:
        raise CatalogueLoadError(
            f"Assessment at index {index}: invalid difficulty_level '{assessment['difficulty_level']}'. "
            f"Must be one of: {_VALID_DIFFICULTY_LEVELS}"
        )
    
    # Validate duration is positive
    if assessment["duration_minutes"] <= 0:
        raise CatalogueLoadError(
            f"Assessment at index {index}: duration_minutes must be positive"
        )
    
    # Validate lists are non-empty
    if not assessment["skills_measured"]:
        raise CatalogueLoadError(
            f"Assessment at index {index}: skills_measured cannot be empty"
        )
    if not assessment["industries"]:
        raise CatalogueLoadError(
            f"Assessment at index {index}: industries cannot be empty"
        )


def _normalize_assessment(assessment: Dict) -> Assessment:
    """
    Normalize assessment data for consistent matching.
    
    - Lowercase all skills
    - Lowercase all industries
    - Lowercase job families
    - Lowercase difficulty level
    """
    return {
        "assessment_id": assessment["assessment_id"],
        "name": assessment["name"],
        "skills_measured": [s.lower().strip() for s in assessment["skills_measured"]],
        "difficulty_level": assessment["difficulty_level"].lower().strip(),
        "duration_minutes": assessment["duration_minutes"],
        "industries": [i.lower().strip() for i in assessment["industries"]],
        "job_families": [j.lower().strip() for j in assessment["job_families"]],
        "description": assessment["description"],
    }


def load_catalogue(force_reload: bool = False) -> List[Assessment]:
    """
    Load and return the assessment catalogue.
    
    Args:
        force_reload: If True, reload from disk even if cached
        
    Returns:
        List of assessment dictionaries (copies, safe to use)
        
    Raises:
        CatalogueLoadError: If file is missing, malformed, or invalid
    """
    global _catalogue_cache
    
    if _catalogue_cache is not None and not force_reload:
        # Return deep copy to prevent mutation
        return [dict(a) for a in _catalogue_cache]
    
    if not _DATA_FILE.exists():
        raise CatalogueLoadError(f"Assessment data file not found: {_DATA_FILE}")
    
    try:
        with open(_DATA_FILE, "r", encoding="utf-8") as f:
            raw_data = json.load(f)
    except json.JSONDecodeError as e:
        raise CatalogueLoadError(f"Invalid JSON in assessment file: {e}")
    
    if not isinstance(raw_data, list):
        raise CatalogueLoadError("Assessment data must be a JSON array")
    
    if not raw_data:
        raise CatalogueLoadError("Assessment catalogue cannot be empty")
    
    # Validate and normalize each assessment
    validated = []
    seen_ids = set()
    
    for i, assessment in enumerate(raw_data):
        if not isinstance(assessment, dict):
            raise CatalogueLoadError(f"Assessment at index {i} must be an object")
        
        _validate_assessment(assessment, i)
        
        # Check for duplicate IDs
        aid = assessment["assessment_id"]
        if aid in seen_ids:
            raise CatalogueLoadError(f"Duplicate assessment_id: '{aid}'")
        seen_ids.add(aid)
        
        validated.append(_normalize_assessment(assessment))
    
    # Cache and return
    _catalogue_cache = validated
    return [dict(a) for a in _catalogue_cache]


def get_assessment_by_id(assessment_id: str) -> Optional[Assessment]:
    """
    Retrieve a single assessment by ID.
    
    Args:
        assessment_id: The assessment ID to look up
        
    Returns:
        Assessment dict or None if not found
    """
    catalogue = load_catalogue()
    for assessment in catalogue:
        if assessment["assessment_id"] == assessment_id:
            return assessment
    return None


def get_catalogue_size() -> int:
    """Return the total number of assessments in the catalogue."""
    return len(load_catalogue())
