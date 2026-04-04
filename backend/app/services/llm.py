"""统一 LLM 服务，通过 ChatOpenAI 兼容接口支持 Qwen、GLM、DeepSeek 等多模型供应商。"""

import logging
from typing import AsyncIterator, Dict, List

from langchain_openai import ChatOpenAI

from app.core.config import settings

logger = logging.getLogger(__name__)


class LLMService:
    """
    统一 LLM 服务，支持多供应商切换。

    通过 LLM_PROVIDER 环境变量控制供应商切换。
    所有供应商均通过 ChatOpenAI 兼容接口调用。
    """

    _instance = None
    _llm: ChatOpenAI = None

    # 供应商配置映射（参考 RESEARCH.md Pattern 4）
    PROVIDER_CONFIGS = {
        "qwen": {
            "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "default_model": "qwen-plus",
        },
        "glm": {
            "base_url": "https://open.bigmodel.cn/api/paas/v4/",
            "default_model": "glm-4",
        },
        "deepseek": {
            "base_url": "https://api.deepseek.com/v1",
            "default_model": "deepseek-chat",
        },
    }

    def __new__(cls):
        """单例模式，确保全局只有一个 LLM 实例。"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        """根据供应商配置初始化 ChatOpenAI 实例。"""
        provider = settings.LLM_PROVIDER.lower()
        if provider not in self.PROVIDER_CONFIGS:
            logger.warning(
                "未知的 LLM 供应商，回退到 qwen",
                extra={"requested": provider, "fallback": "qwen"},
            )
            provider = "qwen"

        config = self.PROVIDER_CONFIGS[provider]

        # 允许通过 settings 覆盖（参考 CONTEXT.md）
        base_url = settings.LLM_BASE_URL or config["base_url"]
        model = settings.LLM_MODEL_NAME or config["default_model"]
        api_key = settings.LLM_API_KEY_RESOLVED  # 处理向后兼容

        self._llm = ChatOpenAI(
            api_key=api_key,
            base_url=base_url,
            model=model,
            temperature=0,  # 沿用 nodes.py 中的模式
        )

        logger.info(
            "LLM 服务初始化完成",
            extra={
                "provider": provider,
                "model": model,
                "base_url": base_url,
            },
        )

    def get_llm(self) -> ChatOpenAI:
        """获取 ChatOpenAI 实例供直接使用。"""
        return self._llm

    async def call(self, messages: List[Dict]) -> str:
        """
        非流式调用。

        Args:
            messages: 消息字典列表，包含 role 和 content

        Returns:
            响应内容字符串
        """
        response = await self._llm.ainvoke(messages)
        return response.content

    async def stream(self, messages: List[Dict]) -> AsyncIterator[str]:
        """
        流式调用，用于 SSE 响应。

        Args:
            messages: 消息字典列表，包含 role 和 content

        Yields:
            文本片段字符串
        """
        async for chunk in self._llm.astream(messages):
            yield chunk.content


# 全局单例实例
llm_service = LLMService()
