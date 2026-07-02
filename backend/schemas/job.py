from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field

from backend.models.job_listing import JobStatusEnum, PositionTypeEnum, WorkModeEnum


class JobCreateRequest(BaseModel):
    title: str = Field(min_length=2, max_length=180)
    description: str = Field(min_length=20)
    location: str | None = Field(default=None, max_length=120)
    work_mode: WorkModeEnum | None = None
    position_type: PositionTypeEnum | None = None
    required_skills: list[str] = Field(default_factory=list)
    deadline: date | None = None


class JobCreateResponse(BaseModel):
    job_id: str


class JobListItem(BaseModel):
    job_id: str
    title: str
    company: str
    location: str | None
    work_mode: WorkModeEnum | None
    position_type: PositionTypeEnum | None
    deadline: date | None
    status: JobStatusEnum


class JobDetailResponse(BaseModel):
    job_id: str
    title: str
    description: str
    required_skills: list[str]
    company: str
    location: str | None
    work_mode: WorkModeEnum | None
    position_type: PositionTypeEnum | None
    deadline: date | None
    status: JobStatusEnum


class JobUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=180)
    description: str | None = Field(default=None, min_length=20)
    location: str | None = Field(default=None, max_length=120)
    work_mode: WorkModeEnum | None = None
    position_type: PositionTypeEnum | None = None
    required_skills: list[str] | None = None
    deadline: date | None = None
    status: JobStatusEnum | None = None
