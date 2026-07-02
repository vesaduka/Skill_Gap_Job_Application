from __future__ import annotations

import shutil
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from backend.config import ROOT_DIR, settings
from backend.database import get_db
from backend.dependencies.auth import get_current_user, require_candidate
from backend.models.application import Application
from backend.models.job_listing import JobListing
from backend.models.match_cache import MatchCache
from backend.models.resume import Resume
from backend.models.user import Candidate, User
from backend.schemas.resume import CurrentResumeResponse, ResumeDeleteResponse, ResumeUploadResponse
from backend.services import ai_engine_service


router = APIRouter(prefix="/api/resumes", tags=["resumes"])


@router.get("/current", response_model=CurrentResumeResponse | None)
def get_current_resume(
    current_user: User = Depends(require_candidate),
    db: Session = Depends(get_db),
) -> CurrentResumeResponse | None:
    candidate = db.get(Candidate, current_user.id)
    if candidate is None or candidate.default_resume_id is None:
        return None

    resume = db.get(Resume, candidate.default_resume_id)
    if resume is None or not resume.is_active:
        return None

    return _resume_response(resume)


@router.post(
    "/upload",
    response_model=ResumeUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(require_candidate),
    db: Session = Depends(get_db),
) -> ResumeUploadResponse:
    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only application/pdf uploads are supported",
        )

    active_resume = db.scalar(
        select(Resume).where(
            Resume.candidate_id == current_user.id,
            Resume.is_active.is_(True),
        )
    )
    if active_resume is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Delete your current CV before uploading another one",
        )

    upload_dir = _upload_dir()
    upload_dir.mkdir(parents=True, exist_ok=True)
    resume_id = str(uuid4())
    original_name = Path(file.filename or "resume.pdf").name
    stored_name = f"{resume_id}.pdf"
    stored_path = upload_dir / stored_name

    with stored_path.open("wb") as destination:
        shutil.copyfileobj(file.file, destination)

    relative_path = stored_path.relative_to(ROOT_DIR).as_posix()

    try:
        extracted_text = ai_engine_service.extract_text(str(stored_path))
        parsed_skills = ai_engine_service.extract_skills(extracted_text)
        semantic_vector = ai_engine_service.generate_semantic_vector(extracted_text)
    except Exception as exc:
        stored_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Could not process PDF: {exc}",
        ) from exc

    resume = Resume(
        id=resume_id,
        candidate_id=current_user.id,
        file_path=relative_path,
        file_name=original_name,
        extracted_text=extracted_text,
        parsed_skills=parsed_skills,
        semantic_vector=semantic_vector,
        is_processed=True,
        is_active=True,
    )
    db.add(resume)
    db.flush()

    candidate = db.get(Candidate, current_user.id)
    if candidate is not None:
        candidate.default_resume_id = resume_id

    db.commit()
    return ResumeUploadResponse(resume_id=resume_id, parsed_skills=parsed_skills)


@router.delete("/current", response_model=ResumeDeleteResponse)
def delete_current_resume(
    current_user: User = Depends(require_candidate),
    db: Session = Depends(get_db),
) -> ResumeDeleteResponse:
    candidate = db.get(Candidate, current_user.id)
    if candidate is None or candidate.default_resume_id is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No CV to delete")

    resume = db.get(Resume, candidate.default_resume_id)
    if resume is None or resume.candidate_id != current_user.id or not resume.is_active:
        candidate.default_resume_id = None
        db.commit()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No CV to delete")

    path = ROOT_DIR / resume.file_path
    candidate.default_resume_id = None
    db.flush()
    db.execute(
        delete(MatchCache)
        .where(MatchCache.resume_id == resume.id)
        .execution_options(synchronize_session=False)
    )
    has_applications = db.scalar(
        select(Application.id).where(Application.resume_id == resume.id).limit(1)
    )
    if has_applications:
        resume.is_active = False
    else:
        db.delete(resume)
    db.commit()
    if not has_applications:
        path.unlink(missing_ok=True)
    return ResumeDeleteResponse(message="CV deleted")


@router.get("/{resume_id}/download")
def download_resume(
    resume_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    resume = db.get(Resume, resume_id)
    if resume is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")

    allowed = resume.candidate_id == current_user.id
    if not allowed:
        allowed = db.scalar(
            select(Application.id)
            .join(JobListing, Application.job_id == JobListing.id)
            .where(
                Application.resume_id == resume_id,
                JobListing.recruiter_id == current_user.id,
            )
        ) is not None
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this CV",
        )

    path = ROOT_DIR / resume.file_path
    if not path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Stored CV file was not found",
        )
    return FileResponse(path, media_type="application/pdf", filename=resume.file_name)


def _resume_response(resume: Resume) -> CurrentResumeResponse:
    return CurrentResumeResponse(
        resume_id=resume.id,
        file_name=resume.file_name,
        parsed_skills=resume.parsed_skills or [],
        uploaded_at=resume.uploaded_at,
        download_url=f"/api/resumes/{resume.id}/download",
    )


def _upload_dir() -> Path:
    configured = Path(settings.upload_dir)
    if configured.is_absolute():
        return configured
    return ROOT_DIR / "backend" / configured
