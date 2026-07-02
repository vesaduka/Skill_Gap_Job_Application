from __future__ import annotations

import pytest

from backend.models.job_listing import JobListing
from backend.models.resume import Resume
from backend.services import matching_service
from backend.services.matching_service import (
    _calculate_precise_match,
    _merge_skills,
    _skill_coverage,
    calculate_batch_cosine_similarity,
)


def test_merge_skills_trims_deduplicates_and_sorts_case_insensitively():
    assert _merge_skills(
        [" Python ", "FastAPI", ""],
        ["python", " Docker", "fastapi"],
    ) == ["Docker", "fastapi", "python"]


def test_skill_coverage_handles_empty_partial_and_extra_gaps():
    assert _skill_coverage([], []) == 100.0
    assert _skill_coverage(["Python", "Docker", "Kubernetes"], ["Docker"]) == 66.67
    assert _skill_coverage(["Python"], ["Python", "Docker"]) == 0.0


def test_batch_cosine_similarity_returns_percent_scores():
    scores = calculate_batch_cosine_similarity(
        [1, 0, 0],
        [
            [1, 0, 0],
            [0, 1, 0],
            [1, 1, 0],
        ],
    )

    assert scores.tolist() == pytest.approx([100.0, 0.0, 70.71])


def test_batch_cosine_similarity_rejects_invalid_vectors():
    with pytest.raises(ValueError, match="matrix"):
        calculate_batch_cosine_similarity([[1, 0]], [[1, 0]])

    with pytest.raises(ValueError, match="dimensions"):
        calculate_batch_cosine_similarity([1, 0, 0], [[1, 0]])

    with pytest.raises(ValueError, match="zero vectors"):
        calculate_batch_cosine_similarity([1, 0], [[0, 0]])


def test_precise_match_combines_skill_coverage_and_semantic_score(monkeypatch):
    monkeypatch.setattr(matching_service, "extract_skills", lambda _text: [])
    resume = Resume(
        id="resume-1",
        candidate_id="candidate-1",
        file_path="cv.pdf",
        file_name="cv.pdf",
        parsed_skills=["Python", "FastAPI"],
        extracted_text="",
        semantic_vector=[1.0, 0.0],
    )
    job = JobListing(
        id="job-1",
        recruiter_id="recruiter-1",
        title="Backend Developer",
        description="Backend work",
        required_skills=["Python", "Docker"],
        semantic_vector=[1.0, 0.0],
    )

    result = _calculate_precise_match(resume, job, semantic_score=80)

    assert result == {
        "match_score": 59.0,
        "semantic_score": 80.0,
        "skill_match_score": 50.0,
        "skill_gaps": ["Docker"],
    }
