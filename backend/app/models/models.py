"""
数据库模型定义
SQLAlchemy ORM models for SQLite
"""

from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.database import Base


# =====================================================
# 用户模型
# =====================================================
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


# =====================================================
# 分类模型
# =====================================================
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


# =====================================================
# 工具模型
# =====================================================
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

    # 项目信息
    license = Column(String(100), nullable=True)
    programming_language = Column(String(50), nullable=True)
    current_version = Column(String(50), nullable=True)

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

    # 计算属性
    @property
    def rating_avg(self) -> float:
        if self.rating_count == 0:
            return 0.0
        return round(self.rating_sum / self.rating_count, 2)


# =====================================================
# 工具翻译模型
# =====================================================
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
    tags = Column(String(500), nullable=True)  # JSON string

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # 关系
    tool = relationship("Tool", back_populates="translations")

    # 唯一约束
    __table_args__ = (
        {"sqlite_autoincrement": True},
    )


# =====================================================
# 评论模型
# =====================================================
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


# =====================================================
# 工具向量模型 (用于 RAG)
# 注意: 向量数据主要存储在 sqlite-vec 虚拟表中
# 此模型仅用于元数据管理
# =====================================================
class ToolEmbedding(Base):
    """工具向量元数据"""
    __tablename__ = "tool_embeddings"

    id = Column(Integer, primary_key=True, index=True)
    tool_id = Column(Integer, ForeignKey("tools.id", ondelete="CASCADE"), nullable=False, unique=True)
    embedding_model = Column(String(50), default="text-embedding-ada-002")
    embedding_dim = Column(Integer, default=1536)  # OpenAI ada-002 dimension

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


# =====================================================
# 爬虫日志模型
# =====================================================
class CrawlerLog(Base):
    """爬虫任务日志"""
    __tablename__ = "crawler_logs"

    id = Column(Integer, primary_key=True, index=True)
    tool_id = Column(Integer, ForeignKey("tools.id", ondelete="CASCADE"), nullable=True)
    task_type = Column(String(50), nullable=False)  # github_stars, version_check, page_monitor
    status = Column(String(20), default="running")  # running, success, failed
    details = Column(Text, nullable=True)  # JSON string
    error_message = Column(Text, nullable=True)

    started_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)


__all__ = [
    "User",
    "Category",
    "Tool",
    "ToolTranslation",
    "Comment",
    "ToolEmbedding",
    "CrawlerLog",
]
