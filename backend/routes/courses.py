from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.dependencies.auth import get_current_user
from backend.models.user import User
from backend.schemas.course import CourseRecommendationResponse
from backend.services.recommendation_service import fetch_courses_for_skill


router = APIRouter(prefix="/api/skills", tags=["courses"])


@router.get("/{skill_name}/courses", response_model=list[CourseRecommendationResponse])
async def get_courses_for_skill(
    skill_name: str,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[CourseRecommendationResponse]:
    courses = await fetch_courses_for_skill(skill_name, db)
    return [CourseRecommendationResponse(**course) for course in courses]

