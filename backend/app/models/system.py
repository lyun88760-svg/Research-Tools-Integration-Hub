"""
系统配置模型 - 存储 API Key 等敏感配置
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, func, Index
from app.db.database import Base


class SystemSetting(Base):
    """系统配置表"""
    __tablename__ = "system_settings"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, nullable=False, index=True)  # 配置键
    value = Column(String(500), nullable=True)  # 配置值（敏感信息加密存储）
    description = Column(String(255), nullable=True)  # 配置描述
    is_sensitive = Column(Boolean, default=False)  # 是否敏感（不返回明文）
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
