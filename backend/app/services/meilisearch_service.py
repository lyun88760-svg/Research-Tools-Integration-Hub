"""
Meilisearch全文搜索服务
提供高性能的模糊搜索和搜索结果排序
"""

import json
from typing import List, Optional, Dict, Any
from datetime import datetime
from meilisearch import Client, errors as MeiliErrors

from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


class MeilisearchService:
    """Meilisearch服务类"""

    def __init__(self):
        """初始化Meilisearch客户端"""
        from app.core.config import settings as _settings
        self.url = _settings.MEILISEARCH_URL or "http://localhost:7700"
        self.api_key = _settings.MEILISEARCH_KEY or ""  # 默认无密钥
        self.client: Optional[Client] = None
        self.index_name = "tools"
        self._initialized = False

    async def initialize(self):
        """初始化Meilisearch客户端和索引"""
        try:
            self.client = Client(self.url, self.api_key)
            # 检查连接
            health = await self._get_health()
            if health and health.get("status") == "available":
                logger.info("Meilisearch连接成功")
                await self._setup_index()
                self._initialized = True
            else:
                logger.warning("Meilisearch服务不可用，将使用数据库搜索作为回退")
        except Exception as e:
            logger.error(f"Meilisearch初始化失败: {e}")
            logger.warning("将使用数据库搜索作为回退方案")

    async def _get_health(self) -> Optional[Dict[str, Any]]:
        """获取Meilisearch健康状态"""
        try:
            return self.client.health()
        except Exception as e:
            logger.error(f"检查Meilisearch健康状态失败: {e}")
            return None

    async def _setup_index(self):
        """设置索引和配置"""
        try:
            # 检查索引是否存在，不存在则创建
            try:
                index = self.client.get_index(self.index_name)
            except MeiliErrors.MeilisearchApiError:
                # 创建索引
                index = self.client.create_index(
                    uid=self.index_name,
                    options={'primaryKey': 'id'}
                )

            # 配置可搜索字段和排序字段
            index.update_searchable_attributes([
                'name',
                'name_zh',
                'description',
                'description_zh',
                'tags',
                'tags_zh',
                'category_name',
                'category_name_zh',
                'programming_language'
            ])

            # 配置排序字段
            index.update_sortable_attributes([
                'github_stars',
                'view_count',
                'rating_avg',
                'download_count',
                'created_at',
                'updated_at'
            ])

            # 配置过滤字段
            index.update_filterable_attributes([
                'category_id',
                'status',
                'programming_language',
                'is_featured',
                'is_verified',
                'tags',
                'tags_zh',
            ])

            # 配置显示字段
            index.update_displayed_attributes([
                'id',
                'name',
                'name_zh',
                'description',
                'description_zh',
                'tags',
                'tags_zh',
                'category_id',
                'category_name',
                'category_name_zh',
                'logo_url',
                'github_repo',
                'official_url',
                'github_stars',
                'view_count',
                'rating_avg',
                'download_count',
                'programming_language',
                'current_version',
                'is_featured',
                'is_verified',
                'created_at',
                'updated_at'
            ])

            logger.info("Meilisearch索引配置完成")
        except Exception as e:
            logger.error(f"配置Meilisearch索引失败: {e}")

    async def index_tool(self, tool_data: Dict[str, Any]):
        """索引单个工具"""
        if not self._initialized or not self.client:
            return

        try:
            # 准备索引数据
            document = {
                'id': tool_data['id'],
                'category_id': tool_data.get('category_id'),
                'github_repo': tool_data.get('github_repo'),
                'official_url': tool_data.get('official_url'),
                'logo_url': tool_data.get('logo_url'),
                'programming_language': tool_data.get('programming_language'),
                'current_version': tool_data.get('current_version'),
                'github_stars': tool_data.get('github_stars', 0),
                'download_count': tool_data.get('download_count', 0),
                'view_count': tool_data.get('view_count', 0),
                'rating_avg': tool_data.get('rating_avg', 0.0),
                'is_featured': tool_data.get('is_featured', False),
                'is_verified': tool_data.get('is_verified', False),
                'status': tool_data.get('status', 'pending'),
                'created_at': tool_data.get('created_at', datetime.utcnow().isoformat()),
                'updated_at': tool_data.get('updated_at', datetime.utcnow().isoformat()),
            }

            # 添加多语言字段
            translations = tool_data.get('translations', [])
            for trans in translations:
                locale = trans.get('locale', 'en')
                if locale == 'en':
                    document['name'] = trans.get('name', '')
                    document['description'] = trans.get('description', '')
                    document['tags'] = trans.get('tags', [])
                elif locale == 'zh':
                    document['name_zh'] = trans.get('name', '')
                    document['description_zh'] = trans.get('description', '')
                    document['tags_zh'] = trans.get('tags', [])

            # 添加分类信息
            category = tool_data.get('category')
            if category:
                document['category_name'] = category.get('name_en', '')
                document['category_name_zh'] = category.get('name_zh', '')

            # 添加或更新文档
            index = self.client.index(self.index_name)
            index.update_documents([document], primary_key='id')

            logger.info(f"工具 {tool_data['id']} 已索引到Meilisearch")
        except Exception as e:
            logger.error(f"索引工具 {tool_data.get('id')} 失败: {e}")

    async def index_tools_batch(self, tools_data: List[Dict[str, Any]]):
        """批量索引工具"""
        if not self._initialized or not self.client:
            return

        try:
            documents = []
            for tool_data in tools_data:
                document = {
                    'id': tool_data['id'],
                    'category_id': tool_data.get('category_id'),
                    'github_repo': tool_data.get('github_repo'),
                    'official_url': tool_data.get('official_url'),
                    'logo_url': tool_data.get('logo_url'),
                    'programming_language': tool_data.get('programming_language'),
                    'current_version': tool_data.get('current_version'),
                    'github_stars': tool_data.get('github_stars', 0),
                    'download_count': tool_data.get('download_count', 0),
                    'view_count': tool_data.get('view_count', 0),
                    'rating_avg': tool_data.get('rating_avg', 0.0),
                    'is_featured': tool_data.get('is_featured', False),
                    'is_verified': tool_data.get('is_verified', False),
                    'status': tool_data.get('status', 'pending'),
                    'created_at': tool_data.get('created_at', datetime.utcnow().isoformat()),
                    'updated_at': tool_data.get('updated_at', datetime.utcnow().isoformat()),
                }

                # 添加多语言字段
                translations = tool_data.get('translations', [])
                for trans in translations:
                    locale = trans.get('locale', 'en')
                    if locale == 'en':
                        document['name'] = trans.get('name', '')
                        document['description'] = trans.get('description', '')
                        document['tags'] = trans.get('tags', [])
                    elif locale == 'zh':
                        document['name_zh'] = trans.get('name', '')
                        document['description_zh'] = trans.get('description', '')
                        document['tags_zh'] = trans.get('tags', [])

                # 添加分类信息
                category = tool_data.get('category')
                if category:
                    document['category_name'] = category.get('name_en', '')
                    document['category_name_zh'] = category.get('name_zh', '')

                documents.append(document)

            # 批量更新文档
            index = self.client.index(self.index_name)
            index.update_documents(documents, primary_key='id')

            logger.info(f"已批量索引 {len(documents)} 个工具到Meilisearch")
        except Exception as e:
            logger.error(f"批量索引工具失败: {e}")

    async def search(
        self,
        query: str,
        limit: int = 20,
        offset: int = 0,
        category_id: Optional[int] = None,
        sort: Optional[List[str]] = None,
        filters: Optional[str] = None,
        tags: Optional[List[str]] = None,
        highlight_pre_tag: str = '<em>',
        highlight_post_tag: str = '</em>',
        attributes_to_highlight: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        执行搜索（支持高亮和过滤）

        Args:
            query: 搜索查询
            limit: 返回结果数量
            offset: 偏移量
            category_id: 分类ID过滤
            sort: 排序规则，例如 ['github_stars:desc', 'rating_avg:desc']
            filters: 过滤条件，例如 'category_id = 1 AND status = "approved"'
            highlight_pre_tag: 高亮开始标签
            highlight_post_tag: 高亮结束标签
            attributes_to_highlight: 需要高亮的字段列表

        Returns:
            搜索结果字典（含高亮）
        """
        if not self._initialized or not self.client:
            logger.warning("Meilisearch未初始化，返回空结果")
            return {
                'hits': [],
                'estimatedTotalHits': 0,
                'limit': limit,
                'offset': offset,
                'processingTimeMs': 0
            }

        try:
            index = self.client.index(self.index_name)

            # 构建搜索参数
            search_params: Dict[str, Any] = {
                'limit': limit,
                'offset': offset,
            }

            # 添加排序
            if sort:
                search_params['sort'] = sort

            # 添加过滤
            filter_conditions = []

            # 默认只显示已批准的工具
            filter_conditions.append('status = "approved"')

            if category_id is not None:
                filter_conditions.append(f'category_id = {category_id}')

            if filters:
                filter_conditions.append(filters)

            # 多标签过滤 (AND logic: tool must have ALL specified tags)
            if tags:
                for tag in tags:
                    # Match tag in either English or Chinese tags array
                    filter_conditions.append(f'(tags = "{tag}" OR tags_zh = "{tag}")')

            if filter_conditions:
                search_params['filter'] = filter_conditions

            # 高亮配置
            if attributes_to_highlight is None:
                attributes_to_highlight = ['name', 'name_zh', 'description', 'description_zh', 'tags', 'tags_zh']

            search_params['attributesToHighlight'] = attributes_to_highlight
            search_params['highlightPreTag'] = highlight_pre_tag
            search_params['highlightPostTag'] = highlight_post_tag

            # 执行搜索
            search_results = index.search(query, search_params)

            return {
                'hits': search_results.get('hits', []),
                'estimatedTotalHits': search_results.get('estimatedTotalHits', 0),
                'limit': limit,
                'offset': offset,
                'processingTimeMs': search_results.get('processingTimeMs', 0),
                'query': query,
            }
        except Exception as e:
            logger.error(f"Meilisearch搜索失败: {e}")
            return {
                'hits': [],
                'estimatedTotalHits': 0,
                'limit': limit,
                'offset': offset,
                'processingTimeMs': 0
            }

    async def get_suggestions(
        self,
        query: str,
        limit: int = 5,
    ) -> List[str]:
        """
        获取搜索建议（用于 autocomplete）
        通过在索引的 name/name_zh 字段上做前缀匹配实现

        Args:
            query: 查询前缀
            limit: 返回数量

        Returns:
            建议列表
        """
        if not self._initialized or not self.client:
            return []

        try:
            index = self.client.index(self.index_name)
            # 使用 search 方法获取前缀匹配结果
            search_params = {
                'limit': limit,
                'attributesToRetrieve': ['name', 'name_zh'],
                'filter': 'status = "approved"',
            }
            results = index.search(query, search_params)

            suggestions: List[str] = []
            seen = set()
            for hit in results.get('hits', []):
                name = hit.get('name', '')
                name_zh = hit.get('name_zh', '')
                if name and name not in seen:
                    suggestions.append(name)
                    seen.add(name)
                if name_zh and name_zh not in seen:
                    suggestions.append(name_zh)
                    seen.add(name_zh)
                if len(suggestions) >= limit:
                    break

            return suggestions[:limit]
        except Exception as e:
            logger.error(f"Meilisearch建议获取失败: {e}")
            return []

    async def delete_tool(self, tool_id: int):
        """从索引中删除工具"""
        if not self._initialized or not self.client:
            return

        try:
            index = self.client.index(self.index_name)
            index.delete_document(tool_id)
            logger.info(f"工具 {tool_id} 已从Meilisearch索引中删除")
        except Exception as e:
            logger.error(f"删除工具 {tool_id} 失败: {e}")

    async def get_stats(self) -> Optional[Dict[str, Any]]:
        """获取Meilisearch统计信息"""
        if not self._initialized or not self.client:
            return None

        try:
            stats = self.client.get_stats()
            return stats
        except Exception as e:
            logger.error(f"获取Meilisearch统计信息失败: {e}")
            return None

    def is_available(self) -> bool:
        """检查Meilisearch是否可用"""
        return self._initialized


# 创建全局实例
meilisearch_service = MeilisearchService()
