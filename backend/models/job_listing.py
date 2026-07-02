from __future__ import annotations

from enum import Enum

from sqlalchemy import Boolean, Date, Enum as SqlEnum, ForeignKey, String
from sqlalchemy.dialects.mysql import JSON, LONGTEXT
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from sqlalchemy.sql.sqltypes import TIMESTAMP

from backend.database import Base


class JobStatusEnum(str, Enum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    DRAFT = "DRAFT"


class WorkModeEnum(str, Enum):
    REMOTE = "REMOTE"
    HYBRID = "HYBRID"
    ON_SITE = "ON_SITE"


class PositionTypeEnum(str, Enum):
    INTERNSHIP = "INTERNSHIP"
    FULL_TIME = "FULL_TIME"
    PART_TIME = "PART_TIME"


class JobListing(Base):
    __tablename__ = "job_listings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    recruiter_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("recruiters.user_id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str] = mapped_column(LONGTEXT, nullable=False)
    location: Mapped[str | None] = mapped_column(String(120))
    work_mode: Mapped[WorkModeEnum | None] = mapped_column(SqlEnum(WorkModeEnum))
    position_type: Mapped[PositionTypeEnum | None] = mapped_column(SqlEnum(PositionTypeEnum))
    required_skills: Mapped[list[str] | None] = mapped_column(JSON)
    semantic_vector: Mapped[list[float] | None] = mapped_column(JSON)
    deadline = mapped_column(Date)
    status: Mapped[JobStatusEnum] = mapped_column(
        SqlEnum(JobStatusEnum), nullable=False, default=JobStatusEnum.DRAFT
    )
    is_processed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at = mapped_column(TIMESTAMP, nullable=False, server_default=func.now())
    updated_at = mapped_column(
        TIMESTAMP, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    recruiter: Mapped["Recruiter"] = relationship(back_populates="job_listings")
    applications: Mapped[list["Application"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )
    match_cache_entries: Mapped[list["MatchCache"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )
