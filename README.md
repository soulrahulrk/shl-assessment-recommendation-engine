# SHL Assessment Recommendation Engine

A transparent, deterministic recommendation system for SHL assessments. Built for the Research Intern assessment.

## Overview

This system recommends SHL assessments based on job role requirements using a **transparent, explainable scoring model**. Every recommendation includes a score breakdown and human-readable explanation.

### Key Design Principles

| Principle | Implementation |
|-----------|----------------|
| **Determinism** | Same input always produces same output. Tie-breaking uses assessment ID. |
| **Transparency** | No black-box models. Scoring formula is explicit and locked. |
| **Explainability** | Every recommendation includes score breakdown and natural language explanation. |
| **Robustness** | Comprehensive input validation. Graceful handling of edge cases. |

---

## Scoring Formula (LOCKED)

```
Final Score = 0.4 × Competency Match
            + 0.2 × Difficulty Fit
            + 0.2 × Time Fit
            + 0.2 × Industry Fit
```

### Component Definitions

| Component | Formula | Range |
|-----------|---------|-------|
| **Competency Match** | `matched_skills / required_skills` | [0.0, 1.0] |
| **Difficulty Fit** | Experience-difficulty matrix lookup | [0.0, 1.0] |
| **Time Fit** | `1.0` if within limit, else `max_duration / actual_duration` | [0.0, 1.0] |
| **Industry Fit** | `1.0` exact match, `0.5` general, `0.0` no match | [0.0, 0.5, 1.0] |

### Difficulty Fit Matrix

| Experience | Easy | Medium | Hard |
|------------|------|--------|------|
| Entry | 1.0 | 0.5 | 0.0 |
| Mid | 0.5 | 1.0 | 0.5 |
| Senior | 0.0 | 0.5 | 1.0 |

---

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the Server

```bash
uvicorn app.main:app --reload
```

Server starts at `http://localhost:8000`

### 3. Test the API

```bash
curl -X POST "http://localhost:8000/api/v1/recommend" \
  -H "Content-Type: application/json" \
  -d '{
    "skills": ["python", "sql", "data_analysis"],
    "experience_level": "mid",
    "industry": "technology",
    "max_duration_minutes": 60
  }'
```

---

## API Reference

### Base URL
```
http://localhost:8000/api/v1
```

### Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check |
| `POST` | `/recommend` | Get recommendations |
| `POST` | `/recommend/{id}` | Score specific assessment |
| `GET` | `/assessments` | List all assessments |
| `GET` | `/assessments/{id}` | Get assessment by ID |

### Request Schema: `POST /recommend`

```json
{
  "skills": ["python", "sql", "data_analysis"],
  "experience_level": "mid",
  "industry": "technology",
  "max_duration_minutes": 60,
  "job_family": "data_analytics"  // optional
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `skills` | `string[]` | Yes | Required skills (1-20 items) |
| `experience_level` | `string` | Yes | `entry`, `mid`, or `senior` |
| `industry` | `string` | Yes | Target industry |
| `max_duration_minutes` | `integer` | Yes | Maximum duration (>0) |
| `job_family` | `string` | No | Job family for better matching |

### Query Parameters

| Parameter | Default | Range | Description |
|-----------|---------|-------|-------------|
| `top_n` | 5 | 1-50 | Number of recommendations |

### Response Schema

```json
{
  "recommendations": [
    {
      "assessment_id": "SHL-COD01",
      "name": "Coding Assessment - Python",
      "final_score": 0.85,
      "score_breakdown": {
        "competency_match": 0.75,
        "difficulty_fit": 0.5,
        "time_fit": 1.0,
        "industry_fit": 1.0
      },
      "explanation": "Overall fit: 85%. Good skill coverage (3/4 skills matched). Difficulty level (hard) is acceptable for mid-level candidates. Duration (60 min) fits within 60 min limit. Directly applicable to technology industry.",
      "duration_minutes": 60,
      "skills_measured": ["python", "problem_solving", "algorithms", "data_structures"]
    }
  ],
  "total_assessments_evaluated": 15,
  "request_summary": "Skills: python, sql, data_analysis | Level: mid | Industry: technology | Max duration: 60 min"
}
```

---

## Architecture

```
app/
├── main.py              # FastAPI application entry point
├── api/
│   └── routes.py        # API endpoint definitions (thin layer)
├── core/
│   ├── scorer.py        # Scoring logic (pure functions)
│   └── recommender.py   # Orchestration + explanation generation
├── models/
│   ├── request.py       # Input validation (Pydantic)
│   └── response.py      # Output schema (Pydantic)
├── data/
│   ├── catalogue.py     # Assessment loader
│   └── assessments.json # Assessment catalogue
└── utils/
    └── validators.py    # Additional validation utilities

tests/
├── test_scorer.py       # Unit tests for scoring
├── test_recommender.py  # Unit tests for recommendations
└── test_api.py          # Integration tests for API
```

### Design Rationale

| Layer | Responsibility | Why |
|-------|----------------|-----|
| `api/` | HTTP handling only | Easy to swap frameworks |
| `core/` | Business logic (pure functions) | Testable, no side effects |
| `models/` | Data contracts | Catches invalid input early |
| `data/` | Data access | Single source of truth |

---

## Running Tests

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_scorer.py

# Run with coverage
pytest --cov=app
```

### Test Coverage

| Module | Tests | Focus |
|--------|-------|-------|
| `test_scorer.py` | 25+ | Component scorers, edge cases, determinism |
| `test_recommender.py` | 20+ | Ranking, explanations, ordering stability |
| `test_api.py` | 30+ | Endpoints, validation, error handling |

---

## Skill Normalization

The system normalizes skill names to handle common variants:

| Input | Normalized |
|-------|-----------|
| `js` | `javascript` |
| `py` | `python` |
| `ml` | `machine_learning` |
| `ai` | `artificial_intelligence` |
| `stats` | `statistics` |

All skills are lowercased before matching.

---

## Error Handling

| HTTP Code | Condition |
|-----------|-----------|
| `200` | Successful request |
| `400` | Invalid parameters |
| `404` | Assessment not found |
| `422` | Validation error (malformed request) |
| `500` | Internal server error |

### Example Error Response

```json
{
  "detail": "Validation failed",
  "errors": [
    {
      "field": "skills",
      "message": "skills must contain at least one non-empty string",
      "type": "value_error"
    }
  ]
}
```

---

## Interactive Documentation

Once the server is running:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## Development

### Code Style

```bash
# Format code
black app/ tests/

# Sort imports
isort app/ tests/

# Type checking
mypy app/
```

### Adding New Assessments

Edit `app/data/assessments.json`. Required schema:

```json
{
  "assessment_id": "SHL-NEW01",
  "name": "New Assessment",
  "skills_measured": ["skill1", "skill2"],
  "difficulty_level": "easy|medium|hard",
  "duration_minutes": 30,
  "industries": ["general", "technology"],
  "job_families": ["software_development"],
  "description": "Human-readable description"
}
```

---

## Assumptions & Constraints

1. **No ML models**: Scoring is deterministic and rule-based
2. **Static catalogue**: Assessments loaded from JSON at startup
3. **English only**: No internationalization
4. **Single-tenant**: No user authentication or multi-tenancy
5. **Synchronous**: No async processing or background jobs

---

## License

Proprietary - SHL Research Internship Assessment
