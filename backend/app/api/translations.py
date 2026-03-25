"""
UI 翻译管理 API
用于管理界面上的所有文字翻译
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from pydantic import BaseModel
from typing import Optional, List, Dict
import json

from app.db.database import async_session_maker
from app.core.security import TokenData
from app.api.dependencies import AdminGuard
from app.models.tool import UITranslation

router = APIRouter(prefix="/api/translations", tags=["Translations"])


# =====================================================
# Schemas
# =====================================================
class TranslationCreate(BaseModel):
    """创建翻译"""
    locale: str
    section: str
    key: str
    value: str


class TranslationUpdate(BaseModel):
    """更新翻译"""
    value: str


class TranslationResponse(BaseModel):
    """翻译响应"""
    id: int
    locale: str
    section: str
    key: str
    value: str

    class Config:
        from_attributes = True


class TranslationsByLocale(BaseModel):
    """按语言分组的翻译"""
    locale: str
    translations: Dict[str, Dict[str, str]]


# =====================================================
# 默认翻译数据 (首次初始化时使用)
# =====================================================
DEFAULT_TRANSLATIONS = [
    # English
    {"locale": "en", "section": "app", "key": "title", "value": "Research Tools"},
    {"locale": "en", "section": "nav", "key": "home", "value": "Home"},
    {"locale": "en", "section": "nav", "key": "tools", "value": "Tools"},
    {"locale": "en", "section": "nav", "key": "categories", "value": "Categories"},
    {"locale": "en", "section": "nav", "key": "search", "value": "Search tools..."},
    {"locale": "en", "section": "nav", "key": "login", "value": "Login"},
    {"locale": "en", "section": "nav", "key": "logout", "value": "Logout"},
    {"locale": "en", "section": "categories", "key": "all", "value": "All Tools"},
    {"locale": "en", "section": "tools", "key": "featured", "value": "Featured"},
    {"locale": "en", "section": "tools", "key": "verified", "value": "Verified"},
    {"locale": "en", "section": "tools", "key": "stars", "value": "Stars"},
    {"locale": "en", "section": "tools", "key": "forks", "value": "Forks"},
    {"locale": "en", "section": "tools", "key": "views", "value": "Views"},
    {"locale": "en", "section": "tools", "key": "downloads", "value": "Downloads"},
    {"locale": "en", "section": "tools", "key": "rating", "value": "Rating"},
    {"locale": "en", "section": "tools", "key": "version", "value": "Version"},
    {"locale": "en", "section": "tools", "key": "viewDetails", "value": "View Details"},
    {"locale": "en", "section": "tools", "key": "noTools", "value": "No tools found"},
    {"locale": "en", "section": "tools", "key": "noToolsDesc", "value": "Try adjusting your search or filters"},
    {"locale": "en", "section": "tools", "key": "loadMore", "value": "Load More"},
    {"locale": "en", "section": "tools", "key": "sortBy", "value": "Sort by"},
    {"locale": "en", "section": "tools", "key": "sortStars", "value": "Stars"},
    {"locale": "en", "section": "tools", "key": "sortRating", "value": "Rating"},
    {"locale": "en", "section": "tools", "key": "sortUpdated", "value": "Updated"},
    {"locale": "en", "section": "tools", "key": "sortViews", "value": "Views"},
    {"locale": "en", "section": "detail", "key": "overview", "value": "Overview"},
    {"locale": "en", "section": "detail", "key": "introduction", "value": "Introduction"},
    {"locale": "en", "section": "detail", "key": "installation", "value": "Installation"},
    {"locale": "en", "section": "detail", "key": "tutorial", "value": "Tutorial"},
    {"locale": "en", "section": "detail", "key": "download", "value": "Download"},
    {"locale": "en", "section": "detail", "key": "github", "value": "GitHub"},
    {"locale": "en", "section": "detail", "key": "license", "value": "License"},
    {"locale": "en", "section": "detail", "key": "language", "value": "Language"},
    {"locale": "en", "section": "detail", "key": "lastUpdated", "value": "Last Updated"},
    {"locale": "en", "section": "chat", "key": "title", "value": "AI Assistant"},
    {"locale": "en", "section": "chat", "key": "placeholder", "value": "Ask me about research tools..."},
    {"locale": "en", "section": "chat", "key": "send", "value": "Send"},
    {"locale": "en", "section": "chat", "key": "thinking", "value": "Thinking..."},
    {"locale": "en", "section": "common", "key": "learnMore", "value": "Learn More"},
    {"locale": "en", "section": "common", "key": "documentation", "value": "Documentation"},
    {"locale": "en", "section": "common", "key": "close", "value": "Close"},
    {"locale": "en", "section": "common", "key": "cancel", "value": "Cancel"},
    {"locale": "en", "section": "common", "key": "confirm", "value": "Confirm"},
    {"locale": "en", "section": "common", "key": "loading", "value": "Loading..."},
    {"locale": "en", "section": "common", "key": "error", "value": "Error"},
    {"locale": "en", "section": "common", "key": "success", "value": "Success"},

    # Chinese
    {"locale": "zh", "section": "app", "key": "title", "value": "科研工具"},
    {"locale": "zh", "section": "nav", "key": "home", "value": "首页"},
    {"locale": "zh", "section": "nav", "key": "tools", "value": "工具"},
    {"locale": "zh", "section": "nav", "key": "categories", "value": "分类"},
    {"locale": "zh", "section": "nav", "key": "search", "value": "搜索工具..."},
    {"locale": "zh", "section": "nav", "key": "login", "value": "登录"},
    {"locale": "zh", "section": "nav", "key": "logout", "value": "退出"},
    {"locale": "zh", "section": "categories", "key": "all", "value": "全部工具"},
    {"locale": "zh", "section": "tools", "key": "featured", "value": "精选"},
    {"locale": "zh", "section": "tools", "key": "verified", "value": "已验证"},
    {"locale": "zh", "section": "tools", "key": "stars", "value": "星标"},
    {"locale": "zh", "section": "tools", "key": "forks", "value": "分支"},
    {"locale": "zh", "section": "tools", "key": "views", "value": "浏览"},
    {"locale": "zh", "section": "tools", "key": "downloads", "value": "下载"},
    {"locale": "zh", "section": "tools", "key": "rating", "value": "评分"},
    {"locale": "zh", "section": "tools", "key": "version", "value": "版本"},
    {"locale": "zh", "section": "tools", "key": "viewDetails", "value": "查看详情"},
    {"locale": "zh", "section": "tools", "key": "noTools", "value": "未找到工具"},
    {"locale": "zh", "section": "tools", "key": "noToolsDesc", "value": "请尝试调整搜索条件"},
    {"locale": "zh", "section": "tools", "key": "loadMore", "value": "加载更多"},
    {"locale": "zh", "section": "tools", "key": "sortBy", "value": "排序"},
    {"locale": "zh", "section": "tools", "key": "sortStars", "value": "星标"},
    {"locale": "zh", "section": "tools", "key": "sortRating", "value": "评分"},
    {"locale": "zh", "section": "tools", "key": "sortUpdated", "value": "更新时间"},
    {"locale": "zh", "section": "tools", "key": "sortViews", "value": "浏览量"},
    {"locale": "zh", "section": "detail", "key": "overview", "value": "概览"},
    {"locale": "zh", "section": "detail", "key": "introduction", "value": "介绍"},
    {"locale": "zh", "section": "detail", "key": "installation", "value": "安装"},
    {"locale": "zh", "section": "detail", "key": "tutorial", "value": "教程"},
    {"locale": "zh", "section": "detail", "key": "download", "value": "下载"},
    {"locale": "zh", "section": "detail", "key": "github", "value": "GitHub"},
    {"locale": "zh", "section": "detail", "key": "license", "value": "许可证"},
    {"locale": "zh", "section": "detail", "key": "language", "value": "编程语言"},
    {"locale": "zh", "section": "detail", "key": "lastUpdated", "value": "最后更新"},
    {"locale": "zh", "section": "chat", "key": "title", "value": "AI 助手"},
    {"locale": "zh", "section": "chat", "key": "placeholder", "value": "问我关于科研工具的问题..."},
    {"locale": "zh", "section": "chat", "key": "send", "value": "发送"},
    {"locale": "zh", "section": "chat", "key": "thinking", "value": "思考中..."},
    {"locale": "zh", "section": "common", "key": "learnMore", "value": "了解更多"},
    {"locale": "zh", "section": "common", "key": "documentation", "value": "文档"},
    {"locale": "zh", "section": "common", "key": "close", "value": "关闭"},
    {"locale": "zh", "section": "common", "key": "cancel", "value": "取消"},
    {"locale": "zh", "section": "common", "key": "confirm", "value": "确认"},
    {"locale": "zh", "section": "common", "key": "loading", "value": "加载中..."},
    {"locale": "zh", "section": "common", "key": "error", "value": "错误"},
    {"locale": "zh", "section": "common", "key": "success", "value": "成功"},
]


# =====================================================
# 公开接口
# =====================================================
@router.get("/all")
async def get_all_translations():
    """
    获取所有翻译 (按语言分组)

    公开接口，供前端获取翻译数据
    """
    async with async_session_maker() as db:
        # 检查是否有翻译数据
        stmt = select(UITranslation).limit(1)
        result = await db.execute(stmt)
        existing = result.scalar_one_or_none()

        # 如果没有数据，初始化默认翻译
        if not existing:
            for t in DEFAULT_TRANSLATIONS:
                translation = UITranslation(
                    locale=t["locale"],
                    section=t["section"],
                    key=t["key"],
                    value=t["value"]
                )
                db.add(translation)
            await db.commit()

        # 获取所有翻译
        stmt = select(UITranslation).order_by(UITranslation.locale, UITranslation.section, UITranslation.key)
        result = await db.execute(stmt)
        translations = result.scalars().all()

        # 按语言分组
        result_by_locale: Dict[str, Dict[str, Dict[str, str]]] = {}
        for t in translations:
            if t.locale not in result_by_locale:
                result_by_locale[t.locale] = {}
            if t.section not in result_by_locale[t.locale]:
                result_by_locale[t.locale][t.section] = {}
            result_by_locale[t.locale][t.section][t.key] = t.value

        return result_by_locale


@router.get("/locale/{locale}")
async def get_translations_by_locale(locale: str):
    """
    获取指定语言的翻译

    - **locale**: 语言代码 (en, zh, ja, ko)
    """
    async with async_session_maker() as db:
        stmt = select(UITranslation).where(
            UITranslation.locale == locale
        ).order_by(UITranslation.section, UITranslation.key)
        result = await db.execute(stmt)
        translations = result.scalars().all()

        # 按 section 分组
        result_by_section: Dict[str, Dict[str, str]] = {}
        for t in translations:
            if t.section not in result_by_section:
                result_by_section[t.section] = {}
            result_by_section[t.section][t.key] = t.value

        return {
            "locale": locale,
            "translations": result_by_section
        }


# =====================================================
# 管理员接口
# =====================================================
@router.post("/", response_model=TranslationResponse, status_code=status.HTTP_201_CREATED)
async def create_translation(
    translation: TranslationCreate,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    创建新翻译 (仅管理员)
    """
    async with async_session_maker() as db:
        # 检查是否已存在
        stmt = select(UITranslation).where(
            and_(
                UITranslation.locale == translation.locale,
                UITranslation.section == translation.section,
                UITranslation.key == translation.key
            )
        )
        result = await db.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing:
            raise HTTPException(
                status_code=400,
                detail="Translation already exists. Use PUT to update."
            )

        new_translation = UITranslation(
            locale=translation.locale,
            section=translation.section,
            key=translation.key,
            value=translation.value
        )
        db.add(new_translation)
        await db.commit()
        await db.refresh(new_translation)

        return new_translation


@router.put("/{translation_id}", response_model=TranslationResponse)
async def update_translation(
    translation_id: int,
    translation: TranslationUpdate,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    更新翻译 (仅管理员)
    """
    async with async_session_maker() as db:
        stmt = select(UITranslation).where(UITranslation.id == translation_id)
        result = await db.execute(stmt)
        existing = result.scalar_one_or_none()

        if not existing:
            raise HTTPException(status_code=404, detail="Translation not found")

        existing.value = translation.value
        await db.commit()
        await db.refresh(existing)

        return existing


@router.delete("/{translation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_translation(
    translation_id: int,
    current_user: TokenData = Depends(AdminGuard)
):
    """
    删除翻译 (仅管理员)
    """
    async with async_session_maker() as db:
        stmt = select(UITranslation).where(UITranslation.id == translation_id)
        result = await db.execute(stmt)
        existing = result.scalar_one_or_none()

        if not existing:
            raise HTTPException(status_code=404, detail="Translation not found")

        await db.delete(existing)
        await db.commit()

        return None


@router.post("/init-defaults")
async def init_default_translations(
    current_user: TokenData = Depends(AdminGuard)
):
    """
    初始化默认翻译 (仅管理员)
    """
    async with async_session_maker() as db:
        # 获取所有现有翻译
        stmt = select(UITranslation)
        result = await db.execute(stmt)
        existing = result.scalars().all()

        existing_keys = {(t.locale, t.section, t.key) for t in existing}

        added = 0
        for t in DEFAULT_TRANSLATIONS:
            key = (t["locale"], t["section"], t["key"])
            if key not in existing_keys:
                translation = UITranslation(
                    locale=t["locale"],
                    section=t["section"],
                    key=t["key"],
                    value=t["value"]
                )
                db.add(translation)
                added += 1

        await db.commit()

        return {
            "message": f"Added {added} default translations",
            "total": len(DEFAULT_TRANSLATIONS)
        }
