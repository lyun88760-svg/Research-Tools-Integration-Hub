"""
认证相关的 Pydantic Schemas
"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


# =====================================================
# 用户 Schema
# =====================================================
class UserBase(BaseModel):
    """用户基础字段"""
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)


class UserCreate(UserBase):
    """用户注册请求"""
    password: str = Field(..., min_length=6, max_length=100)


class UserUpdate(BaseModel):
    """用户更新请求"""
    email: Optional[EmailStr] = None
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    password: Optional[str] = Field(None, min_length=6, max_length=100)
    avatar_url: Optional[str] = None


class UserResponse(UserBase):
    """用户响应 (不包含敏感信息)"""
    id: int
    role: str
    avatar_url: Optional[str] = None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class UserInDB(UserResponse):
    """数据库中的用户 (包含密码哈希)"""
    password_hash: str

    class Config:
        from_attributes = True


# =====================================================
# 认证 Token Schema
# =====================================================
class Token(BaseModel):
    """Token 响应"""
    access_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    """Token 载荷"""
    sub: int  # user_id
    email: str
    role: str


# =====================================================
# 登录请求
# =====================================================
class LoginRequest(BaseModel):
    """登录请求 (OAuth2 兼容格式)"""
    username: EmailStr  # OAuth2 标准使用 username 字段
    password: str


# =====================================================
# 错误响应
# =====================================================
class ErrorResponse(BaseModel):
    """错误响应"""
    detail: str
    code: Optional[str] = None
