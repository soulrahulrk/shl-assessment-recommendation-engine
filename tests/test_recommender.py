"""
Unit tests for the recommender module.

Test Strategy:
- Test ranking determinism
- Test explanation generation
- Test edge cases (empty results, single result)
- Test ordering stability
"""

import pytest
from app.core.recommender import (
    recommend_assessments,
    get_single_assessment_score,
    generate_explanation,
)
from app.models.request import RecommendationRequest, ExperienceLevel


# =============================================================================
# FIXTURES
# =============================================================================

@pytest.fixture
def basic_request():
    """Basic recommendation request for testing."""
    return RecommendationRequest(
        skills=["python", "sql", "data_analysis"],
        experience_level=ExperienceLevel.MID,
        industry="technology",
        max_duration_minutes=60
    )


@pytest.fixture
def entry_level_request():
    """Entry-level request for testing."""
    return RecommendationRequest(
        skills=["communication", "customer_service"],
        experience_level=ExperienceLevel.ENTRY,
        industry="retail",
        max_duration_minutes=45
    )


# =============================================================================
# RECOMMENDATION TESTS
# =============================================================================

class TestRecommendAssessments:
    """Test the main recommendation function."""
    
    def test_returns_response_model(self, basic_request):
        """Should return a RecommendationResponse."""
        from app.models.response import RecommendationResponse
        
        response = recommend_assessments(basic_request, top_n=5)
        assert isinstance(response, RecommendationResponse)
    
    def test_respects_top_n(self, basic_request):
        """Should return at most top_n recommendations."""
        response = recommend_assessments(basic_request, top_n=3)
        assert len(response.recommendations) <= 3
    
    def test_recommendations_have_required_fields(self, basic_request):
        """Each recommendation should have all required fields."""
        response = recommend_assessments(basic_request, top_n=5)
        
        for rec in response.recommendations:
            assert rec.assessment_id is not None
            assert rec.name is not None
            assert 0.0 <= rec.final_score <= 1.0
            assert rec.score_breakdown is not None
            assert rec.explanation is not None
            assert len(rec.explanation) > 0
            assert rec.duration_minutes > 0
            assert len(rec.skills_measured) > 0
    
    def test_score_breakdown_is_complete(self, basic_request):
        """Score breakdown should have all four components."""
        response = recommend_assessments(basic_request, top_n=5)
        
        for rec in response.recommendations:
            breakdown = rec.score_breakdown
            assert 0.0 <= breakdown.competency_match <= 1.0
            assert 0.0 <= breakdown.difficulty_fit <= 1.0
            assert 0.0 <= breakdown.time_fit <= 1.0
            assert 0.0 <= breakdown.industry_fit <= 1.0
    
    def test_results_sorted_by_score_descending(self, basic_request):
        """Recommendations should be sorted by final_score descending."""
        response = recommend_assessments(basic_request, top_n=10)
        
        scores = [rec.final_score for rec in response.recommendations]
        assert scores == sorted(scores, reverse=True)
    
    def test_request_summary_included(self, basic_request):
        """Response should include request summary."""
        response = recommend_assessments(basic_request, top_n=5)
        
        assert "python" in response.request_summary.lower()
        assert "mid" in response.request_summary.lower()
        assert "technology" in response.request_summary.lower()
    
    def test_total_count_is_accurate(self, basic_request):
        """Total count should reflect full catalogue size."""
        response = recommend_assessments(basic_request, top_n=5)
        
        assert response.total_assessments_evaluated > 0
        assert response.total_assessments_evaluated >= len(response.recommendations)


# =============================================================================
# DETERMINISM TESTS (CRITICAL)
# =============================================================================

class TestDeterminism:
    """Verify deterministic behavior - same input must produce same output."""
    
    def test_ordering_is_deterministic(self, basic_request):
        """Same request should produce same ordering every time."""
        results = [recommend_assessments(basic_request, top_n=10) for _ in range(5)]
        
        # Extract ordered IDs
        orderings = [
            [rec.assessment_id for rec in r.recommendations]
            for r in results
        ]
        
        # All orderings must be identical
        for ordering in orderings:
            assert ordering == orderings[0]
    
    def test_scores_are_deterministic(self, basic_request):
        """Same request should produce same scores every time."""
        results = [recommend_assessments(basic_request, top_n=10) for _ in range(5)]
        
        # Extract scores
        score_lists = [
            [rec.final_score for rec in r.recommendations]
            for r in results
        ]
        
        for scores in score_lists:
            assert scores == score_lists[0]
    
    def test_tie_breaking_uses_assessment_id(self):
        """When scores are equal, assessment_id should determine order."""
        # Create request that might produce ties
        request = RecommendationRequest(
            skills=["general_skill"],  # Unlikely to match anything specific
            experience_level=ExperienceLevel.MID,
            industry="general",
            max_duration_minutes=120
        )
        
        response = recommend_assessments(request, top_n=15)
        
        # Find any tied scores
        for i in range(len(response.recommendations) - 1):
            curr = response.recommendations[i]
            next_rec = response.recommendations[i + 1]
            
            if curr.final_score == next_rec.final_score:
                # Tie-breaker: assessment_id ascending
                assert curr.assessment_id < next_rec.assessment_id


# =============================================================================
# SINGLE ASSESSMENT SCORING TESTS
# =============================================================================

class TestSingleAssessmentScore:
    """Test scoring a specific assessment."""
    
    def test_valid_assessment_id(self, basic_request):
        """Should return score for valid assessment ID."""
        # Use a known ID from the catalogue
        rec = get_single_assessment_score("SHL-COD01", basic_request)
        
        assert rec.assessment_id == "SHL-COD01"
        assert rec.final_score >= 0.0
        assert rec.explanation is not None
    
    def test_invalid_assessment_id(self, basic_request):
        """Should raise ValueError for unknown assessment ID."""
        with pytest.raises(ValueError, match="not found"):
            get_single_assessment_score("INVALID-999", basic_request)


# =============================================================================
# EXPLANATION TESTS
# =============================================================================

class TestExplanationGeneration:
    """Test human-readable explanation generation."""
    
    def test_explanation_mentions_score(self):
        """Explanation should include the overall score."""
        scores = {
            "competency_match": 0.67,
            "difficulty_fit": 1.0,
            "time_fit": 1.0,
            "industry_fit": 1.0,
            "final_score": 0.87
        }
        
        explanation = generate_explanation(
            scores=scores,
            required_skills=["python", "sql", "java"],
            assessment_skills=["python", "sql"],
            experience_level="mid",
            difficulty_level="medium",
            max_duration=60,
            actual_duration=45,
            target_industry="technology"
        )
        
        assert "87%" in explanation or "Overall fit" in explanation
    
    def test_explanation_mentions_skill_match(self):
        """Explanation should describe skill matching."""
        scores = {
            "competency_match": 0.5,
            "difficulty_fit": 1.0,
            "time_fit": 1.0,
            "industry_fit": 1.0,
            "final_score": 0.8
        }
        
        explanation = generate_explanation(
            scores=scores,
            required_skills=["python", "sql"],
            assessment_skills=["python"],
            experience_level="mid",
            difficulty_level="medium",
            max_duration=60,
            actual_duration=45,
            target_industry="technology"
        )
        
        assert "skill" in explanation.lower()
    
    def test_explanation_is_not_empty(self, basic_request):
        """Explanations should never be empty."""
        response = recommend_assessments(basic_request, top_n=10)
        
        for rec in response.recommendations:
            assert rec.explanation is not None
            assert len(rec.explanation.strip()) > 0


# =============================================================================
# EDGE CASE TESTS
# =============================================================================

class TestEdgeCases:
    """Test edge cases and boundary conditions."""
    
    def test_single_skill_request(self):
        """Request with single skill should work."""
        request = RecommendationRequest(
            skills=["python"],
            experience_level=ExperienceLevel.SENIOR,
            industry="technology",
            max_duration_minutes=60
        )
        
        response = recommend_assessments(request, top_n=5)
        assert len(response.recommendations) > 0
    
    def test_very_short_time_constraint(self):
        """Very short time should still return results (penalized)."""
        request = RecommendationRequest(
            skills=["python"],
            experience_level=ExperienceLevel.MID,
            industry="technology",
            max_duration_minutes=10  # Very short
        )
        
        response = recommend_assessments(request, top_n=5)
        # Should still have results, but with time penalties
        assert len(response.recommendations) > 0
    
    def test_obscure_industry(self):
        """Uncommon industry should still return results."""
        request = RecommendationRequest(
            skills=["communication"],
            experience_level=ExperienceLevel.ENTRY,
            industry="aerospace",  # Not in most assessments
            max_duration_minutes=60
        )
        
        response = recommend_assessments(request, top_n=5)
        assert len(response.recommendations) > 0
    
    def test_top_n_larger_than_catalogue(self):
        """Requesting more than available should return all."""
        request = RecommendationRequest(
            skills=["python"],
            experience_level=ExperienceLevel.MID,
            industry="technology",
            max_duration_minutes=120
        )
        
        response = recommend_assessments(request, top_n=1000)
        # Should return all assessments, not error
        assert response.total_assessments_evaluated >= len(response.recommendations)
    
    def test_synonym_skills(self):
        """Skills with synonyms should match correctly."""
        request = RecommendationRequest(
            skills=["js", "py"],  # Synonyms for javascript, python
            experience_level=ExperienceLevel.MID,
            industry="technology",
            max_duration_minutes=60
        )
        
        response = recommend_assessments(request, top_n=10)
        
        # Should match assessments measuring javascript and python
        all_skills = []
        for rec in response.recommendations:
            all_skills.extend(rec.skills_measured)
        
        # At least one recommendation should have python or javascript
        assert any("python" in s or "javascript" in s for s in all_skills)
