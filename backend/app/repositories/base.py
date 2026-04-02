"""
基础Repository类
提供数据访问层的抽象接口
"""

from typing import TypeVar, Generic, Type, List, Optional, Any
from sqlalchemy import select, update, delete, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Select

from app.db.database import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """基础Repository类 - 提供通用CRUD操作"""

    def __init__(self, model: Type[ModelType], db: AsyncSession):
        """
        初始化Repository

        Args:
            model: SQLAlchemy模型类
            db: 数据库会话
        """
        self.model = model
        self.db = db

    async def get(self, id: int) -> Optional[ModelType]:
        """
        根据ID获取单个记录

        Args:
            id: 记录ID

        Returns:
            模型实例或None
        """
        stmt = select(self.model).where(self.model.id == id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_field(
        self,
        field_name: str,
        value: Any
    ) -> Optional[ModelType]:
        """
        根据字段值获取记录

        Args:
            field_name: 字段名
            value: 字段值

        Returns:
            模型实例或None
        """
        field = getattr(self.model, field_name)
        stmt = select(self.model).where(field == value)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_multi(
        self,
        skip: int = 0,
        limit: int = 100,
        **filters
    ) -> List[ModelType]:
        """
        获取多个记录（分页）

        Args:
            skip: 跳过记录数
            limit: 返回记录数
            **filters: 过滤条件

        Returns:
            模型实例列表
        """
        stmt = select(self.model)

        # 应用过滤条件
        for field_name, value in filters.items():
            field = getattr(self.model, field_name)
            stmt = stmt.where(field == value)

        # 应用分页
        stmt = stmt.offset(skip).limit(limit)

        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_all(self) -> List[ModelType]:
        """
        获取所有记录

        Returns:
            所有模型实例
        """
        stmt = select(self.model)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def count(self, **filters) -> int:
        """
        计算记录数量

        Args:
            **filters: 过滤条件

        Returns:
            记录数量
        """
        stmt = select(func.count(self.model.id))

        # 应用过滤条件
        for field_name, value in filters.items():
            field = getattr(self.model, field_name)
            stmt = stmt.where(field == value)

        result = await self.db.execute(stmt)
        return result.scalar()

    async def create(self, obj_in: dict) -> ModelType:
        """
        创建新记录

        Args:
            obj_in: 包含字段值的字典

        Returns:
            创建的模型实例
        """
        db_obj = self.model(**obj_in)
        self.db.add(db_obj)
        await self.db.flush()
        await self.db.refresh(db_obj)
        return db_obj

    async def update(
        self,
        id: int,
        obj_in: dict
    ) -> Optional[ModelType]:
        """
        更新记录

        Args:
            id: 记录ID
            obj_in: 包含更新值的字典

        Returns:
            更新后的模型实例或None
        """
        db_obj = await self.get(id)
        if not db_obj:
            return None

        for field, value in obj_in.items():
            setattr(db_obj, field, value)

        self.db.add(db_obj)
        await self.db.flush()
        await self.db.refresh(db_obj)
        return db_obj

    async def delete(self, id: int) -> bool:
        """
        删除记录

        Args:
            id: 记录ID

        Returns:
            是否成功删除
        """
        db_obj = await self.get(id)
        if not db_obj:
            return False

        await self.db.delete(db_obj)
        return True

    async def delete_by_field(
        self,
        field_name: str,
        value: Any
    ) -> int:
        """
        根据字段值删除记录

        Args:
            field_name: 字段名
            value: 字段值

        Returns:
            删除的记录数
        """
        field = getattr(self.model, field_name)
        stmt = delete(self.model).where(field == value)
        result = await self.db.execute(stmt)
        return result.rowcount

    async def exists(self, **filters) -> bool:
        """
        检查记录是否存在

        Args:
            **filters: 过滤条件

        Returns:
            是否存在
        """
        return await self.count(**filters) > 0

    async def bulk_create(self, obj_in_list: List[dict]) -> List[ModelType]:
        """
        批量创建记录

        Args:
            obj_in_list: 包含字段值的字典列表

        Returns:
            创建的模型实例列表
        """
        db_objs = [self.model(**obj_in) for obj_in in obj_in_list]
        self.db.add_all(db_objs)
        await self.db.flush()
        return db_objs

    async def execute_query(
        self,
        query: Select
    ) -> List[ModelType]:
        """
        执行自定义查询

        Args:
            query: SQLAlchemy查询对象

        Returns:
            结果列表
        """
        result = await self.db.execute(query)
        return list(result.scalars().all())
