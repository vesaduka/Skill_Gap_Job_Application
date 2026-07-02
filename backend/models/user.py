from __future__ import annotations

from enum import Enum

from sqlalchemy import Boolean, Enum as SqlEnum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from sqlalchemy.sql.sqltypes import TIMESTAMP

from backend.database import Base


class RoleEnum(str, Enum):
    CANDIDATE = "CANDIDATE"
    RECRUITER = "RECRUITER"


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[RoleEnum] = mapped_column(SqlEnum(RoleEnum), nullable=False)
    profile_picture_path: Mapped[str | None] = mapped_column(String(500))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at = mapped_column(TIMESTAMP, nullable=False, server_default=func.now())
    updated_at = mapped_column(
        TIMESTAMP, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    candidate: Mapped["Candidate | None"] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    recruiter: Mapped["Recruiter | None"] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Candidate(Base):
    __tablename__ = "candidates"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    city: Mapped[str | None] = mapped_column(String(120))
    professional_title: Mapped[str | None] = mapped_column(String(160))
    default_resume_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("resumes.id", ondelete="SET NULL")
    )

    user: Mapped[User] = relationship(back_populates="candidate")
    resumes: Mapped[list["Resume"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
        foreign_keys="Resume.candidate_id",
    )
    default_resume: Mapped["Resume | None"] = relationship(
        foreign_keys=[default_resume_id], post_update=True
    )
    applications: Mapped[list["Application"]] = relationship(
        back_populates="candidate", cascade="all, delete-orphan"
    )


class Recruiter(Base):
    __tablename__ = "recruiters"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    company_name: Mapped[str] = mapped_column(String(180), nullable=False)
    industry: Mapped[str | None] = mapped_column(String(120))
    company_description: Mapped[str | None] = mapped_column(Text)

    user: Mapped[User] = relationship(back_populates="recruiter")
    job_listings: Mapped[list["JobListing"]] = relationship(
        back_populates="recruiter", cascade="all, delete-orphan"
    )
