from __future__ import annotations

from pydantic import BaseModel


class CourseRecommendationResponse(BaseModel):
    title: str
    url: str
    platform: str
    rating: float | None = None

