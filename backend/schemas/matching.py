from __future__ import annotations

from pydantic import BaseModel

from backend.models.application import AppStatusEnum


class MatchScoreResponse(BaseModel):
    match_score: float
    skill_match_score: float
    skill_gaps: list[str]


class RankedApplicantResponse(BaseModel):
    application_id: str
    candidate_id: str
    candidate_name: str
    candidate_email: str
    resume_id: str
    cv_url: str
    match_score: float
    skill_match_score: float
    skill_gaps: list[str]
    application_status: AppStatusEnum
