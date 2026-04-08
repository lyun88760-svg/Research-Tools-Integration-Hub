"""Models for user favorites and browse history."""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.db.base import Base


class UserFavorite(Base):
    """Favorite tools saved by a user."""

    __tablename__ = "user_favorites"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    tool_id = Column(Integer, ForeignKey("tools.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="favorites")
    tool = relationship("Tool")

    __table_args__ = (
        UniqueConstraint("user_id", "tool_id", name="uq_user_favorite"),
    )


class BrowseHistory(Base):
    """Recent tool views for a user."""

    __tablename__ = "browse_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    tool_id = Column(Integer, ForeignKey("tools.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="browse_history")
    tool = relationship("Tool")

    __table_args__ = (
        UniqueConstraint("user_id", "tool_id", name="uq_browse_history"),
    )
