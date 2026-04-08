"""Models for tool-related literature references."""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.base import Base


class LiteratureReference(Base):
    """Literature references attached to a tool."""

    __tablename__ = "literature_references"

    id = Column(Integer, primary_key=True, index=True)
    tool_id = Column(Integer, ForeignKey("tools.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(500), nullable=False)
    authors = Column(String(500), nullable=True)
    year = Column(Integer, nullable=True)
    venue = Column(String(255), nullable=True)
    doi = Column(String(255), nullable=True)
    url = Column(String(500), nullable=True)
    abstract = Column(Text, nullable=True)
    tags = Column(String(500), nullable=True)  # JSON string for SQLite compatibility
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    tool = relationship("Tool", back_populates="literature_references")
    creator = relationship("User", back_populates="literature_references_created")
    ai_summaries = relationship(
        "LiteratureAISummary",
        back_populates="reference",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("idx_literature_tool_year", "tool_id", "year"),
    )
