"""Vision-Language Model service for image analysis (MULT-01, MULT-03)."""

import base64
import logging

from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI

from app.core.config import settings

logger = logging.getLogger(__name__)


class VLMService:
    """VLM service for herb identification and tongue diagnosis.

    Uses ChatOpenAI with image_url content format for VLM API calls.
    Configured separately from text LLM providers per D-16.
    """

    def __init__(self) -> None:
        if not settings.VLM_API_KEY:
            logger.warning(
                "VLM API key not configured, image analysis unavailable",
                extra={"setting": "VLM_API_KEY"},
            )
            self._llm: ChatOpenAI | None = None
            return

        self._llm = ChatOpenAI(
            api_key=settings.VLM_API_KEY,
            base_url=settings.VLM_BASE_URL,
            model=settings.VLM_MODEL_NAME,
            temperature=0,
        )
        logger.info(
            "VLM service initialized",
            extra={
                "provider": settings.VLM_PROVIDER,
                "model": settings.VLM_MODEL_NAME,
                "base_url": settings.VLM_BASE_URL,
            },
        )

    @property
    def available(self) -> bool:
        """VLM 服务是否可用。"""
        return self._llm is not None

    async def analyze_image(self, image_bytes: bytes, prompt: str) -> str:
        """发送图片到 VLM API 获取分析结果。

        Args:
            image_bytes: 图片二进制数据
            prompt: 分析提示词

        Returns:
            VLM 分析结果文本

        Raises:
            RuntimeError: VLM 服务未配置时抛出
        """
        if self._llm is None:
            raise RuntimeError("VLM service not configured (VLM_API_KEY is empty)")

        encoded = base64.b64encode(image_bytes).decode("utf-8")
        message = HumanMessage(
            content=[
                {"type": "text", "text": prompt},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{encoded}"},
                },
            ]
        )
        response = await self._llm.ainvoke([message])
        return str(response.content)
