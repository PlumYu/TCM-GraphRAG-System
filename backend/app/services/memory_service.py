"""基于 Mem0 + Qdrant 后端的记忆服务（MEMO-01）。

为中医 Agent 提供持久化用户记忆，包括体质、过敏史、偏好及对话历史。
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any

from tenacity import (
    before_sleep_log,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.core.config import settings

logger = logging.getLogger(__name__)

_mem0_retry = retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=0.5, min=0.5, max=2),
    retry=retry_if_exception_type((ConnectionError, TimeoutError, OSError)),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)

# Mem0 Memory 客户端 - 延迟加载
_memory_client = None


def _get_memory_client():
    """获取或创建 Mem0 Memory 客户端（延迟初始化）。"""
    global _memory_client
    if _memory_client is not None:
        return _memory_client

    try:
        from mem0 import Memory

        config = {
            "vector_store": {
                "provider": "qdrant",
                "config": {
                    "collection_name": settings.MEM0_COLLECTION,
                    "host": settings.QDRANT_HOST,
                    "port": settings.QDRANT_PORT,
                    "embedding_model_dims": 1024,
                },
            },
            "llm": {
                "provider": "openai",
                "config": {
                    "model": settings.LLM_MODEL_NAME or "qwen-plus",
                    "api_key": settings.LLM_API_KEY_RESOLVED,
                    "openai_base_url": settings.LLM_BASE_URL
                    or "https://dashscope.aliyuncs.com/compatible-mode/v1",
                },
            },
            "embedder": {
                "provider": "huggingface",
                "config": {
                    "model": settings.MEM0_EMBEDDING_MODEL,
                    "embedding_dims": 1024,
                },
            },
        }

        # 若配置了 API key 则添加
        if settings.QDRANT_API_KEY:
            config["vector_store"]["config"]["api_key"] = settings.QDRANT_API_KEY

        _memory_client = Memory.from_config(config)
        logger.info(
            "Mem0 客户端初始化成功",
            extra={
                "collection": settings.MEM0_COLLECTION,
                "qdrant_host": settings.QDRANT_HOST,
            },
        )
        return _memory_client

    except ImportError:
        logger.warning("mem0ai 未安装，记忆服务已禁用")
        return None
    except Exception as e:
        logger.error("Mem0 客户端初始化失败", extra={"error": str(e)})
        return None


class MemoryService:
    """Mem0 记忆服务封装，提供用户记忆的 CRUD 操作。"""

    _instance: "MemoryService | None" = None

    def __init__(self):
        """初始化 MemoryService。"""
        self._memory = None  # 延迟加载

    @classmethod
    def get_instance(cls) -> "MemoryService":
        """获取单例实例。"""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @property
    def memory(self):
        """获取记忆客户端（首次访问时延迟加载）。"""
        if self._memory is None:
            self._memory = _get_memory_client()
        return self._memory

    def _calculate_expiry(self, category: str) -> datetime | None:
        """根据分类计算过期时间（MEMO-06）。"""
        if category == "constitution":
            # 体质类型：永久保留
            return datetime.now() + timedelta(
                days=settings.MEMORY_TTL_CONSTITUTION_DAYS
            )
        elif category in ("symptoms", "history"):
            # 症状和历史：30 天过期
            return datetime.now() + timedelta(days=settings.MEMORY_TTL_SYMPTOM_DAYS)
        else:
            # 其他类型（过敏、偏好）：永久保留
            return datetime.now() + timedelta(
                days=settings.MEMORY_TTL_CONSTITUTION_DAYS
            )

    @_mem0_retry
    async def add_memory(
        self,
        user_id: str,
        content: str,
        category: str = "history",
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """
        添加用户记忆（MEMO-03）。

        Args:
            user_id: 用户 ID
            content: 记忆内容
            category: 记忆分类（constitution/allergies/preferences/history/symptoms）
            metadata: 附加元数据

        Returns:
            记忆 ID
        """
        if self.memory is None:
            logger.warning("记忆服务不可用，跳过添加")
            return ""

        expires_at = self._calculate_expiry(category)

        full_metadata = {
            "category": category,
            "user_id": user_id,
            **(metadata or {}),
        }
        if expires_at:
            full_metadata["expires_at"] = expires_at.isoformat()

        try:
            # Mem0 同步 API - 在线程中运行以避免阻塞事件循环
            result = await asyncio.to_thread(
                self.memory.add,
                content,
                user_id=user_id,
                metadata=full_metadata,
            )

            memory_id = ""
            if result:
                results_list = result.get("results", [])
                if results_list:
                    memory_id = results_list[0].get("id", "")
                else:
                    memory_id = result.get("id", "")

            logger.info(
                "记忆已添加",
                extra={
                    "user_id": user_id,
                    "category": category,
                    "memory_id": memory_id,
                },
            )

            return memory_id

        except (ConnectionError, TimeoutError, OSError):
            raise  # Let tenacity handle transient errors
        except Exception as e:
            logger.error(
                "记忆添加失败",
                extra={"user_id": user_id, "category": category, "error": str(e)},
            )
            return ""

    @_mem0_retry
    async def get_user_memories(self, user_id: str) -> dict[str, Any]:
        """
        获取用户所有记忆，按分类组织（MEMO-02）。

        Returns:
            {
                "constitution": str | None,
                "allergies": list[str],
                "preferences": list[str],
                "history": list[str],
            }
        """
        if self.memory is None:
            logger.warning("记忆服务不可用，返回空记忆")
            return {
                "constitution": None,
                "allergies": [],
                "preferences": [],
                "history": [],
            }

        try:
            raw_result = await asyncio.to_thread(self.memory.get_all, user_id=user_id)
            memories = (
                raw_result.get("results", [])
                if isinstance(raw_result, dict)
                else raw_result
            )

            result: dict[str, Any] = {
                "constitution": None,
                "allergies": [],
                "preferences": [],
                "history": [],
            }

            for m in memories:
                category = m.get("metadata", {}).get("category", "history")
                content = m.get("memory", "")

                if category == "constitution":
                    result["constitution"] = content
                elif category in result:
                    if isinstance(result[category], list):
                        result[category].append(content)

            logger.info(
                "记忆获取成功",
                extra={"user_id": user_id, "count": len(memories)},
            )

            return result

        except (ConnectionError, TimeoutError, OSError):
            raise  # Let tenacity handle transient errors
        except Exception as e:
            logger.error("记忆获取失败", extra={"user_id": user_id, "error": str(e)})
            return {
                "constitution": None,
                "allergies": [],
                "preferences": [],
                "history": [],
            }

    @_mem0_retry
    async def search_memories(
        self,
        user_id: str,
        query: str,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        """搜索相关记忆。"""
        if self.memory is None:
            return []

        try:
            raw_results = await asyncio.to_thread(
                self.memory.search, query, user_id=user_id, limit=limit
            )
            results = (
                raw_results.get("results", [])
                if isinstance(raw_results, dict)
                else raw_results
            )

            return [
                {
                    "id": r.get("id"),
                    "content": r.get("memory"),
                    "score": r.get("score"),
                    "category": r.get("metadata", {}).get("category"),
                }
                for r in results
            ]

        except (ConnectionError, TimeoutError, OSError):
            raise  # Let tenacity handle transient errors
        except Exception as e:
            logger.error("记忆搜索失败", extra={"error": str(e)})
            return []

    @_mem0_retry
    async def delete_memory(self, memory_id: str) -> bool:
        """
        删除指定记忆（MEMO-05）。

        Returns:
            是否删除成功
        """
        if self.memory is None:
            return False

        try:
            await asyncio.to_thread(self.memory.delete, memory_id)
            logger.info("记忆已删除", extra={"memory_id": memory_id})
            return True

        except (ConnectionError, TimeoutError, OSError):
            raise  # Let tenacity handle transient errors
        except Exception as e:
            logger.error(
                "记忆删除失败",
                extra={"memory_id": memory_id, "error": str(e)},
            )
            return False

    @_mem0_retry
    async def get_memory_by_id(self, memory_id: str) -> dict[str, Any] | None:
        """根据 ID 获取单条记忆。"""
        if self.memory is None:
            return None

        try:
            memory = await asyncio.to_thread(self.memory.get, memory_id)
            return memory if memory else None

        except Exception:
            # 回退方案：部分 Mem0 版本不支持直接 get()
            try:
                raw = await asyncio.to_thread(self.memory.get_all)
                memories = raw.get("results", []) if isinstance(raw, dict) else raw
                for m in memories:
                    if m.get("id") == memory_id:
                        return m
            except Exception as e:
                logger.error("按 ID 获取记忆失败", extra={"error": str(e)})
            return None
