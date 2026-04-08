"""Cached AI summaries for literature references."""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.base import Base


class LiteratureAISummary(Base):
    """AI generated summary for a literature reference."""

    __tablename__ = "literature_ai_summaries"

    id = Column(Integer, primary_key=True, index=True)
    reference_id = Column(Integer, ForeignKey("literature_references.id", ondelete="CASCADE"), nullable=False, index=True)
    locale = Column(String(10), nullable=False, default="zh")
    summary = Column(Text, nullable=False)
    key_points = Column(Text, nullable=True)  # JSON array string
    keywords = Column(Text, nullable=True)  # JSON array string
    takeaways = Column(Text, nullable=True)  # JSON array string
    limitations = Column(Text, nullable=True)  # JSON array string
    model_name = Column(String(100), nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    generated_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    reference = relationship("LiteratureReference", back_populates="ai_summaries")
    creator = relationship("User")

    __table_args__ = (
        UniqueConstraint("reference_id", "locale", name="uq_literature_ai_summary_reference_locale"),
    )
