from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class CurrentResumeResponse(BaseModel):
    resume_id: str
    file_name: str
    parsed_skills: list[str]
    uploaded_at: datetime
    download_url: str


class ResumeUploadResponse(BaseModel):
    resume_id: str
    parsed_skills: list[str]


class ResumeDeleteResponse(BaseModel):
    message: str
