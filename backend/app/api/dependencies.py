"""
API 依赖项
包括 AdminGuard、ModeratorGuard 等角色认证依赖
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from app.core.security import get_current_user, TokenData


# OAuth2 方案
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")
oauth2_scheme_optional = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


# =====================================================
# 角色认证依赖
# =====================================================
class RoleGuard:
    """
    角色守卫

    用于限制特定角色的用户访问某些 API

    Example:
        # 仅管理员可访问
        @app.post("/tools")
        async def create_tool(
            tool_data: ToolCreate,
            admin: TokenData = Depends(AdminGuard)
        ):
            ...
    """

    def __init__(self, *allowed_roles: str):
        """
        Args:
            allowed_roles: 允许访问的角色列表
        """
        self.allowed_roles = set(allowed_roles)

    async def __call__(self, current_user: TokenData = Depends(get_current_user)) -> TokenData:
        """
        检查当前用户角色

        Raises:
            HTTPException 403: 用户角色不在允许列表中
        """
        if current_user.role not in self.allowed_roles:
            role_names = {
                "admin": "管理员",
                "moderator": "版主",
                "user": "用户"
            }
            required = ", ".join([role_names.get(r, r) for r in self.allowed_roles])
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"权限不足。需要角色: {required}"
            )
        return current_user


# =====================================================
# 预定义角色守卫
# =====================================================
AdminGuard = RoleGuard("admin")
"""仅管理员可访问"""

ModeratorGuard = RoleGuard("admin", "moderator")
"""管理员和版主可访问"""

AdminOrModeratorGuard = ModeratorGuard
"""管理员和版主可访问 (别名)"""

UserGuard = RoleGuard("admin", "moderator", "user")
"""所有登录用户可访问"""

# =====================================================
# 可选认证依赖
# =====================================================
async def get_current_user_optional(
    token: str | None = Depends(oauth2_scheme_optional)
) -> TokenData | None:
    """
    可选的用户认证

    如果提供了有效的 Token 则返回用户信息，否则返回 None

    Example:
        @app.get("/tools")
        async def list_tools(
            user: TokenData | None = Depends(get_current_user_optional)
        ):
            if user:
                # 已登录用户
            else:
                # 匿名用户
    """
    if token is None:
        return None
    try:
        return await get_current_user(token)
    except HTTPException:
        return None


# =====================================================
# 验证工具所有权或管理员
# =====================================================
async def verify_tool_owner_or_admin(
    tool_owner_id: int,
    current_user: TokenData = Depends(get_current_user)
) -> TokenData:
    """
    验证是否为工具所有者或管理员

    用于编辑/删除工具的权限检查

    - **tool_owner_id**: 工具创建者的用户 ID
    - **current_user**: 当前登录用户

    Example:
        @app.put("/tools/{tool_id}")
        async def update_tool(
            tool_id: int,
            tool_data: ToolUpdate,
            user: TokenData = Depends(lambda: verify_tool_owner_or_admin(tool_owner_id, user))
        ):
            ...
    """
    if current_user.role == "admin":
        return current_user

    # 这里需要从数据库获取 tool_owner_id，暂时通过参数传递
    # 实际使用中可以在 Depends 中查询
    if current_user.user_id != tool_owner_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权操作此工具"
        )

    return current_user
