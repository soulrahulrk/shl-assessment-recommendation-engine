"""
Integration tests for the FastAPI endpoints.

Test Strategy:
- Test all endpoints with valid input
- Test error handling with invalid input
- Test response structure compliance
- Test HTTP status codes
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app


# =============================================================================
# FIXTURES
# =============================================================================

@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def valid_request_body():
    """Valid recommendation request body."""
    return {
        "skills": ["python", "sql", "data_analysis"],
        "experience_level": "mid",
        "industry": "technology",
        "max_duration_minutes": 60
    }


# =============================================================================
# HEALTH CHECK TESTS
# =============================================================================

class TestHealthCheck:
    """Test health check endpoint."""
    
    def test_health_returns_200(self, client):
        response = client.get("/api/v1/health")
        assert response.status_code == 200
    
    def test_health_response_structure(self, client):
        response = client.get("/api/v1/health")
        data = response.json()
        
        assert "status" in data
        assert "catalogue_loaded" in data
        assert data["status"] == "healthy"
        assert data["catalogue_loaded"] is True


# =============================================================================
# ROOT ENDPOINT TESTS
# =============================================================================

class TestRootEndpoint:
    """Test root endpoint."""
    
    def test_root_returns_200(self, client):
        response = client.get("/")
        assert response.status_code == 200
    
    def test_root_response_structure(self, client):
        response = client.get("/")
        data = response.json()
        
        assert "name" in data
        assert "version" in data
        assert "documentation" in data


# =============================================================================
# RECOMMENDATION ENDPOINT TESTS
# =============================================================================

class TestRecommendEndpoint:
    """Test POST /recommend endpoint."""
    
    def test_valid_request_returns_200(self, client, valid_request_body):
        response = client.post("/api/v1/recommend", json=valid_request_body)
        assert response.status_code == 200
    
    def test_response_structure(self, client, valid_request_body):
        response = client.post("/api/v1/recommend", json=valid_request_body)
        data = response.json()
        
        assert "recommendations" in data
        assert "total_assessments_evaluated" in data
        assert "request_summary" in data
        assert isinstance(data["recommendations"], list)
    
    def test_recommendation_item_structure(self, client, valid_request_body):
        response = client.post("/api/v1/recommend", json=valid_request_body)
        data = response.json()
        
        if data["recommendations"]:
            rec = data["recommendations"][0]
            assert "assessment_id" in rec
            assert "name" in rec
            assert "final_score" in rec
            assert "score_breakdown" in rec
            assert "explanation" in rec
            assert "duration_minutes" in rec
            assert "skills_measured" in rec
    
    def test_score_breakdown_structure(self, client, valid_request_body):
        response = client.post("/api/v1/recommend", json=valid_request_body)
        data = response.json()
        
        if data["recommendations"]:
            breakdown = data["recommendations"][0]["score_breakdown"]
            assert "competency_match" in breakdown
            assert "difficulty_fit" in breakdown
            assert "time_fit" in breakdown
            assert "industry_fit" in breakdown
    
    def test_custom_top_n(self, client, valid_request_body):
        response = client.post("/api/v1/recommend?top_n=3", json=valid_request_body)
        data = response.json()
        
        assert response.status_code == 200
        assert len(data["recommendations"]) <= 3
    
    def test_results_sorted_descending(self, client, valid_request_body):
        response = client.post("/api/v1/recommend?top_n=10", json=valid_request_body)
        data = response.json()
        
        scores = [rec["final_score"] for rec in data["recommendations"]]
        assert scores == sorted(scores, reverse=True)


# =============================================================================
# INPUT VALIDATION TESTS
# =============================================================================

class TestInputValidation:
    """Test input validation and error handling."""
    
    def test_missing_skills(self, client):
        body = {
            "experience_level": "mid",
            "industry": "technology",
            "max_duration_minutes": 60
        }
        response = client.post("/api/v1/recommend", json=body)
        assert response.status_code == 422
    
    def test_empty_skills_list(self, client):
        body = {
            "skills": [],
            "experience_level": "mid",
            "industry": "technology",
            "max_duration_minutes": 60
        }
        response = client.post("/api/v1/recommend", json=body)
        assert response.status_code == 422
    
    def test_invalid_experience_level(self, client):
        body = {
            "skills": ["python"],
            "experience_level": "expert",  # Invalid
            "industry": "technology",
            "max_duration_minutes": 60
        }
        response = client.post("/api/v1/recommend", json=body)
        assert response.status_code == 422
    
    def test_negative_duration(self, client):
        body = {
            "skills": ["python"],
            "experience_level": "mid",
            "industry": "technology",
            "max_duration_minutes": -10  # Invalid
        }
        response = client.post("/api/v1/recommend", json=body)
        assert response.status_code == 422
    
    def test_zero_duration(self, client):
        body = {
            "skills": ["python"],
            "experience_level": "mid",
            "industry": "technology",
            "max_duration_minutes": 0  # Invalid
        }
        response = client.post("/api/v1/recommend", json=body)
        assert response.status_code == 422
    
    def test_missing_industry(self, client):
        body = {
            "skills": ["python"],
            "experience_level": "mid",
            "max_duration_minutes": 60
        }
        response = client.post("/api/v1/recommend", json=body)
        assert response.status_code == 422
    
    def test_empty_industry(self, client):
        body = {
            "skills": ["python"],
            "experience_level": "mid",
            "industry": "",  # Invalid
            "max_duration_minutes": 60
        }
        response = client.post("/api/v1/recommend", json=body)
        assert response.status_code == 422
    
    def test_invalid_top_n_too_low(self, client, valid_request_body):
        response = client.post("/api/v1/recommend?top_n=0", json=valid_request_body)
        assert response.status_code == 422
    
    def test_invalid_top_n_too_high(self, client, valid_request_body):
        response = client.post("/api/v1/recommend?top_n=100", json=valid_request_body)
        assert response.status_code == 422
    
    def test_malformed_json(self, client):
        response = client.post(
            "/api/v1/recommend",
            content="not valid json",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 422
    
    def test_skills_with_only_whitespace(self, client):
        body = {
            "skills": ["   ", "  "],  # Only whitespace
            "experience_level": "mid",
            "industry": "technology",
            "max_duration_minutes": 60
        }
        response = client.post("/api/v1/recommend", json=body)
        assert response.status_code == 422


# =============================================================================
# CATALOGUE ENDPOINT TESTS
# =============================================================================

class TestCatalogueEndpoints:
    """Test catalogue browsing endpoints."""
    
    def test_list_assessments(self, client):
        response = client.get("/api/v1/assessments")
        assert response.status_code == 200
        
        data = response.json()
        assert "assessments" in data
        assert "total" in data
        assert len(data["assessments"]) > 0
    
    def test_get_assessment_by_id_valid(self, client):
        response = client.get("/api/v1/assessments/SHL-COD01")
        assert response.status_code == 200
        
        data = response.json()
        assert data["assessment_id"] == "SHL-COD01"
    
    def test_get_assessment_by_id_not_found(self, client):
        response = client.get("/api/v1/assessments/INVALID-999")
        assert response.status_code == 404


# =============================================================================
# SINGLE ASSESSMENT SCORING ENDPOINT TESTS
# =============================================================================

class TestSingleAssessmentEndpoint:
    """Test POST /recommend/{assessment_id} endpoint."""
    
    def test_valid_assessment_id(self, client, valid_request_body):
        response = client.post(
            "/api/v1/recommend/SHL-COD01",
            json=valid_request_body
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["assessment_id"] == "SHL-COD01"
        assert "final_score" in data
        assert "explanation" in data
    
    def test_invalid_assessment_id(self, client, valid_request_body):
        response = client.post(
            "/api/v1/recommend/INVALID-999",
            json=valid_request_body
        )
        assert response.status_code == 404


# =============================================================================
# DETERMINISM TESTS (API LEVEL)
# =============================================================================

class TestAPIDeterminism:
    """Test deterministic behavior at API level."""
    
    def test_same_request_same_response(self, client, valid_request_body):
        """Same request should produce identical response."""
        responses = [
            client.post("/api/v1/recommend", json=valid_request_body).json()
            for _ in range(5)
        ]
        
        # Compare recommendations
        for resp in responses:
            assert resp["recommendations"] == responses[0]["recommendations"]
    
    def test_ordering_stability_across_requests(self, client, valid_request_body):
        """Order should be stable across multiple requests."""
        responses = [
            client.post("/api/v1/recommend?top_n=10", json=valid_request_body).json()
            for _ in range(5)
        ]
        
        orderings = [
            [rec["assessment_id"] for rec in r["recommendations"]]
            for r in responses
        ]
        
        for ordering in orderings:
            assert ordering == orderings[0]
