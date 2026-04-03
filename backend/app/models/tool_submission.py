"""
工具提交记录数据库模型
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.db.base import Base


class ToolSubmission(Base):
    """工具提交模型"""
    __tablename__ = "tool_submissions"

    id = Column(Integer, primary_key=True, index=True)

    # 提交者
    submitted_by = Column(Integer, ForeignKey("users.id"), nullable=False)

    # GitHub 仓库
    github_repo = Column(String(255), nullable=True)

    # 基本信息
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    official_url = Column(String(500), nullable=True)
    logo_url = Column(String(500), nullable=True)
    download_url = Column(String(500), nullable=True)
    programming_language = Column(String(100), nullable=True)
    license = Column(String(100), nullable=True)
    tags = Column(String(500), nullable=True)  # 逗号分隔

    # 分类
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)

    # 状态: pending, approved, rejected
    status = Column(String(20), default="pending")

    # 审核信息
    reviewed_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    review_comment = Column(Text, nullable=True)  # 拒绝原因或备注

    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # 关系
    submitter = relationship("User", back_populates="submissions", foreign_keys=[submitted_by])
    reviewer = relationship("User", back_populates="reviews", foreign_keys=[reviewed_by])
