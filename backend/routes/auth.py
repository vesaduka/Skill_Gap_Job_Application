from __future__ import annotations

import shutil
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import ROOT_DIR, settings
from backend.database import get_db
from backend.dependencies.auth import (
    get_current_user,
    require_candidate,
    require_recruiter,
)
from backend.models.user import Candidate, Recruiter, RoleEnum, User
from backend.schemas.auth import (
    CurrentUserResponse,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    LoginResponse,
    ProfileResponse,
    ProfileUpdateRequest,
    RegisterRequest,
    RegisterResponse,
)
from backend.services.auth_service import (
    create_access_token,
    hash_password,
    verify_password,
)


router = APIRouter(prefix="/api/auth", tags=["auth"])

PROFILE_PICTURE_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> RegisterResponse:
    existing_user = db.scalar(select(User).where(User.email == payload.email))
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        )

    user = User(
        id=str(uuid4()),
        email=str(payload.email),
        password_hash=hash_password(payload.password),
        role=payload.role,
    )
    db.add(user)
    db.flush()

    if payload.role == RoleEnum.CANDIDATE:
        db.add(
            Candidate(
                user_id=user.id,
                first_name=payload.first_name or "",
                last_name=payload.last_name or "",
                city=payload.city,
                professional_title=payload.professional_title,
            )
        )
    else:
        db.add(
            Recruiter(
                user_id=user.id,
                company_name=payload.company_name or "",
                industry=payload.industry,
                company_description=payload.company_description,
            )
        )

    db.commit()
    return RegisterResponse(message="Registration successful")


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token = create_access_token({"sub": user.id, "role": user.role.value})
    return LoginResponse(access_token=token, token_type="bearer", role=user.role)


@router.post("/forgot-password", response_model=ForgotPasswordResponse)
def forgot_password(
    payload: ForgotPasswordRequest, db: Session = Depends(get_db)
) -> ForgotPasswordResponse:
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account found for this email",
        )

    user.password_hash = hash_password(payload.new_password)
    db.commit()
    return ForgotPasswordResponse(message="Password changed successfully")


@router.get("/me", response_model=CurrentUserResponse)
def me(user: User = Depends(get_current_user)) -> CurrentUserResponse:
    return CurrentUserResponse(id=user.id, email=user.email, role=user.role)


@router.get("/profile", response_model=ProfileResponse)
def get_profile(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> ProfileResponse:
    return _profile_response(user, db)


@router.patch("/profile", response_model=ProfileResponse)
def update_profile(
    payload: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileResponse:
    if payload.email is not None and payload.email != user.email:
        existing = db.scalar(select(User).where(User.email == payload.email))
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email is already registered",
            )
        user.email = str(payload.email)

    if user.role == RoleEnum.CANDIDATE:
        candidate = db.get(Candidate, user.id)
        if candidate is None:
            raise HTTPException(status_code=404, detail="Candidate profile not found")
        for field in ("first_name", "last_name", "city", "professional_title"):
            value = getattr(payload, field)
            if value is not None:
                setattr(candidate, field, value)
    else:
        recruiter = db.get(Recruiter, user.id)
        if recruiter is None:
            raise HTTPException(status_code=404, detail="Recruiter profile not found")
        for field in ("company_name", "industry", "company_description"):
            value = getattr(payload, field)
            if value is not None:
                setattr(recruiter, field, value)

    db.commit()
    db.refresh(user)
    return _profile_response(user, db)


@router.post("/profile-picture", response_model=ProfileResponse)
def upload_profile_picture(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileResponse:
    suffix = PROFILE_PICTURE_TYPES.get(file.content_type or "")
    if suffix is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only JPG, PNG, or WEBP profile pictures are supported",
        )

    upload_dir = _profile_picture_dir()
    upload_dir.mkdir(parents=True, exist_ok=True)
    if user.profile_picture_path:
        (ROOT_DIR / user.profile_picture_path).unlink(missing_ok=True)

    stored_path = upload_dir / f"{user.id}{suffix}"
    with stored_path.open("wb") as destination:
        shutil.copyfileobj(file.file, destination)

    user.profile_picture_path = stored_path.relative_to(ROOT_DIR).as_posix()
    db.commit()
    db.refresh(user)
    return _profile_response(user, db)


@router.get("/profile-picture/{user_id}")
def get_profile_picture(user_id: str, db: Session = Depends(get_db)) -> FileResponse:
    user = db.get(User, user_id)
    if user is None or not user.profile_picture_path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile picture not found")

    path = ROOT_DIR / user.profile_picture_path
    if not path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile picture not found")
    return FileResponse(path)


@router.get("/candidate-check", response_model=CurrentUserResponse)
def candidate_check(user: User = Depends(require_candidate)) -> CurrentUserResponse:
    return CurrentUserResponse(id=user.id, email=user.email, role=user.role)


@router.get("/recruiter-check", response_model=CurrentUserResponse)
def recruiter_check(user: User = Depends(require_recruiter)) -> CurrentUserResponse:
    return CurrentUserResponse(id=user.id, email=user.email, role=user.role)


def _profile_response(user: User, db: Session) -> ProfileResponse:
    picture_url = (
        f"/api/auth/profile-picture/{user.id}"
        if user.profile_picture_path
        else None
    )
    if user.role == RoleEnum.CANDIDATE:
        candidate = db.get(Candidate, user.id)
        return ProfileResponse(
            id=user.id,
            email=user.email,
            role=user.role,
            profile_picture_url=picture_url,
            first_name=candidate.first_name if candidate else None,
            last_name=candidate.last_name if candidate else None,
            city=candidate.city if candidate else None,
            professional_title=candidate.professional_title if candidate else None,
        )
    recruiter = db.get(Recruiter, user.id)
    return ProfileResponse(
        id=user.id,
        email=user.email,
        role=user.role,
        profile_picture_url=picture_url,
        company_name=recruiter.company_name if recruiter else None,
        industry=recruiter.industry if recruiter else None,
        company_description=recruiter.company_description if recruiter else None,
    )


def _profile_picture_dir() -> Path:
    configured = Path(settings.upload_dir)
    root = configured if configured.is_absolute() else ROOT_DIR / "backend" / configured
    return root / "profile_pictures"
