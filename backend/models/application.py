from __future__ import annotations

from enum import Enum

from sqlalchemy import DECIMAL, Enum as SqlEnum, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from sqlalchemy.sql.sqltypes import TIMESTAMP

from backend.database import Base


class AppStatusEnum(str, Enum):
    PENDING = "PENDING"
    REVIEWING = "REVIEWING"
    INTERVIEW = "INTERVIEW"
    REJECTED = "REJECTED"
    ACCEPTED = "ACCEPTED"


class Application(Base):
    __tablename__ = "applications"
    __table_args__ = (
        UniqueConstraint("candidate_id", "job_id", name="uq_applications_candidate_job"),
        UniqueConstraint("resume_id", "job_id", name="uq_applications_resume_job"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    candidate_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("candidates.user_id", ondelete="CASCADE"), nullable=False
    )
    resume_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False
    )
    job_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("job_listings.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[AppStatusEnum] = mapped_column(
        SqlEnum(AppStatusEnum), nullable=False, default=AppStatusEnum.PENDING
    )
    match_score_at_apply = mapped_column(DECIMAL(5, 2))
    application_date = mapped_column(
        TIMESTAMP, nullable=False, server_default=func.now()
    )
    updated_at = mapped_column(
        TIMESTAMP, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    candidate: Mapped["Candidate"] = relationship(back_populates="applications")
    resume: Mapped["Resume"] = relationship(back_populates="applications")
    job: Mapped["JobListing"] = relationship(back_populates="applications")
    skill_gaps: Mapped[list["SkillGap"]] = relationship(
        back_populates="application", cascade="all, delete-orphan"
    )
    status_history: Mapped[list["ApplicationStatusHistory"]] = relationship(
        back_populates="application", cascade="all, delete-orphan"
    )


class ApplicationStatusHistory(Base):
    __tablename__ = "application_status_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    application_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("applications.id", ondelete="CASCADE"), nullable=False
    )
    old_status: Mapped[AppStatusEnum | None] = mapped_column(SqlEnum(AppStatusEnum))
    new_status: Mapped[AppStatusEnum] = mapped_column(SqlEnum(AppStatusEnum), nullable=False)
    changed_at = mapped_column(TIMESTAMP, nullable=False, server_default=func.now())

    application: Mapped[Application] = relationship(back_populates="status_history")
