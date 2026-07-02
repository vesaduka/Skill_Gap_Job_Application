from __future__ import annotations

import pytest
from pydantic import ValidationError

from backend.models.application import AppStatusEnum
from backend.models.job_listing import WorkModeEnum
from backend.models.user import RoleEnum
from backend.schemas.application import ApplicationStatusUpdateRequest
from backend.schemas.auth import RegisterRequest
from backend.schemas.job import JobCreateRequest


def test_candidate_registration_requires_first_and_last_name():
    with pytest.raises(ValidationError, match="first_name and last_name"):
        RegisterRequest(
            email="candidate@example.com",
            password="StrongPass123",
            role=RoleEnum.CANDIDATE,
        )


def test_recruiter_registration_requires_company_name():
    with pytest.raises(ValidationError, match="company_name"):
        RegisterRequest(
            email="recruiter@example.com",
            password="StrongPass123",
            role=RoleEnum.RECRUITER,
        )


def test_valid_registration_payloads_are_accepted():
    candidate = RegisterRequest(
        email="candidate@example.com",
        password="StrongPass123",
        role=RoleEnum.CANDIDATE,
        first_name="Test",
        last_name="Candidate",
    )
    recruiter = RegisterRequest(
        email="recruiter@example.com",
        password="StrongPass123",
        role=RoleEnum.RECRUITER,
        company_name="Test Company",
    )

    assert candidate.role == RoleEnum.CANDIDATE
    assert recruiter.role == RoleEnum.RECRUITER


def test_job_create_request_validates_title_and_description_lengths():
    with pytest.raises(ValidationError):
        JobCreateRequest(title="A", description="Too short")


def test_job_create_request_accepts_platform_fields():
    request = JobCreateRequest(
        title="Backend Developer",
        description="Build APIs with Python and FastAPI for internal products.",
        location="Tirana",
        work_mode=WorkModeEnum.HYBRID,
        required_skills=["Python", "FastAPI"],
    )

    assert request.work_mode == WorkModeEnum.HYBRID
    assert request.required_skills == ["Python", "FastAPI"]


def test_application_status_update_only_accepts_known_statuses():
    assert (
        ApplicationStatusUpdateRequest(status=AppStatusEnum.INTERVIEW).status
        == AppStatusEnum.INTERVIEW
    )
    with pytest.raises(ValidationError):
        ApplicationStatusUpdateRequest(status="UNKNOWN")
