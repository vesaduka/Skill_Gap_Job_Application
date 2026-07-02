from __future__ import annotations

from sqlalchemy import DECIMAL, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.mysql import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from sqlalchemy.sql.sqltypes import TIMESTAMP

from backend.database import Base


class MatchCache(Base):
    __tablename__ = "match_cache"
    __table_args__ = (
        UniqueConstraint("resume_id", "job_id", name="uq_match_cache_resume_job"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    resume_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False
    )
    job_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("job_listings.id", ondelete="CASCADE"), nullable=False
    )
    match_score = mapped_column(DECIMAL(5, 2), nullable=False)
    skill_gap_json: Mapped[list[str] | None] = mapped_column(JSON)
    calculated_at = mapped_column(TIMESTAMP, nullable=False, server_default=func.now())

    resume: Mapped["Resume"] = relationship(back_populates="match_cache_entries")
    job: Mapped["JobListing"] = relationship(back_populates="match_cache_entries")

