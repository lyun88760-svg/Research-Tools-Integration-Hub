"""
User 数据库模型
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.db.base import Base


class User(Base):
    """用户模型"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), default="user", nullable=False)  # admin, user, moderator
    avatar_url = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # 关系
    tools_created = relationship("Tool", back_populates="creator", foreign_keys="Tool.created_by")
    tools_approved = relationship("Tool", back_populates="approver", foreign_keys="Tool.approved_by")
    comments = relationship("Comment", back_populates="user")
    submissions = relationship("ToolSubmission", back_populates="submitter", foreign_keys="ToolSubmission.submitted_by")
    reviews = relationship("ToolSubmission", back_populates="reviewer", foreign_keys="ToolSubmission.reviewed_by")
    favorites = relationship("UserFavorite", back_populates="user", cascade="all, delete-orphan")
    browse_history = relationship("BrowseHistory", back_populates="user", cascade="all, delete-orphan")
    literature_references_created = relationship("LiteratureReference", back_populates="creator")
