from __future__ import annotations

from datetime import date
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.dependencies.auth import require_candidate, require_recruiter
from backend.models.application import Application, ApplicationStatusHistory
from backend.models.job_listing import JobListing, JobStatusEnum
from backend.models.resume import Resume
from backend.models.skill_gap import SkillGap
from backend.models.user import Candidate, Recruiter, User
from backend.schemas.application import (
    ApplicationCreateRequest,
    ApplicationCreateResponse,
    ApplicationStatusUpdateRequest,
    ApplicationStatusUpdateResponse,
    MyApplicationResponse,
)
from backend.services.matching_service import get_match_score_and_gaps


router = APIRouter(prefix="/api/applications", tags=["applications"])


@router.post("", response_model=ApplicationCreateResponse, status_code=status.HTTP_201_CREATED)
def create_application(
    payload: ApplicationCreateRequest,
    current_user: User = Depends(require_candidate),
    db: Session = Depends(get_db),
) -> ApplicationCreateResponse:
    candidate = db.get(Candidate, current_user.id)
    resume_id = payload.resume_id or (candidate.default_resume_id if candidate else None)
    if resume_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Candidate must upload a resume before applying",
        )

    resume = db.get(Resume, resume_id)
    if resume is None or resume.candidate_id != current_user.id or not resume.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found for current candidate",
        )
    job = db.get(JobListing, payload.job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    if job.status != JobStatusEnum.OPEN:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This job is not open for applications",
        )
    if job.deadline is not None and job.deadline < date.today():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The application deadline has passed",
        )

    existing = db.scalar(
        select(Application).where(
            Application.candidate_id == current_user.id,
            Application.job_id == payload.job_id,
        )
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already applied for this job",
        )

    result = get_match_score_and_gaps(resume_id, payload.job_id, db)
    application = Application(
        id=str(uuid4()),
        candidate_id=current_user.id,
        resume_id=resume_id,
        job_id=payload.job_id,
        match_score_at_apply=result["match_score"],
    )
    db.add(application)
    db.flush()

    for missing_skill in result["skill_gaps"]:
        db.add(
            SkillGap(
                id=str(uuid4()),
                application_id=application.id,
                missing_skill_name=missing_skill,
            )
        )

    db.commit()
    return ApplicationCreateResponse(application_id=application.id)


@router.get("/me", response_model=list[MyApplicationResponse])
def list_my_applications(
    current_user: User = Depends(require_candidate),
    db: Session = Depends(get_db),
) -> list[MyApplicationResponse]:
    rows = db.execute(
        select(Application, JobListing, Recruiter)
        .join(JobListing, Application.job_id == JobListing.id)
        .join(Recruiter, JobListing.recruiter_id == Recruiter.user_id)
        .where(Application.candidate_id == current_user.id)
        .order_by(Application.application_date.desc())
    ).all()
    return [
        MyApplicationResponse(
            application_id=application.id,
            job_id=job.id,
            job_title=job.title,
            company=recruiter.company_name,
            status=application.status,
            match_score_at_apply=(
                float(application.match_score_at_apply)
                if application.match_score_at_apply is not None
                else None
            ),
            application_date=application.application_date,
        )
        for application, job, recruiter in rows
    ]


@router.patch(
    "/{application_id}/status",
    response_model=ApplicationStatusUpdateResponse,
)
def update_application_status(
    application_id: str,
    payload: ApplicationStatusUpdateRequest,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> ApplicationStatusUpdateResponse:
    row = db.execute(
        select(Application, JobListing)
        .join(JobListing, Application.job_id == JobListing.id)
        .where(Application.id == application_id)
    ).one_or_none()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Application not found"
        )
    application, job = row
    if job.recruiter_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot update applications for another recruiter's job",
        )

    old_status = application.status
    application.status = payload.status
    db.add(
        ApplicationStatusHistory(
            id=str(uuid4()),
            application_id=application.id,
            old_status=old_status,
            new_status=payload.status,
        )
    )
    db.commit()
    return ApplicationStatusUpdateResponse(
        application_id=application.id, status=application.status
    )
