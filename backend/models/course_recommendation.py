from __future__ import annotations

from enum import Enum

from sqlalchemy import Enum as SqlEnum, String
from sqlalchemy.dialects.mysql import JSON
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from sqlalchemy.sql.sqltypes import TIMESTAMP

from backend.database import Base


class CourseSourceEnum(str, Enum):
    RAPIDAPI = "RAPIDAPI"
    LOCAL = "LOCAL"


class CourseRecommendation(Base):
    __tablename__ = "course_recommendations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    skill_name: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    source: Mapped[CourseSourceEnum] = mapped_column(
        SqlEnum(CourseSourceEnum), nullable=False, default=CourseSourceEnum.LOCAL
    )
    course_data: Mapped[dict] = mapped_column(JSON, nullable=False)
    updated_at = mapped_column(
        TIMESTAMP, nullable=False, server_default=func.now(), onupdate=func.now()
    )

