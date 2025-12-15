"""
SHL Assessment Recommendation Engine

A transparent, deterministic recommendation system for SHL assessments.
Designed for production use with explainable scoring and stable behavior.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError as PydanticValidationError

from app.api.routes import router
from app.data.catalogue import load_catalogue, CatalogueLoadError


# =============================================================================
# LIFESPAN HANDLER
# =============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan handler for startup/shutdown events.
    
    Validates catalogue on startup - fail fast if invalid.
    """
    # Startup
    try:
        catalogue = load_catalogue()
        print(f"✓ Loaded {len(catalogue)} assessments from catalogue")
    except CatalogueLoadError as e:
        print(f"✗ Failed to load catalogue: {e}")
        raise
    
    yield
    
    # Shutdown (nothing to clean up)


# =============================================================================
# APP INITIALIZATION
# =============================================================================

app = FastAPI(
    title="SHL Assessment Recommendation Engine",
    description="""
## Overview

A transparent, deterministic recommendation system for SHL assessments.

## Features

- **Skill Matching**: Normalized skill comparison with synonym support
- **Difficulty Alignment**: Experience-to-difficulty matrix matching
- **Time Constraints**: Duration-aware recommendations
- **Industry Fit**: Tiered industry matching logic
- **Explainability**: Every recommendation includes score breakdown and explanation

## Scoring Weights (Locked)

| Component | Weight |
|-----------|--------|
| Competency Match | 40% |
| Difficulty Fit | 20% |
| Time Fit | 20% |
| Industry Fit | 20% |

## Determinism

Same input always produces same output. Tie-breaking uses assessment ID (lexicographic).
    """,
    version="1.0.0",
    contact={
        "name": "SHL Research Team",
    },
    license_info={
        "name": "Proprietary",
    },
    lifespan=lifespan,
)

# =============================================================================
# MIDDLEWARE
# =============================================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# EXCEPTION HANDLERS
# =============================================================================

@app.exception_handler(PydanticValidationError)
async def pydantic_validation_exception_handler(request: Request, exc: PydanticValidationError):
    """Handle Pydantic validation errors with structured response."""
    errors = []
    for error in exc.errors():
        errors.append({
            "field": ".".join(str(loc) for loc in error["loc"]),
            "message": error["msg"],
            "type": error["type"]
        })
    
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Validation failed",
            "errors": errors
        }
    )


@app.exception_handler(CatalogueLoadError)
async def catalogue_exception_handler(request: Request, exc: CatalogueLoadError):
    """Handle catalogue loading errors."""
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Assessment catalogue unavailable",
            "error": str(exc)
        }
    )


# =============================================================================
# ROUTES
# =============================================================================

# Include API routes
app.include_router(router, prefix="/api/v1")


# Root endpoint
@app.get("/", tags=["System"])
def root():
    """Root endpoint with API information."""
    return {
        "name": "SHL Assessment Recommendation Engine",
        "version": "1.0.0",
        "documentation": "/docs",
        "health": "/api/v1/health"
    }
