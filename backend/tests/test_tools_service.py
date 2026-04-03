"""
ToolService 单元测试
测试工具的 CRUD 业务逻辑
"""
import pytest
from sqlalchemy import select

from app.services.tools_service import ToolService
from app.models.tool import Tool, ToolTranslation, Category
from app.models.user import User


async def setup_test_data(db):
    """设置测试数据: 用户和分类"""
    from app.core.security import get_password_hash

    user = User(
        id=1, email="test@test.com", username="testuser",
        password_hash=get_password_hash("password"), role="user",
    )
    admin = User(
        id=2, email="admin@test.com", username="admin",
        password_hash=get_password_hash("admin"), role="admin",
    )
    category = Category(
        id=1, name_en="Development", name_zh="开发",
        slug="development", icon="code",
    )
    db.add(user)
    db.add(admin)
    db.add(category)
    await db.commit()


class TestToolServiceCreate:
    @pytest.mark.asyncio
    async def test_create_tool_no_translations(self, test_db):
        """测试创建工具 (不包含翻译)"""
        from app.schemas.tool import ToolCreate, ToolTranslationCreate

        async with test_db() as db:
            await setup_test_data(db)

            tool_data = ToolCreate(
                category_id=1, github_repo="test/new-tool",
                official_url="https://newtool.com", license="MIT",
                programming_language="Python", status="approved",
                translations=[
                    ToolTranslationCreate(
                        locale="en", name="New Tool",
                        description="A new testing tool",
                    )
                ],
            )

            service = ToolService(db=db)
            tool = await service.create(tool_data, created_by=1)

            assert tool.id is not None
            assert tool.github_repo == "test/new-tool"
            assert tool.official_url == "https://newtool.com"
            assert tool.license == "MIT"
            assert tool.status == "approved"

    @pytest.mark.asyncio
    async def test_create_tool_optional_fields(self, test_db):
        """测试创建工具时可选字段"""
        from app.schemas.tool import ToolCreate, ToolTranslationCreate

        async with test_db() as db:
            await setup_test_data(db)

            tool_data = ToolCreate(
                category_id=1, github_repo="test/optional-tool",
                official_url="https://optional.com",
                download_url="https://optional.com/download",
                logo_url="https://optional.com/logo.png",
                license="Apache-2.0", programming_language="JavaScript",
                current_version="2.0.0", is_featured=True, status="approved",
                translations=[
                    ToolTranslationCreate(locale="en", name="Optional Tool", description="With fields"),
                ],
            )

            service = ToolService(db=db)
            tool = await service.create(tool_data, created_by=1)

            assert tool.download_url == "https://optional.com/download"
            assert tool.logo_url == "https://optional.com/logo.png"
            assert tool.is_featured is True


class TestToolServiceUpdate:
    @pytest.mark.asyncio
    async def test_update_tool_basic(self, test_db):
        """测试更新工具基本字段"""
        from app.schemas.tool import ToolUpdate

        async with test_db() as db:
            await setup_test_data(db)

            tool = Tool(
                category_id=1, github_repo="test/update-test",
                official_url="https://old.com", license="MIT",
                status="pending", created_by=1,
            )
            db.add(tool)
            await db.commit()
            await db.refresh(tool)

            update_data = ToolUpdate(
                official_url="https://new.com",
                license="Apache-2.0",
                status="approved",
            )

            service = ToolService(db=db)
            updated = await service.update(tool.id, update_data)

            assert updated is not None
            assert updated.official_url == "https://new.com"
            assert updated.license == "Apache-2.0"
            assert updated.status == "approved"

    @pytest.mark.asyncio
    async def test_update_nonexistent_tool(self, test_db):
        """测试更新不存在的工具"""
        from app.schemas.tool import ToolUpdate

        async with test_db() as db:
            update_data = ToolUpdate(official_url="https://test.com")
            service = ToolService(db=db)
            result = await service.update(9999, update_data)
            assert result is None


class TestToolServiceDelete:
    @pytest.mark.asyncio
    async def test_delete_tool_success(self, test_db):
        """测试成功删除工具"""
        async with test_db() as db:
            await setup_test_data(db)

            tool = Tool(category_id=1, github_repo="test/delete-test", status="approved", created_by=1)
            db.add(tool)
            await db.commit()
            await db.refresh(tool)

            service = ToolService(db=db)
            result = await service.delete(tool.id)

            assert result is True
            check = await db.execute(select(Tool).where(Tool.id == tool.id))
            assert check.scalar_one_or_none() is None

    @pytest.mark.asyncio
    async def test_delete_nonexistent_tool(self, test_db):
        """测试删除不存在的工具"""
        async with test_db() as db:
            service = ToolService(db=db)
            result = await service.delete(9999)
            assert result is False


class TestToolServiceGetById:
    @pytest.mark.asyncio
    async def test_get_by_id_with_translation(self, test_db):
        """测试获取工具详情 (带翻译)"""
        async with test_db() as db:
            await setup_test_data(db)

            tool = Tool(category_id=1, github_repo="test/get-test", status="approved", created_by=1)
            db.add(tool)
            await db.flush()

            trans = ToolTranslation(
                tool_id=tool.id, locale="en",
                name="Get Test Tool", description="For testing get_by_id",
            )
            db.add(trans)
            await db.commit()

            service = ToolService(db=db)
            result = await service.get_by_id(tool.id, locale="en")

            assert result is not None
            tool_obj, translation = result
            assert tool_obj.id == tool.id
            assert translation is not None
            assert translation.name == "Get Test Tool"

    @pytest.mark.asyncio
    async def test_get_by_id_nonexistent(self, test_db):
        """测试获取不存在的工具"""
        async with test_db() as db:
            service = ToolService(db=db)
            result = await service.get_by_id(9999)
            assert result is None


class TestToolServiceGetList:
    @pytest.mark.asyncio
    async def test_get_list_basic(self, test_db):
        """测试获取工具列表 (基本)"""
        async with test_db() as db:
            await setup_test_data(db)

            for i in range(5):
                tool = Tool(
                    category_id=1, github_repo=f"test/list-tool-{i}",
                    status="approved", created_by=1, github_stars=100 * i,
                )
                db.add(tool)
                await db.flush()
                trans = ToolTranslation(
                    tool_id=tool.id, locale="en",
                    name=f"List Tool {i}", description=f"Description {i}",
                )
                db.add(trans)
            await db.commit()

            service = ToolService(db=db)
            tools, total = await service.list_tools(locale="en", page=1, limit=10)

            assert total >= 5
            assert len(tools) >= 5

    @pytest.mark.asyncio
    async def test_get_list_with_status_filter(self, test_db):
        """测试按状态过滤"""
        async with test_db() as db:
            await setup_test_data(db)

            for status in ["approved", "pending", "rejected"]:
                tool = Tool(
                    category_id=1, github_repo=f"test/status-{status}",
                    status=status, created_by=1,
                )
                db.add(tool)
                await db.flush()
                db.add(ToolTranslation(
                    tool_id=tool.id, locale="en",
                    name=f"Status {status}", description="Status test",
                ))
            await db.commit()

            service = ToolService(db=db)
            tools, total = await service.list_tools(
                locale="en", status="approved", page=1, limit=10,
            )

            assert all(t.status == "approved" for t in tools)

    @pytest.mark.asyncio
    async def test_get_list_sorted_by_stars(self, test_db):
        """测试按 GitHub stars 排序"""
        async with test_db() as db:
            await setup_test_data(db)

            for stars in [100, 500, 300, 200, 400]:
                tool = Tool(
                    category_id=1, github_repo=f"test/stars-{stars}",
                    status="approved", created_by=1, github_stars=stars,
                )
                db.add(tool)
                await db.flush()
                db.add(ToolTranslation(
                    tool_id=tool.id, locale="en",
                    name=f"Stars {stars}", description=f"Stars {stars}",
                ))
            await db.commit()

            service = ToolService(db=db)
            tools, _ = await service.list_tools(
                locale="en", sort="github_stars", order="desc", page=1, limit=10,
            )

            stars_list = [t.github_stars for t in tools]
            assert stars_list == sorted(stars_list, reverse=True)


class TestToolServiceEdgeCases:
    @pytest.mark.asyncio
    async def test_create_tool_without_category(self, test_db):
        """测试创建工具时不指定分类"""
        from app.schemas.tool import ToolCreate, ToolTranslationCreate

        async with test_db() as db:
            await setup_test_data(db)

            tool_data = ToolCreate(
                github_repo="test/no-category", status="approved",
                translations=[
                    ToolTranslationCreate(locale="en", name="No Category Tool", description="Test"),
                ],
            )

            service = ToolService(db=db)
            tool = await service.create(tool_data, created_by=1)

            assert tool.id is not None
            assert tool.category_id is None

    @pytest.mark.asyncio
    async def test_tool_rating_calculation(self, test_db):
        """测试工具评分计算属性"""
        async with test_db() as db:
            await setup_test_data(db)

            tool = Tool(
                category_id=1, github_repo="test/rating",
                status="approved", created_by=1,
                rating_sum=45, rating_count=10,
            )
            db.add(tool)
            await db.commit()
            await db.refresh(tool)

            assert tool.rating_avg == 4.5

            tool2 = Tool(
                category_id=1, github_repo="test/rating2",
                status="approved", created_by=1, rating_count=0,
            )
            db.add(tool2)
            await db.commit()
            await db.refresh(tool2)
            assert tool2.rating_avg == 0.0
