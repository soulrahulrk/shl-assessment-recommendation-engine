"""
Unit tests for the scorer module.

Test Strategy:
- Test each component scorer independently
- Test edge cases explicitly
- Verify determinism (same input → same output)
- Test the locked scoring weights
"""

import pytest
from app.core.scorer import (
    normalize_skill,
    normalize_skills,
    compute_competency_match,
    compute_difficulty_fit,
    compute_time_fit,
    compute_industry_fit,
    compute_final_score,
    score_assessment,
    WEIGHT_COMPETENCY,
    WEIGHT_DIFFICULTY,
    WEIGHT_TIME,
    WEIGHT_INDUSTRY,
    DIFFICULTY_FIT_MATRIX,
)


# =============================================================================
# WEIGHT CONSTANTS TESTS
# =============================================================================

class TestWeightConstants:
    """Verify scoring weights are locked to specification."""
    
    def test_competency_weight(self):
        assert WEIGHT_COMPETENCY == 0.4
    
    def test_difficulty_weight(self):
        assert WEIGHT_DIFFICULTY == 0.2
    
    def test_time_weight(self):
        assert WEIGHT_TIME == 0.2
    
    def test_industry_weight(self):
        assert WEIGHT_INDUSTRY == 0.2
    
    def test_weights_sum_to_one(self):
        total = WEIGHT_COMPETENCY + WEIGHT_DIFFICULTY + WEIGHT_TIME + WEIGHT_INDUSTRY
        assert total == 1.0


# =============================================================================
# SKILL NORMALIZATION TESTS
# =============================================================================

class TestSkillNormalization:
    """Test skill synonym normalization."""
    
    def test_normalize_known_synonym(self):
        assert normalize_skill("js") == "javascript"
        assert normalize_skill("py") == "python"
        assert normalize_skill("ml") == "machine_learning"
    
    def test_normalize_unknown_skill(self):
        """Unknown skills pass through unchanged."""
        assert normalize_skill("python") == "python"
        assert normalize_skill("data_analysis") == "data_analysis"
    
    def test_normalize_skills_list(self):
        skills = ["js", "python", "ml"]
        normalized = normalize_skills(skills)
        assert normalized == {"javascript", "python", "machine_learning"}
    
    def test_normalize_skills_removes_duplicates(self):
        skills = ["py", "python"]  # Both map to python
        normalized = normalize_skills(skills)
        assert normalized == {"python"}


# =============================================================================
# COMPETENCY MATCH TESTS
# =============================================================================

class TestCompetencyMatch:
    """Test skill/competency matching logic."""
    
    def test_perfect_match(self):
        """All required skills are measured by assessment."""
        required = ["python", "sql"]
        assessment = ["python", "sql", "statistics"]
        score = compute_competency_match(required, assessment)
        assert score == 1.0
    
    def test_partial_match(self):
        """Some required skills match."""
        required = ["python", "sql", "java"]
        assessment = ["python", "statistics"]
        score = compute_competency_match(required, assessment)
        assert score == pytest.approx(1/3)
    
    def test_no_match(self):
        """No skills overlap."""
        required = ["python", "sql"]
        assessment = ["leadership", "communication"]
        score = compute_competency_match(required, assessment)
        assert score == 0.0
    
    def test_empty_required_skills(self):
        """Edge case: empty required skills."""
        score = compute_competency_match([], ["python"])
        assert score == 0.0
    
    def test_synonym_matching(self):
        """Synonyms should be normalized and match."""
        required = ["js", "py"]  # javascript, python
        assessment = ["javascript", "python"]
        score = compute_competency_match(required, assessment)
        assert score == 1.0
    
    def test_determinism(self):
        """Same input must produce same output."""
        required = ["python", "sql", "data_analysis"]
        assessment = ["python", "statistics"]
        
        scores = [compute_competency_match(required, assessment) for _ in range(10)]
        assert all(s == scores[0] for s in scores)


# =============================================================================
# DIFFICULTY FIT TESTS
# =============================================================================

class TestDifficultyFit:
    """Test experience-difficulty alignment matrix."""
    
    @pytest.mark.parametrize("experience,difficulty,expected", [
        # Entry level
        ("entry", "easy", 1.0),
        ("entry", "medium", 0.5),
        ("entry", "hard", 0.0),
        # Mid level
        ("mid", "easy", 0.5),
        ("mid", "medium", 1.0),
        ("mid", "hard", 0.5),
        # Senior level
        ("senior", "easy", 0.0),
        ("senior", "medium", 0.5),
        ("senior", "hard", 1.0),
    ])
    def test_difficulty_matrix(self, experience, difficulty, expected):
        """Test all cells of the difficulty matrix."""
        score = compute_difficulty_fit(experience, difficulty)
        assert score == expected
    
    def test_case_insensitive(self):
        """Should handle case variations."""
        assert compute_difficulty_fit("Entry", "Easy") == 1.0
        assert compute_difficulty_fit("MID", "MEDIUM") == 1.0
    
    def test_invalid_experience(self):
        """Should raise on invalid experience level."""
        with pytest.raises(ValueError, match="Invalid experience_level"):
            compute_difficulty_fit("expert", "easy")
    
    def test_invalid_difficulty(self):
        """Should raise on invalid difficulty level."""
        with pytest.raises(ValueError, match="Invalid difficulty_level"):
            compute_difficulty_fit("mid", "extreme")


# =============================================================================
# TIME FIT TESTS
# =============================================================================

class TestTimeFit:
    """Test time/duration constraint scoring."""
    
    def test_within_limit(self):
        """Assessment fits within time limit."""
        assert compute_time_fit(60, 30) == 1.0
        assert compute_time_fit(60, 60) == 1.0
    
    def test_exceeds_limit(self):
        """Assessment exceeds time limit - penalized proportionally."""
        score = compute_time_fit(60, 90)
        assert score == pytest.approx(60/90)
    
    def test_double_duration(self):
        """Assessment is twice the allowed time."""
        score = compute_time_fit(30, 60)
        assert score == pytest.approx(0.5)
    
    def test_zero_max_duration(self):
        """Edge case: zero max duration."""
        assert compute_time_fit(0, 30) == 0.0
    
    def test_zero_assessment_duration(self):
        """Edge case: zero assessment duration."""
        assert compute_time_fit(60, 0) == 0.0
    
    def test_negative_values(self):
        """Edge case: negative values."""
        assert compute_time_fit(-10, 30) == 0.0
        assert compute_time_fit(60, -10) == 0.0


# =============================================================================
# INDUSTRY FIT TESTS
# =============================================================================

class TestIndustryFit:
    """Test industry matching logic."""
    
    def test_exact_match(self):
        """Target industry matches assessment industry."""
        score = compute_industry_fit("technology", ["technology", "finance"])
        assert score == 1.0
    
    def test_general_industry(self):
        """Assessment has general industry coverage."""
        score = compute_industry_fit("healthcare", ["general"])
        assert score == 0.5
    
    def test_no_match(self):
        """No industry overlap."""
        score = compute_industry_fit("healthcare", ["technology", "finance"])
        assert score == 0.0
    
    def test_exact_takes_precedence_over_general(self):
        """Exact match should return 1.0 even if general is present."""
        score = compute_industry_fit("technology", ["general", "technology"])
        assert score == 1.0
    
    def test_case_insensitive(self):
        """Should handle case variations."""
        assert compute_industry_fit("Technology", ["TECHNOLOGY"]) == 1.0
        assert compute_industry_fit("Healthcare", ["General"]) == 0.5


# =============================================================================
# FINAL SCORE TESTS
# =============================================================================

class TestFinalScore:
    """Test weighted final score computation."""
    
    def test_perfect_scores(self):
        """All components are perfect."""
        score = compute_final_score(1.0, 1.0, 1.0, 1.0)
        assert score == 1.0
    
    def test_zero_scores(self):
        """All components are zero."""
        score = compute_final_score(0.0, 0.0, 0.0, 0.0)
        assert score == 0.0
    
    def test_weighted_calculation(self):
        """Verify correct weighting."""
        # competency=1.0, others=0.0 → should be 0.4
        score = compute_final_score(1.0, 0.0, 0.0, 0.0)
        assert score == pytest.approx(0.4)
        
        # difficulty=1.0, others=0.0 → should be 0.2
        score = compute_final_score(0.0, 1.0, 0.0, 0.0)
        assert score == pytest.approx(0.2)
    
    def test_mixed_scores(self):
        """Mixed component scores."""
        # 0.4*0.5 + 0.2*1.0 + 0.2*0.75 + 0.2*0.5 = 0.2 + 0.2 + 0.15 + 0.1 = 0.65
        score = compute_final_score(0.5, 1.0, 0.75, 0.5)
        assert score == pytest.approx(0.65)


# =============================================================================
# FULL ASSESSMENT SCORING TESTS
# =============================================================================

class TestScoreAssessment:
    """Test complete assessment scoring."""
    
    @pytest.fixture
    def sample_assessment(self):
        return {
            "assessment_id": "TEST-001",
            "name": "Test Assessment",
            "skills_measured": ["python", "sql", "data_analysis"],
            "difficulty_level": "medium",
            "duration_minutes": 45,
            "industries": ["technology", "finance"],
            "job_families": ["data_analytics"],
            "description": "Test description"
        }
    
    def test_score_assessment_returns_all_components(self, sample_assessment):
        """Verify all score components are returned."""
        scores = score_assessment(
            required_skills=["python", "sql"],
            experience_level="mid",
            target_industry="technology",
            max_duration_minutes=60,
            assessment=sample_assessment
        )
        
        assert "competency_match" in scores
        assert "difficulty_fit" in scores
        assert "time_fit" in scores
        assert "industry_fit" in scores
        assert "final_score" in scores
    
    def test_score_assessment_values(self, sample_assessment):
        """Verify score calculations are correct."""
        scores = score_assessment(
            required_skills=["python", "sql"],
            experience_level="mid",
            target_industry="technology",
            max_duration_minutes=60,
            assessment=sample_assessment
        )
        
        # 2/2 required skills match
        assert scores["competency_match"] == 1.0
        # mid + medium = 1.0
        assert scores["difficulty_fit"] == 1.0
        # 45 <= 60, so 1.0
        assert scores["time_fit"] == 1.0
        # technology in assessment industries
        assert scores["industry_fit"] == 1.0
        # All perfect = 1.0
        assert scores["final_score"] == 1.0
    
    def test_determinism_full_scoring(self, sample_assessment):
        """Same assessment, same input → same scores."""
        kwargs = {
            "required_skills": ["python", "data_analysis", "ml"],
            "experience_level": "senior",
            "target_industry": "finance",
            "max_duration_minutes": 30,
            "assessment": sample_assessment
        }
        
        results = [score_assessment(**kwargs) for _ in range(10)]
        
        for r in results:
            assert r == results[0]
