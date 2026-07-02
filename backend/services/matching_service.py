from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.application import Application
from backend.models.job_listing import JobListing
from backend.models.match_cache import MatchCache
from backend.models.resume import Resume
from backend.models.user import Candidate, User
from backend.services.ai_engine_service import (
    calculate_cosine_similarity,
    calculate_skill_gaps,
    extract_skills,
)


def get_match_score_and_gaps(resume_id: str, job_id: str, db: Session) -> dict:
    cache = db.scalar(
        select(MatchCache).where(
            MatchCache.resume_id == resume_id,
            MatchCache.job_id == job_id,
        )
    )
    resume = db.get(Resume, resume_id)
    job = db.get(JobListing, job_id)
    if resume is None:
        raise ValueError("Resume not found")
    if job is None:
        raise ValueError("Job not found")
    if not resume.semantic_vector or not job.semantic_vector:
        raise ValueError("Resume and job must both have semantic vectors")

    if cache is not None:
        gaps = cache.skill_gap_json or []
        return {
            "match_score": _decimal_to_float(cache.match_score),
            "semantic_score": None,
            "skill_match_score": _skill_coverage(job.required_skills or [], gaps),
            "skill_gaps": gaps,
            "cache_hit": True,
        }

    result = _calculate_precise_match(resume, job)
    cache = MatchCache(
        id=str(uuid4()),
        resume_id=resume_id,
        job_id=job_id,
    )
    db.add(cache)
    cache.match_score = result["match_score"]
    cache.skill_gap_json = result["skill_gaps"]
    db.flush()
    return {**result, "cache_hit": False}


def calculate_batch_cosine_similarity(
    job_vec_1x384: list[float], cv_matrix_nx384: list[list[float]]
) -> np.ndarray:
    job_vec = np.asarray(job_vec_1x384, dtype=np.float32)
    cv_matrix = np.asarray(cv_matrix_nx384, dtype=np.float32)
    if cv_matrix.ndim != 2 or job_vec.ndim != 1:
        raise ValueError("Expected one job vector and a matrix of CV vectors")
    if cv_matrix.shape[1] != job_vec.shape[0]:
        raise ValueError("Vector dimensions do not match")

    denominator = np.linalg.norm(cv_matrix, axis=1) * np.linalg.norm(job_vec)
    if np.any(denominator == 0):
        raise ValueError("Cosine similarity is undefined for zero vectors")
    similarities = np.dot(cv_matrix, job_vec) / denominator
    return np.round(similarities * 100, 2)


def get_ranked_applicants(job_id: str, db: Session) -> list[dict]:
    job = db.get(JobListing, job_id)
    if job is None:
        raise ValueError("Job not found")
    if not job.semantic_vector:
        raise ValueError("Job must have a semantic vector")

    rows = db.execute(
        select(Application, Resume, Candidate, User)
        .join(Resume, Application.resume_id == Resume.id)
        .join(Candidate, Application.candidate_id == Candidate.user_id)
        .join(User, Candidate.user_id == User.id)
        .where(Application.job_id == job_id)
    ).all()

    existing_cache_by_resume = {
        cache.resume_id: cache
        for cache in db.scalars(select(MatchCache).where(MatchCache.job_id == job_id))
    }
    cache_by_resume = {}
    precise_results_by_resume = {}

    if rows:
        cv_matrix = [resume.semantic_vector for _, resume, _, _ in rows]
        semantic_scores = calculate_batch_cosine_similarity(job.semantic_vector, cv_matrix)
        for semantic_score, (_, resume, _, _) in zip(semantic_scores, rows):
            result = _calculate_precise_match(
                resume, job, semantic_score=float(semantic_score)
            )
            cache = existing_cache_by_resume.get(resume.id)
            if cache is None:
                cache = MatchCache(
                    id=str(uuid4()),
                    resume_id=resume.id,
                    job_id=job_id,
                )
                db.add(cache)
            cache.match_score = result["match_score"]
            cache.skill_gap_json = result["skill_gaps"]
            cache_by_resume[resume.id] = cache
            precise_results_by_resume[resume.id] = result
        db.flush()

    applicants = []
    for application, resume, candidate, user in rows:
        cache = cache_by_resume[resume.id]
        precise_result = precise_results_by_resume.get(resume.id)
        if precise_result is None:
            precise_result = _calculate_precise_match(resume, job)
        applicants.append(
            {
                "application_id": application.id,
                "candidate_id": candidate.user_id,
                "candidate_name": f"{candidate.first_name} {candidate.last_name}".strip(),
                "candidate_email": user.email,
                "resume_id": resume.id,
                "cv_url": f"/api/resumes/{resume.id}/download",
                "match_score": precise_result["match_score"],
                "skill_match_score": precise_result["skill_match_score"],
                "skill_gaps": precise_result["skill_gaps"],
                "application_status": application.status.value,
            }
        )

    return sorted(applicants, key=lambda item: item["match_score"], reverse=True)


def _decimal_to_float(value: Decimal | float) -> float:
    return round(float(value), 2)


def _calculate_precise_match(
    resume: Resume, job: JobListing, semantic_score: float | None = None
) -> dict:
    semantic = (
        round(float(semantic_score), 2)
        if semantic_score is not None
        else calculate_cosine_similarity(resume.semantic_vector or [], job.semantic_vector or [])
    )
    job_skills = _job_skill_set(job)
    resume_skills = _resume_skill_set(resume)
    gaps = calculate_skill_gaps(job_skills, resume_skills)
    coverage = _skill_coverage(job_skills, gaps)
    score = round((coverage * 0.7) + (semantic * 0.3), 2)
    return {
        "match_score": score,
        "semantic_score": semantic,
        "skill_match_score": coverage,
        "skill_gaps": gaps,
    }


def _job_skill_set(job: JobListing) -> list[str]:
    return _merge_skills(
        job.required_skills or [],
        extract_skills(f"{job.title}\n{job.description}"),
    )


def _resume_skill_set(resume: Resume) -> list[str]:
    return _merge_skills(
        resume.parsed_skills or [],
        extract_skills(resume.extracted_text or ""),
    )


def _merge_skills(*groups: list[str] | tuple[str, ...]) -> list[str]:
    skills: dict[str, str] = {}
    for group in groups:
        for skill in group:
            cleaned = skill.strip()
            if cleaned:
                skills[" ".join(cleaned.casefold().split())] = cleaned
    return sorted(skills.values(), key=str.lower)


def _skill_coverage(required_skills: list[str], gaps: list[str]) -> float:
    if not required_skills:
        return 100.0
    matched = max(len(required_skills) - len(gaps), 0)
    return round((matched / len(required_skills)) * 100, 2)
