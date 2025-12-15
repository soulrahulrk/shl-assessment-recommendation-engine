"""
API routes for the recommendation engine.

Design Decisions:
- Thin wrapper around core logic (no business logic here)
- All validation happens in Pydantic models or validators
- Error responses are structured and consistent
- Health check endpoint for operational monitoring
"""

from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import ValidationError as PydanticValidationError

from app.core.recommender import recommend_assessments, get_single_assessment_score
from app.data.catalogue import load_catalogue, get_catalogue_size, CatalogueLoadError
from app.models.request import RecommendationRequest
from app.models.response import RecommendationResponse, AssessmentRecommendation
from app.utils.validators import validate_top_n, ValidationError

# Create router
router = APIRouter()


# =============================================================================
# HEALTH CHECK
# =============================================================================

@router.get("/health", tags=["System"])
def health_check():
    """
    Health check endpoint.
    
    Returns basic system status and catalogue availability.
    """
    try:
        catalogue_size = get_catalogue_size()
        return {
            "status": "healthy",
            "catalogue_loaded": True,
            "assessment_count": catalogue_size
        }
    except CatalogueLoadError as e:
        return {
            "status": "degraded",
            "catalogue_loaded": False,
            "error": str(e)
        }


# =============================================================================
# RECOMMENDATION ENDPOINTS
# =============================================================================

@router.post(
    "/recommend",
    response_model=RecommendationResponse,
    tags=["Recommendations"],
    summary="Get assessment recommendations",
    description="Returns ranked assessment recommendations based on job role requirements."
)
def get_recommendations(
    request: RecommendationRequest,
    top_n: int = Query(
        default=5,
        ge=1,
        le=50,
        description="Number of recommendations to return (1-50)"
    )
) -> RecommendationResponse:
    """
    Generate assessment recommendations for a job role.
    
    The endpoint scores all assessments against the provided requirements
    and returns the top-N recommendations ranked by weighted score.
    
    Scoring weights (locked):
    - 40% Competency/skill match
    - 20% Difficulty fit
    - 20% Time fit
    - 20% Industry fit
    
    Args:
        request: Job role requirements (skills, experience, industry, time)
        top_n: Number of recommendations to return (default: 5)
        
    Returns:
        RecommendationResponse with ranked recommendations
        
    Raises:
        HTTPException 400: Invalid request parameters
        HTTPException 500: Internal server error
    """
    try:
        # Additional validation
        validate_top_n(top_n)
        
        # Generate recommendations
        response = recommend_assessments(request, top_n=top_n)
        
        return response
        
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except CatalogueLoadError as e:
        raise HTTPException(status_code=500, detail=f"Catalogue error: {str(e)}")
    except Exception as e:
        # Log unexpected errors in production
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


@router.post(
    "/recommend/{assessment_id}",
    response_model=AssessmentRecommendation,
    tags=["Recommendations"],
    summary="Score a specific assessment",
    description="Score a specific assessment against job requirements."
)
def score_specific_assessment(
    assessment_id: str,
    request: RecommendationRequest
) -> AssessmentRecommendation:
    """
    Score a specific assessment against job requirements.
    
    Useful for debugging or when a specific assessment needs to be evaluated.
    
    Args:
        assessment_id: ID of the assessment to score
        request: Job role requirements
        
    Returns:
        AssessmentRecommendation for the specific assessment
        
    Raises:
        HTTPException 404: Assessment not found
        HTTPException 400: Invalid request
    """
    try:
        return get_single_assessment_score(assessment_id, request)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


# =============================================================================
# CATALOGUE ENDPOINTS
# =============================================================================

@router.get(
    "/assessments",
    tags=["Catalogue"],
    summary="List all assessments",
    description="Returns the full assessment catalogue."
)
def list_assessments():
    """
    List all available assessments in the catalogue.
    
    Returns:
        List of all assessment objects
    """
    try:
        return {
            "assessments": load_catalogue(),
            "total": get_catalogue_size()
        }
    except CatalogueLoadError as e:
        raise HTTPException(status_code=500, detail=f"Catalogue error: {str(e)}")


@router.get(
    "/assessments/{assessment_id}",
    tags=["Catalogue"],
    summary="Get assessment by ID",
    description="Returns a single assessment by its ID."
)
def get_assessment(assessment_id: str):
    """
    Get a single assessment by ID.
    
    Args:
        assessment_id: Assessment ID to retrieve
        
    Returns:
        Assessment object
        
    Raises:
        HTTPException 404: Assessment not found
    """
    from app.data.catalogue import get_assessment_by_id
    
    assessment = get_assessment_by_id(assessment_id)
    if assessment is None:
        raise HTTPException(status_code=404, detail=f"Assessment not found: {assessment_id}")
    
    return assessment
