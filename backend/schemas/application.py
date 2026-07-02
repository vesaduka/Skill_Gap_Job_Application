from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from backend.models.application import AppStatusEnum


class ApplicationCreateRequest(BaseModel):
    job_id: str
    resume_id: str | None = None


class ApplicationCreateResponse(BaseModel):
    application_id: str


class MyApplicationResponse(BaseModel):
    application_id: str
    job_id: str
    job_title: str
    company: str
    status: AppStatusEnum
    match_score_at_apply: float | None
    application_date: datetime


class ApplicationStatusUpdateRequest(BaseModel):
    status: AppStatusEnum


class ApplicationStatusUpdateResponse(BaseModel):
    application_id: str
    status: AppStatusEnum
