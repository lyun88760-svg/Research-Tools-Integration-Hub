"""
用户管理 API (管理员接口)
用户列表、角色修改等管理功能
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, desc
from pydantic import BaseModel
from typing import Optional, List

from app.db.database import async_session_maker
from app.core.security import TokenData
from app.api.dependencies import AdminGuard
from app.models.user import User

router = APIRouter(prefix="/api/admin/users", tags=["Admin - Users Management"])


# =====================================================
# Schemas
# =====================================================
class UserResponse(BaseModel):
    """用户响应"""
    id: int
    email: str
    username: str
    role: str
    is_active: bool
    avatar_url: Optional[str]
    created_at: str

    class Config:
        from_attributes = True


class UserListResponse(BaseModel):
    """用户列表响应"""
    users: List[UserResponse]
    total: int
    page: int
    limit: int
    pages: int


class UserRoleUpdate(BaseModel):
    """用户角色更新"""
    role: str


class UserStatusUpdate(BaseModel):
    """用户状态更新"""
    is_active: bool


# =====================================================
# API Endpoints
# =====================================================
@router.get("", response_model=UserListResponse)
async def list_users(
    current_user: TokenData = Depends(AdminGuard),
    page: int = 1,
    limit: int = 20,
    role_filter: Optional[str] = None,
    is_active: Optional[bool] = None,
):
    """
    获取用户列表 (仅管理员)

    支持分页、角色筛选、状态筛选
    """
    if page < 1:
        page = 1
    if limit < 1 or limit > 100:
        limit = 20

    offset = (page - 1) * limit

    async with async_session_maker() as db:
        # 构建基础查询
        base_stmt = select(User)

        # 应用筛选
        if role_filter:
            base_stmt = base_stmt.where(User.role == role_filter)
        if is_active is not None:
            base_stmt = base_stmt.where(User.is_active == is_active)

        # 获取总数
        count_result = await db.execute(base_stmt)
        total = len(count_result.scalars().all())

        # 获取分页数据
        stmt = (
            base_stmt
            .order_by(desc(User.created_at))
            .offset(offset)
            .limit(limit)
        )
        result = await db.execute(stmt)
        users = result.scalars().all()

        # 转换为响应格式
        user_responses = []
        for u in users:
            user_responses.append(UserResponse(
                id=u.id,
                email=u.email,
                username=u.username,
                role=u.role,
                is_active=u.is_active,
                avatar_url=u.avatar_url,
                created_at=u.created_at.isoformat() if u.created_at else None,
            ))

        return UserListResponse(
            users=user_responses,
            total=total,
            page=page,
            limit=limit,
            pages=(total + limit - 1) // limit if total > 0 else 0,
        )


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: int,
    current_user: TokenData = Depends(AdminGuard),
):
    """
    获取指定用户详情 (仅管理员)
    """
    async with async_session_maker() as db:
        stmt = select(User).where(User.id == user_id)
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户不存在"
            )

        return UserResponse(
            id=user.id,
            email=user.email,
            username=user.username,
            role=user.role,
            is_active=user.is_active,
            avatar_url=user.avatar_url,
            created_at=user.created_at.isoformat() if user.created_at else None,
        )


@router.patch("/{user_id}/role", response_model=UserResponse)
async def update_user_role(
    user_id: int,
    role_update: UserRoleUpdate,
    current_user: TokenData = Depends(AdminGuard),
):
    """
    修改用户角色 (仅管理员)

    可以将用户角色修改为: user, moderator, admin
    """
    valid_roles = ["user", "moderator", "admin"]
    if role_update.role not in valid_roles:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"无效的角色，有效值: {', '.join(valid_roles)}"
        )

    async with async_session_maker() as db:
        stmt = select(User).where(User.id == user_id)
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户不存在"
            )

        # 防止修改自己的角色
        if user.id == current_user.user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="不能修改自己的角色"
            )

        user.role = role_update.role
        await db.commit()
        await db.refresh(user)

        return UserResponse(
            id=user.id,
            email=user.email,
            username=user.username,
            role=user.role,
            is_active=user.is_active,
            avatar_url=user.avatar_url,
            created_at=user.created_at.isoformat() if user.created_at else None,
        )


@router.patch("/{user_id}/status", response_model=UserResponse)
async def update_user_status(
    user_id: int,
    status_update: UserStatusUpdate,
    current_user: TokenData = Depends(AdminGuard),
):
    """
    修改用户状态 (仅管理员)

    可以启用/禁用用户账号
    """
    async with async_session_maker() as db:
        stmt = select(User).where(User.id == user_id)
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户不存在"
            )

        # 防止禁用自己的账号
        if user.id == current_user.user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="不能禁用自己的账号"
            )

        user.is_active = status_update.is_active
        await db.commit()
        await db.refresh(user)

        return UserResponse(
            id=user.id,
            email=user.email,
            username=user.username,
            role=user.role,
            is_active=user.is_active,
            avatar_url=user.avatar_url,
            created_at=user.created_at.isoformat() if user.created_at else None,
        )
