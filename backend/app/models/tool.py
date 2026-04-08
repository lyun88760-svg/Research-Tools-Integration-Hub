"""
Tool 数据库模型
"""
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, ARRAY, UniqueConstraint, Index
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.db.base import Base


class Tool(Base):
    """工具模型"""
    __tablename__ = "tools"

    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)

    # GitHub 信息
    github_repo = Column(String(255), unique=True, index=True, nullable=True)
    official_url = Column(String(500), nullable=True)
    download_url = Column(String(500), nullable=True)
    logo_url = Column(String(500), nullable=True)

    # CSDN 教程链接
    csdn_install_url = Column(String(500), nullable=True)   # CSDN 安装教程链接
    csdn_usage_url = Column(String(500), nullable=True)     # CSDN 使用教程链接
    csdn_install_title = Column(String(255), nullable=True)  # CSDN 安装教程标题
    csdn_usage_title = Column(String(255), nullable=True)    # CSDN 使用教程标题

    # 项目信息
    license = Column(String(100), nullable=True)
    programming_language = Column(String(50), nullable=True)
    current_version = Column(String(50), nullable=True)

    # 平台兼容性
    platforms = Column(String(200), nullable=True)  # e.g., "Windows,Linux,macOS"
    architectures = Column(String(200), nullable=True)  # e.g., "x64,ARM64"

    # 统计数据
    github_stars = Column(Integer, default=0)
    github_forks = Column(Integer, default=0)
    github_watchers = Column(Integer, default=0)
    last_commit_date = Column(DateTime(timezone=True), nullable=True)

    download_count = Column(Integer, default=0)
    view_count = Column(Integer, default=0)
    rating_sum = Column(Integer, default=0)
    rating_count = Column(Integer, default=0)

    # 状态标志
    is_featured = Column(Boolean, default=False)
    is_verified = Column(Boolean, default=False)
    status = Column(String(20), default="pending")  # pending, approved, rejected, archived

    # 关联用户
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # 关系
    category = relationship("Category", back_populates="tools")
    creator = relationship("User", back_populates="tools_created", foreign_keys=[created_by])
    approver = relationship("User", back_populates="tools_approved", foreign_keys=[approved_by])
    translations = relationship("ToolTranslation", back_populates="tool", cascade="all, delete-orphan")
    comments = relationship("Comment", back_populates="tool", cascade="all, delete-orphan")
    literature_references = relationship(
        "LiteratureReference",
        back_populates="tool",
        cascade="all, delete-orphan",
    )

    # 计算属性
    @property
    def rating_avg(self) -> float:
        if self.rating_count and self.rating_count > 0:
            return self.rating_sum / self.rating_count
        return 0.0


class ToolTranslation(Base):
    """工具翻译模型"""
    __tablename__ = "tool_translations"

    id = Column(Integer, primary_key=True, index=True)
    tool_id = Column(Integer, ForeignKey("tools.id", ondelete="CASCADE"), nullable=False)

    # 语言: en, zh, ja, ko
    locale = Column(String(10), nullable=False)

    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    tutorial_markdown = Column(Text, nullable=True)
    installation_guide = Column(Text, nullable=True)
    tags = Column(String(500), nullable=True)  # JSON string (SQLite compatible)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # 关系
    tool = relationship("Tool", back_populates="translations")

    __table_args__ = (
        UniqueConstraint("tool_id", "locale", name="uq_tool_translation_locale"),
    )


class Category(Base):
    """分类模型"""
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    parent_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    name_en = Column(String(255), nullable=False)
    name_zh = Column(String(255), nullable=False)
    slug = Column(String(100), unique=True, nullable=False)
    icon = Column(String(100), nullable=True)
    sort_order = Column(Integer, default=0)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # 关系
    parent = relationship("Category", remote_side=[id], back_populates="children")
    children = relationship("Category", back_populates="parent")
    tools = relationship("Tool", back_populates="category")


class Comment(Base):
    """评论模型"""
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True, index=True)
    tool_id = Column(Integer, ForeignKey("tools.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    parent_id = Column(Integer, ForeignKey("comments.id"), nullable=True)

    rating = Column(Integer, nullable=True)  # 1-5
    content = Column(Text, nullable=False)

    is_edited = Column(Boolean, default=False)
    is_pinned = Column(Boolean, default=False)
    is_deleted = Column(Boolean, default=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # 关系
    tool = relationship("Tool", back_populates="comments")
    user = relationship("User", back_populates="comments")
    parent = relationship("Comment", remote_side=[id], back_populates="replies")
    replies = relationship("Comment", back_populates="parent")


class ToolUrlMapping(Base):
    """工具官网映射模型 - 存储 GitHub repo 到官网 URL 的映射"""
    __tablename__ = "tool_url_mappings"

    id = Column(Integer, primary_key=True, index=True)
    github_repo = Column(String(255), unique=True, index=True, nullable=False)  # e.g., "tensorflow/tensorflow"
    official_url = Column(String(500), nullable=False)  # e.g., "https://www.tensorflow.org"
    source = Column(String(50), default="manual")  # manual, github_api, inference
    is_active = Column(Boolean, default=True)
    last_updated = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class UITranslation(Base):
    """UI 翻译模型 - 存储界面上的所有文字"""
    __tablename__ = "ui_translations"

    id = Column(Integer, primary_key=True, index=True)
    locale = Column(String(10), nullable=False, index=True)  # en, zh, ja, ko
    section = Column(String(50), nullable=False)  # nav, tools, detail, chat, common, categories
    key = Column(String(100), nullable=False)  # 翻译 key
    value = Column(Text, nullable=False)  # 翻译值

    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint("locale", "section", "key", name="uq_ui_translation"),
        Index("idx_ui_locale_section", "locale", "section"),
    )
