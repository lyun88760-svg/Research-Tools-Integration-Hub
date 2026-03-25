"""
LLM 服务层 - 多模型提供商支持
支持 DeepSeek、OpenAI、智谱（Zhipu）三大提供商
为 AI 助手提供模块化的 LLM 调用接口，支持流式响应
"""
import asyncio
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, AsyncGenerator

import openai
from openai import AsyncOpenAI

from app.core.config import settings
from app.services.rag_service import get_openai_config


# =====================================================
# LLMProvider 抽象基类
# =====================================================
class LLMProvider(ABC):
    """LLM 提供商抽象基类"""

    # 提供商默认配置
    API_BASE: str = ""
    MODELS: List[str] = []

    @abstractmethod
    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        stream: bool = True,
        **kwargs
    ) -> AsyncGenerator:
        """
        发送对话请求

        Args:
            messages: 对话消息列表 [{"role": "user", "content": "..."}]
            model: 模型名称（可选，默认使用提供商默认模型）
            stream: 是否使用流式响应
            **kwargs: 其他参数（如 temperature, max_tokens 等）

        Yields:
            str: 流式返回的文本片段
        """
        pass

    @abstractmethod
    async def reasoning(
        self,
        prompt: str,
        model: Optional[str] = None,
        stream: bool = True,
        **kwargs
    ) -> AsyncGenerator:
        """
        推理请求（适用于带思考过程的模型如 DeepSeek Reasoner）

        Args:
            prompt: 输入提示
            model: 模型名称
            stream: 是否使用流式响应
            **kwargs: 其他参数

        Yields:
            str: 流式返回的推理过程/结果
        """
        pass


# =====================================================
# DeepSeek 提供商
# =====================================================
class DeepSeekProvider(LLMProvider):
    """DeepSeek AI 提供商"""

    API_BASE = "https://api.deepseek.com"
    MODELS = ["deepseek-chat", "deepseek-reasoner"]

    def __init__(self, api_key: str, api_base: Optional[str] = None, default_model: str = "deepseek-chat"):
        self.api_key = api_key
        self.api_base = api_base or self.API_BASE
        self.default_model = default_model
        self._client: Optional[AsyncOpenAI] = None

    async def _get_client(self) -> AsyncOpenAI:
        """获取或创建 OpenAI 客户端"""
        if self._client is None:
            self._client = AsyncOpenAI(
                api_key=self.api_key,
                base_url=self.api_base
            )
        return self._client

    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        stream: bool = True,
        **kwargs
    ) -> AsyncGenerator:
        client = await self._get_client()
        model = model or self.default_model

        # deepseek-chat 不支持 reasoning_effort 参数
        chat_kwargs = {k: v for k, v in kwargs.items() if k != "reasoning_effort"}

        response = await client.chat.completions.create(
            model=model,
            messages=messages,
            stream=stream,
            **chat_kwargs
        )

        if stream:
            async for chunk in response:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        else:
            yield response.choices[0].message.content

    async def reasoning(
        self,
        prompt: str,
        model: Optional[str] = None,
        stream: bool = True,
        **kwargs
    ) -> AsyncGenerator:
        """
        DeepSeek 推理接口
        使用 deepseek-reasoner 模型进行推理
        """
        client = await self._get_client()
        model = model or "deepseek-reasoner"

        messages = [
            {"role": "user", "content": prompt}
        ]

        # reasoning_effort 参数控制推理深度（low/medium/high）
        reasoning_effort = kwargs.pop("reasoning_effort", "medium")

        response = await client.chat.completions.create(
            model=model,
            messages=messages,
            stream=stream,
            reasoning_effort=reasoning_effort,
            **kwargs
        )

        if stream:
            async for chunk in response:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        else:
            yield response.choices[0].message.content


# =====================================================
# OpenAI 提供商
# =====================================================
class OpenAIProvider(LLMProvider):
    """OpenAI 提供商"""

    API_BASE = "https://api.openai.com/v1"
    MODELS = ["gpt-4", "gpt-4o", "gpt-3.5-turbo"]

    def __init__(self, api_key: str, api_base: Optional[str] = None, default_model: str = "gpt-4"):
        self.api_key = api_key
        self.api_base = api_base or self.API_BASE
        self.default_model = default_model
        self._client: Optional[AsyncOpenAI] = None

    async def _get_client(self) -> AsyncOpenAI:
        """获取或创建 OpenAI 客户端"""
        if self._client is None:
            self._client = AsyncOpenAI(
                api_key=self.api_key,
                base_url=self.api_base
            )
        return self._client

    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        stream: bool = True,
        **kwargs
    ) -> AsyncGenerator:
        client = await self._get_client()
        model = model or self.default_model

        response = await client.chat.completions.create(
            model=model,
            messages=messages,
            stream=stream,
            **kwargs
        )

        if stream:
            async for chunk in response:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        else:
            yield response.choices[0].message.content

    async def reasoning(
        self,
        prompt: str,
        model: Optional[str] = None,
        stream: bool = True,
        **kwargs
    ) -> AsyncGenerator:
        """
        OpenAI 推理接口
        GPT-4 系列不支持专门的 reasoning 模式，直接使用 chat 接口
        """
        messages = [
            {"role": "user", "content": prompt}
        ]
        async for chunk in self.chat(messages, model=model, stream=stream, **kwargs):
            yield chunk


# =====================================================
# 智谱（Zhipu）提供商
# =====================================================
class ZhipuProvider(LLMProvider):
    """智谱 AI 提供商 (Zhipu AI / BigModel)"""

    API_BASE = "https://open.bigmodel.cn/api/paas/v4"
    MODELS = ["glm-4", "glm-4-plus", "glm-3-turbo"]

    def __init__(self, api_key: str, api_base: Optional[str] = None, default_model: str = "glm-4"):
        self.api_key = api_key
        self.api_base = api_base or self.API_BASE
        self.default_model = default_model
        self._client: Optional[AsyncOpenAI] = None

    async def _get_client(self) -> AsyncOpenAI:
        """获取或创建 OpenAI 客户端"""
        if self._client is None:
            self._client = AsyncOpenAI(
                api_key=self.api_key,
                base_url=self.api_base
            )
        return self._client

    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        stream: bool = True,
        **kwargs
    ) -> AsyncGenerator:
        client = await self._get_client()
        model = model or self.default_model

        response = await client.chat.completions.create(
            model=model,
            messages=messages,
            stream=stream,
            **kwargs
        )

        if stream:
            async for chunk in response:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        else:
            yield response.choices[0].message.content

    async def reasoning(
        self,
        prompt: str,
        model: Optional[str] = None,
        stream: bool = True,
        **kwargs
    ) -> AsyncGenerator:
        """
        智谱推理接口
        智谱 GLM-4 系列支持 GLM-4-Plus 等模型，但主要使用 chat 接口
        """
        messages = [
            {"role": "user", "content": prompt}
        ]
        async for chunk in self.chat(messages, model=model, stream=stream, **kwargs):
            yield chunk


# =====================================================
# LLMService 主服务类
# =====================================================
class LLMService:
    """LLM 服务主类 - 支持多提供商切换"""

    # 提供商注册表
    PROVIDERS = {
        "deepseek": DeepSeekProvider,
        "openai": OpenAIProvider,
        "zhipu": ZhipuProvider,
    }

    # 提供商默认 API Base
    PROVIDER_API_BASES = {
        "deepseek": "https://api.deepseek.com",
        "openai": "https://api.openai.com/v1",
        "zhipu": "https://open.bigmodel.cn/api/paas/v4",
    }

    # 提供商默认模型
    PROVIDER_DEFAULT_MODELS = {
        "deepseek": "deepseek-chat",
        "openai": "gpt-4",
        "zhipu": "glm-4",
    }

    def __init__(
        self,
        provider_type: str,
        api_key: Optional[str] = None,
        api_base: Optional[str] = None,
        default_model: Optional[str] = None
    ):
        """
        初始化 LLM 服务

        Args:
            provider_type: 提供商类型 ("deepseek", "openai", "zhipu")
            api_key: API 密钥（可选，默认从配置/环境变量读取）
            api_base: API Base URL（可选）
            default_model: 默认模型（可选）
        """
        if provider_type not in self.PROVIDERS:
            raise ValueError(
                f"Unknown provider: {provider_type}. "
                f"Available: {list(self.PROVIDERS.keys())}"
            )

        self.provider_type = provider_type
        self._api_key = api_key
        self._api_base = api_base or self.PROVIDER_API_BASES.get(provider_type)
        self._default_model = default_model or self.PROVIDER_DEFAULT_MODELS.get(provider_type)
        self._provider: Optional[LLMProvider] = None

    async def _get_provider(self) -> LLMProvider:
        """获取或创建 Provider 实例"""
        if self._provider is None:
            # 获取 API Key
            api_key = self._api_key
            if not api_key:
                api_key, _ = await get_openai_config()
            if not api_key:
                raise ValueError(
                    f"API key not configured for provider '{self.provider_type}'. "
                    "Please set it in Admin > Settings > AI Settings"
                )

            provider_class = self.PROVIDERS[self.provider_type]
            self._provider = provider_class(
                api_key=api_key,
                api_base=self._api_base,
                default_model=self._default_model
            )

        return self._provider

    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        stream: bool = True,
        **kwargs
    ) -> AsyncGenerator:
        """
        发送对话请求

        Args:
            messages: 对话消息列表
            model: 模型名称（可选）
            stream: 是否流式响应
            **kwargs: 其他参数（temperature, max_tokens 等）

        Yields:
            str: 流式返回的文本片段
        """
        provider = await self._get_provider()
        async for chunk in provider.chat(messages, model=model, stream=stream, **kwargs):
            yield chunk

    async def reasoning(
        self,
        prompt: str,
        model: Optional[str] = None,
        stream: bool = True,
        **kwargs
    ) -> AsyncGenerator:
        """
        推理请求

        Args:
            prompt: 输入提示
            model: 模型名称
            stream: 是否流式响应
            **kwargs: 其他参数

        Yields:
            str: 流式返回的推理内容
        """
        provider = await self._get_provider()
        async for chunk in provider.reasoning(prompt, model=model, stream=stream, **kwargs):
            yield chunk

    async def chat_with_context(
        self,
        query: str,
        context: List[str],
        system_prompt: Optional[str] = None,
        stream: bool = True,
        **kwargs
    ) -> AsyncGenerator:
        """
        基于上下文进行对话（用于 RAG 场景）

        Args:
            query: 用户查询
            context: 上下文文档列表
            system_prompt: 系统提示（可选）
            stream: 是否流式响应
            **kwargs: 其他参数

        Yields:
            str: 流式返回的文本片段

        Example:
            context = [
                "- Tool A: Description of tool A",
                "- Tool B: Description of tool B"
            ]
            async for chunk in llm_service.chat_with_context(
                "Which tool is better for X?",
                context
            ):
                print(chunk, end="")
        """
        # 构建系统提示
        if system_prompt is None:
            system_prompt = "You are a helpful AI assistant."

        # 构建用户消息（包含上下文）
        context_text = "\n\n".join(context)
        user_content = f"""Based on the following context:

{context_text}

User question: {query}

Please provide a helpful and accurate response based on the context above."""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content}
        ]

        async for chunk in self.chat(messages, stream=stream, **kwargs):
            yield chunk


# =====================================================
# 工厂函数
# =====================================================
async def create_llm_service(
    provider_type: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
    default_model: Optional[str] = None
) -> LLMService:
    """
    创建 LLM 服务的工厂函数

    Args:
        provider_type: 提供商类型
        api_key: API 密钥
        api_base: API Base URL
        default_model: 默认模型

    Returns:
        LLMService 实例
    """
    return LLMService(
        provider_type=provider_type,
        api_key=api_key,
        api_base=api_base,
        default_model=default_model
    )


# =====================================================
# 全局实例（按需创建）
# =====================================================
# 注意：全局实例应该在首次使用时创建，避免在模块加载时检查数据库连接
# 推荐使用 create_llm_service() 工厂函数
