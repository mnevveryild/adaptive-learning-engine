from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, DateTime, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class GeneratedContent(Base):
    __tablename__ = "generated_content"
    __table_args__ = (
        UniqueConstraint("unit_id", "day", "level", name="uq_content_unit_day_level"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    unit_id: Mapped[str] = mapped_column(String(50))
    day: Mapped[int]
    level: Mapped[str] = mapped_column(String(2))
    payload: Mapped[dict[str, Any]] = mapped_column(JSON)
    content_version: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )


class Mistake(Base):
    """One graded mistake of the student, saved for the mistake notebook."""

    __tablename__ = "mistakes"

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(20))  # quiz, grammar, sentence, writing
    unit_id: Mapped[str | None] = mapped_column(String(50))  # empty for free sentence checks
    day: Mapped[int | None]
    question: Mapped[str] = mapped_column(Text)
    given_answer: Mapped[str] = mapped_column(Text)  # empty text = left unanswered
    correct_answer: Mapped[str] = mapped_column(Text)
    explanation: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
