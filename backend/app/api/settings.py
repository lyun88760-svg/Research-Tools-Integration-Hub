"""
系统设置 API (管理员接口)
管理 AI API Key 等系统配置
"""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import Optional, List
from sqlalchemy import select

from app.db.database import async_session_maker
from app.core.security import TokenData, get_current_user
from app.api.dependencies import AdminGuard
from app.models.system import SystemSetting

router = APIRouter(prefix="/api/admin/settings", tags=["Admin - System Settings"])


# =====================================================
# Schemas
# =====================================================
class SettingResponse(BaseModel):
    """设置响应"""
    id: int
    key: str
    value: Optional[str]  # 敏感信息返回掩码
    description: Optional[str]
    is_sensitive: bool

    class Config:
        from_attributes = True


class SettingUpdate(BaseModel):
    """设置更新"""
    value: str


class SettingsListResponse(BaseModel):
    """设置列表响应"""
    settings: List[SettingResponse]


# =====================================================
# API Endpoints
# =====================================================
@router.get("/", response_model=List[SettingResponse])
async def get_all_settings(
    current_user: TokenData = Depends(AdminGuard)
):
    """
    获取所有系统设置 (仅管理员)
    """
    async with async_session_maker() as db:
        stmt = select(SystemSetting).order_by(SystemSetting.key)
        result = await db.execute(stmt)
        settings = result.scalars().all()

        # 敏感信息返回掩码
        result_settings = []
        for s in settings:
            value = s.value
            if s.is_sensitive and value:
                value = mask_secret(value)
            result_settings.append(SettingResponse(
                id=s.id,
                key=s.key,
                value=value,
                description=s.description,
                is_sensitive=s.is_sensitive
            ))

        return result_settings


@router.get("/{key}", response_model=SettingResponse)
async def get_setting(
    key: str,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    获取指定设置 (仅管理员)
    """
    async with async_session_maker() as db:
        stmt = select(SystemSetting).where(SystemSetting.key == key)
        result = await db.execute(stmt)
        setting = result.scalar_one_or_none()

        if not setting:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="设置不存在"
            )

        value = setting.value
        if setting.is_sensitive and value:
            value = mask_secret(value)

        return SettingResponse(
            id=setting.id,
            key=setting.key,
            value=value,
            description=setting.description,
            is_sensitive=setting.is_sensitive
        )


@router.put("/{key}", response_model=SettingResponse)
async def update_setting(
    key: str,
    setting_update: SettingUpdate,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    更新系统设置 (仅管理员)
    """
    async with async_session_maker() as db:
        stmt = select(SystemSetting).where(SystemSetting.key == key)
        result = await db.execute(stmt)
        setting = result.scalar_one_or_none()

        if not setting:
            # 如果不存在，创建新设置
            setting = SystemSetting(
                key=key,
                value=setting_update.value
            )
            db.add(setting)
        else:
            setting.value = setting_update.value

        await db.commit()
        await db.refresh(setting)

        # 敏感信息返回掩码
        value = setting.value
        if setting.is_sensitive and value:
            value = mask_secret(value)

        return SettingResponse(
            id=setting.id,
            key=setting.key,
            value=value,
            description=setting.description,
            is_sensitive=setting.is_sensitive
        )


def mask_secret(value: str) -> str:
    """掩码敏感信息"""
    if not value or len(value) <= 8:
        return "********"
    return value[:4] + "..." + value[-4:]
