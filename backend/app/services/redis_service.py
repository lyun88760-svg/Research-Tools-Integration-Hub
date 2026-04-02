"""
Redis缓存服务
提供API响应缓存和热门数据访问优化
"""

import json
import hashlib
from typing import Optional, Any, List
from datetime import timedelta
import redis.asyncio as redis
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)


class RedisService:
    """Redis缓存服务类"""

    def __init__(self):
        """初始化Redis客户端"""
        self.url = settings.REDIS_URL
        self.client: Optional[redis.Redis] = None
        self._initialized = False

    async def initialize(self):
        """初始化Redis连接"""
        try:
            # 创建异步Redis客户端
            self.client = redis.from_url(
                self.url,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5
            )

            # 测试连接
            await self.client.ping()
            logger.info("Redis连接成功")
            self._initialized = True
        except Exception as e:
            logger.error(f"Redis初始化失败: {e}")
            logger.warning("将不使用缓存，直接访问数据库")

    async def close(self):
        """关闭Redis连接"""
        if self.client:
            await self.client.close()
            logger.info("Redis连接已关闭")

    def _generate_key(self, prefix: str, *args, **kwargs) -> str:
        """
        生成缓存键

        Args:
            prefix: 键前缀
            *args: 位置参数
            **kwargs: 关键字参数

        Returns:
            缓存键字符串
        """
        # 将所有参数转换为字符串
        parts = [prefix]

        # 添加位置参数
        parts.extend(str(arg) for arg in args)

        # 添加关键字参数（排序后保证一致性）
        if kwargs:
            sorted_kwargs = sorted(kwargs.items())
            parts.extend(f"{k}={v}" for k, v in sorted_kwargs)

        # 生成哈希（避免键过长）
        key_string = ":".join(parts)
        if len(key_string) > 100:
            # 如果键太长，使用MD5哈希
            hash_value = hashlib.md5(key_string.encode()).hexdigest()
            return f"{prefix}:{hash_value}"

        return key_string

    async def get(self, key: str) -> Optional[Any]:
        """
        获取缓存

        Args:
            key: 缓存键

        Returns:
            缓存值，如果不存在返回None
        """
        if not self._initialized or not self.client:
            return None

        try:
            value = await self.client.get(key)
            if value:
                # 尝试解析JSON
                try:
                    return json.loads(value)
                except json.JSONDecodeError:
                    return value
            return None
        except Exception as e:
            logger.error(f"获取缓存失败 (key={key}): {e}")
            return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
        expire: Optional[timedelta] = None
    ):
        """
        设置缓存

        Args:
            key: 缓存键
            value: 缓存值
            ttl: 过期时间（秒）
            expire: 过期时间（timedelta对象）
        """
        if not self._initialized or not self.client:
            return

        try:
            # 序列化值
            if isinstance(value, (dict, list)):
                serialized_value = json.dumps(value)
            else:
                serialized_value = str(value)

            # 设置缓存
            if ttl is not None:
                await self.client.set(key, serialized_value, ex=ttl)
            elif expire is not None:
                await self.client.set(key, serialized_value, ex=expire)
            else:
                await self.client.set(key, serialized_value)
        except Exception as e:
            logger.error(f"设置缓存失败 (key={key}): {e}")

    async def delete(self, key: str):
        """
        删除缓存

        Args:
            key: 缓存键
        """
        if not self._initialized or not self.client:
            return

        try:
            await self.client.delete(key)
        except Exception as e:
            logger.error(f"删除缓存失败 (key={key}): {e}")

    async def delete_pattern(self, pattern: str):
        """
        删除匹配模式的缓存

        Args:
            pattern: 键模式（支持通配符）
        """
        if not self._initialized or not self.client:
            return

        try:
            keys = await self.client.keys(pattern)
            if keys:
                await self.client.delete(*keys)
                logger.info(f"删除了 {len(keys)} 个匹配 '{pattern}' 的缓存")
        except Exception as e:
            logger.error(f"批量删除缓存失败 (pattern={pattern}): {e}")

    async def increment(self, key: str, amount: int = 1) -> Optional[int]:
        """
        增加计数器

        Args:
            key: 缓存键
            amount: 增加量

        Returns:
            新的计数器值
        """
        if not self._initialized or not self.client:
            return None

        try:
            return await self.client.incrby(key, amount)
        except Exception as e:
            logger.error(f"增加计数器失败 (key={key}): {e}")
            return None

    async def get_ranking(self, key: str, top_n: int = 10) -> List[tuple]:
        """
        获取排行榜

        Args:
            key: 排行榜键名
            top_n: 返回前N名

        Returns:
            排行榜列表 [(member, score), ...]
        """
        if not self._initialized or not self.client:
            return []

        try:
            ranking = await self.client.zrevrange(key, 0, top_n - 1, withscores=True)
            return ranking
        except Exception as e:
            logger.error(f"获取排行榜失败 (key={key}): {e}")
            return []

    async def update_ranking(self, key: str, member: str, score: float):
        """
        更新排行榜

        Args:
            key: 排行榜键名
            member: 成员
            score: 分数
        """
        if not self._initialized or not self.client:
            return

        try:
            await self.client.zadd(key, {member: score})
        except Exception as e:
            logger.error(f"更新排行榜失败 (key={key}, member={member}): {e}")

    async def invalidate_tool_cache(self, tool_id: int):
        """
        使工具相关缓存失效

        Args:
            tool_id: 工具ID
        """
        if not self._initialized or not self.client:
            return

        try:
            # 删除工具详情缓存
            await self.delete_pattern(f"tool:detail:{tool_id}*")

            # 删除工具列表缓存（因为包含该工具）
            await self.delete_pattern("tool:list:*")

            # 删除搜索缓存
            await self.delete_pattern("tool:search:*")

            logger.info(f"已失效工具 {tool_id} 的所有缓存")
        except Exception as e:
            logger.error(f"失效工具缓存失败 (tool_id={tool_id}): {e}")

    async def cache_api_response(
        self,
        endpoint: str,
        params: dict,
        response_data: Any,
        ttl: int = 300
    ):
        """
        缓存API响应

        Args:
            endpoint: API端点
            params: 请求参数
            response_data: 响应数据
            ttl: 缓存时间（秒），默认5分钟
        """
        if not self._initialized or not self.client:
            return

        try:
            key = self._generate_key("api", endpoint, **params)
            await self.set(key, response_data, ttl=ttl)
            logger.debug(f"缓存API响应: {key}")
        except Exception as e:
            logger.error(f"缓存API响应失败: {e}")

    async def get_cached_api_response(
        self,
        endpoint: str,
        params: dict
    ) -> Optional[Any]:
        """
        获取缓存的API响应

        Args:
            endpoint: API端点
            params: 请求参数

        Returns:
            缓存的响应数据，如果不存在返回None
        """
        if not self._initialized or not self.client:
            return None

        try:
            key = self._generate_key("api", endpoint, **params)
            return await self.get(key)
        except Exception as e:
            logger.error(f"获取缓存API响应失败: {e}")
            return None

    async def get_hot_tools(self, limit: int = 10, days: int = 7) -> List[int]:
        """
        获取热门工具

        Args:
            limit: 返回数量
            days: 统计天数

        Returns:
            工具ID列表
        """
        if not self._initialized or not self.client:
            return []

        try:
            key = f"hot_tools:{days}d"
            ranking = await self.get_ranking(key, limit)
            return [int(tool_id) for tool_id, score in ranking]
        except Exception as e:
            logger.error(f"获取热门工具失败: {e}")
            return []

    async def record_tool_view(self, tool_id: int):
        """
        记录工具访问

        Args:
            tool_id: 工具ID
        """
        if not self._initialized or not self.client:
            return

        try:
            # 更新7天热门排行榜
            await self.update_ranking(f"hot_tools:7d", str(tool_id), 1)

            # 更新30天热门排行榜
            await self.update_ranking(f"hot_tools:30d", str(tool_id), 1)
        except Exception as e:
            logger.error(f"记录工具访问失败: {e}")

    def is_available(self) -> bool:
        """检查Redis是否可用"""
        return self._initialized


# 创建全局实例
redis_service = RedisService()
