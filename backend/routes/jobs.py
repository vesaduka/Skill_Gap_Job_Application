from __future__ import annotations

from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.dependencies.auth import get_current_user, require_candidate, require_recruiter
from backend.models.job_listing import JobListing, JobStatusEnum, PositionTypeEnum, WorkModeEnum
from backend.models.match_cache import MatchCache
from backend.models.resume import Resume
from backend.models.user import Candidate, Recruiter, User
from backend.schemas.job import (
    JobCreateRequest,
    JobCreateResponse,
    JobDetailResponse,
    JobListItem,
    JobUpdateRequest,
)
from backend.schemas.matching import MatchScoreResponse, RankedApplicantResponse
from backend.services import ai_engine_service
from backend.services.matching_service import (
    get_match_score_and_gaps,
    get_ranked_applicants,
)


router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.post("", response_model=JobCreateResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    payload: JobCreateRequest,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> JobCreateResponse:
    skills = _job_skills(payload.title, payload.description, payload.required_skills)
    vector = ai_engine_service.generate_semantic_vector(
        _job_match_text(payload.title, payload.description, skills)
    )
    job = JobListing(
        id=str(uuid4()),
        recruiter_id=current_user.id,
        title=payload.title,
        description=payload.description,
        location=payload.location,
        work_mode=payload.work_mode,
        position_type=payload.position_type,
        required_skills=skills,
        semantic_vector=vector,
        deadline=payload.deadline,
        status=JobStatusEnum.OPEN,
        is_processed=True,
    )
    db.add(job)
    db.commit()
    return JobCreateResponse(job_id=job.id)


@router.get("", response_model=list[JobListItem])
def list_open_jobs(
    _: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[JobListItem]:
    rows = db.execute(
        select(JobListing, Recruiter)
        .join(Recruiter, JobListing.recruiter_id == Recruiter.user_id)
        .where(JobListing.status == JobStatusEnum.OPEN)
        .order_by(JobListing.created_at.desc())
    ).all()
    return [
        JobListItem(
            job_id=job.id,
            title=job.title,
            company=recruiter.company_name,
            location=job.location,
            work_mode=job.work_mode or _infer_work_mode(job.location),
            position_type=job.position_type or _infer_position_type(job.title),
            deadline=job.deadline,
            status=job.status,
        )
        for job, recruiter in rows
    ]


@router.get("/mine", response_model=list[JobListItem])
def list_my_jobs(
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> list[JobListItem]:
    rows = db.execute(
        select(JobListing, Recruiter)
        .join(Recruiter, JobListing.recruiter_id == Recruiter.user_id)
        .where(JobListing.recruiter_id == current_user.id)
        .order_by(JobListing.created_at.desc())
    ).all()
    return [
        JobListItem(
            job_id=job.id,
            title=job.title,
            company=recruiter.company_name,
            location=job.location,
            work_mode=job.work_mode or _infer_work_mode(job.location),
            position_type=job.position_type or _infer_position_type(job.title),
            deadline=job.deadline,
            status=job.status,
        )
        for job, recruiter in rows
    ]


@router.get("/{job_id}", response_model=JobDetailResponse)
def get_job(
    job_id: str,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobDetailResponse:
    row = db.execute(
        select(JobListing, Recruiter)
        .join(Recruiter, JobListing.recruiter_id == Recruiter.user_id)
        .where(JobListing.id == job_id)
    ).one_or_none()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    job, recruiter = row
    return _job_detail(job, recruiter)


@router.get("/{job_id}/match-score", response_model=MatchScoreResponse)
def get_job_match_score(
    job_id: str,
    current_user: User = Depends(require_candidate),
    db: Session = Depends(get_db),
) -> MatchScoreResponse:
    candidate = db.get(Candidate, current_user.id)
    if candidate is None or candidate.default_resume_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Candidate must upload a resume before matching",
        )
    resume = db.get(Resume, candidate.default_resume_id)
    if resume is None or not resume.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Candidate must upload a resume before matching",
        )
    try:
        result = get_match_score_and_gaps(candidate.default_resume_id, job_id, db)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    db.commit()
    return MatchScoreResponse(
        match_score=result["match_score"],
        skill_match_score=result["skill_match_score"],
        skill_gaps=result["skill_gaps"],
    )


@router.get("/{job_id}/applicants", response_model=list[RankedApplicantResponse])
def get_job_applicants(
    job_id: str,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> list[RankedApplicantResponse]:
    job = db.get(JobListing, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    if job.recruiter_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot view applicants for another recruiter's job listing",
        )
    try:
        applicants = get_ranked_applicants(job_id, db)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    db.commit()
    return [RankedApplicantResponse(**applicant) for applicant in applicants]


@router.patch("/{job_id}", response_model=JobDetailResponse)
def update_job(
    job_id: str,
    payload: JobUpdateRequest,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> JobDetailResponse:
    job = db.get(JobListing, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    if job.recruiter_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot update another recruiter's job listing",
        )

    should_invalidate_cache = False
    if payload.title is not None:
        job.title = payload.title
        should_invalidate_cache = True
    if payload.location is not None:
        job.location = payload.location
    if payload.work_mode is not None:
        job.work_mode = payload.work_mode
    if payload.position_type is not None:
        job.position_type = payload.position_type
    if payload.description is not None:
        job.description = payload.description
        should_invalidate_cache = True
    if payload.required_skills is not None:
        job.required_skills = _clean_skills(payload.required_skills)
        should_invalidate_cache = True
    if payload.deadline is not None:
        job.deadline = payload.deadline
    if payload.status is not None:
        job.status = payload.status

    if should_invalidate_cache:
        job.required_skills = _job_skills(
            job.title, job.description, job.required_skills or []
        )
        job.semantic_vector = ai_engine_service.generate_semantic_vector(
            _job_match_text(job.title, job.description, job.required_skills or [])
        )
        job.is_processed = True
        db.execute(
            delete(MatchCache)
            .where(MatchCache.job_id == job.id)
            .execution_options(synchronize_session=False)
        )

    recruiter = db.get(Recruiter, current_user.id)
    db.commit()
    db.refresh(job)
    return _job_detail(job, recruiter)


@router.delete("/{job_id}")
def delete_job(
    job_id: str,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    job = db.get(JobListing, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    if job.recruiter_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot delete another recruiter's job listing",
        )
    db.delete(job)
    db.commit()
    return {"message": "Job deleted"}


def _job_detail(job: JobListing, recruiter: Recruiter) -> JobDetailResponse:
    return JobDetailResponse(
        job_id=job.id,
        title=job.title,
        description=job.description,
        required_skills=job.required_skills or [],
        company=recruiter.company_name,
        location=job.location,
        work_mode=job.work_mode or _infer_work_mode(job.location),
        position_type=job.position_type or _infer_position_type(job.title),
        deadline=job.deadline,
        status=job.status,
    )


def _clean_skills(skills: list[str]) -> list[str]:
    return sorted({skill.strip() for skill in skills if skill.strip()}, key=str.lower)


def _job_skills(title: str, description: str, required_skills: list[str]) -> list[str]:
    text = "\n".join([title, description, *required_skills])
    return _clean_skills(ai_engine_service.extract_skills(text))


def _job_match_text(title: str, description: str, required_skills: list[str]) -> str:
    skill_text = ", ".join(required_skills)
    return f"{title}\n{description}\nRequired skills: {skill_text}".strip()


def _infer_work_mode(location: str | None) -> WorkModeEnum | None:
    value = (location or "").casefold()
    if "remote" in value:
        return WorkModeEnum.REMOTE
    if "hybrid" in value:
        return WorkModeEnum.HYBRID
    if value.strip():
        return WorkModeEnum.ON_SITE
    return None


def _infer_position_type(title: str) -> PositionTypeEnum | None:
    value = title.casefold()
    if "intern" in value:
        return PositionTypeEnum.INTERNSHIP
    if "part-time" in value or "part time" in value:
        return PositionTypeEnum.PART_TIME
    return PositionTypeEnum.FULL_TIME
