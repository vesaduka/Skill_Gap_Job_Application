from __future__ import annotations

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.dialects.mysql import JSON, LONGTEXT
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from sqlalchemy.sql.sqltypes import TIMESTAMP

from backend.database import Base


class Resume(Base):
    __tablename__ = "resumes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    candidate_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("candidates.user_id", ondelete="CASCADE"), nullable=False
    )
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    extracted_text: Mapped[str | None] = mapped_column(LONGTEXT)
    parsed_skills: Mapped[list[str] | None] = mapped_column(JSON)
    semantic_vector: Mapped[list[float] | None] = mapped_column(JSON)
    is_processed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    uploaded_at = mapped_column(TIMESTAMP, nullable=False, server_default=func.now())

    candidate: Mapped["Candidate"] = relationship(
        back_populates="resumes", foreign_keys=[candidate_id]
    )
    applications: Mapped[list["Application"]] = relationship(
        back_populates="resume", cascade="all, delete-orphan"
    )
    match_cache_entries: Mapped[list["MatchCache"]] = relationship(
        back_populates="resume", cascade="all, delete-orphan"
    )

