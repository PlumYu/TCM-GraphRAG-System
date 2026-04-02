"""Memory service using Mem0 with Qdrant backend (MEMO-01).

Provides persistent user memory for TCM agent including constitution,
allergies, preferences, and conversation history.
"""

import logging
from datetime import datetime, timedelta
from typing import Any

from app.core.config import settings

logger = logging.getLogger(__name__)

# Mem0 Memory client - lazy loaded
_memory_client = None


def _get_memory_client():
    """Get or create Mem0 Memory client (lazy initialization)."""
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
                },
            },
            "llm": {
                "provider": "openai",
                "config": {
                    "model": settings.LLM_MODEL_NAME or "qwen-plus",
                    "api_key": settings.LLM_API_KEY_RESOLVED,
                    "base_url": settings.LLM_BASE_URL
                    or "https://dashscope.aliyuncs.com/compatible-mode/v1",
                },
            },
            "embedder": {
                "provider": "huggingface",
                "config": {
                    "model": settings.MEM0_EMBEDDING_MODEL,
                },
            },
        }

        # Add API key if configured
        if settings.QDRANT_API_KEY:
            config["vector_store"]["config"]["api_key"] = settings.QDRANT_API_KEY

        _memory_client = Memory.from_config(config)
        logger.info(
            "Mem0 client initialized",
            extra={
                "collection": settings.MEM0_COLLECTION,
                "qdrant_host": settings.QDRANT_HOST,
            },
        )
        return _memory_client

    except ImportError:
        logger.warning("mem0ai not installed, memory service disabled")
        return None
    except Exception as e:
        logger.error(f"Failed to initialize Mem0 client: {e}")
        return None


class MemoryService:
    """Mem0 memory service wrapper with user memory CRUD operations."""

    _instance: "MemoryService | None" = None

    def __init__(self):
        """Initialize MemoryService."""
        self._memory = None  # Lazy loaded

    @classmethod
    def get_instance(cls) -> "MemoryService":
        """Get singleton instance."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @property
    def memory(self):
        """Get memory client (lazy load on first access)."""
        if self._memory is None:
            self._memory = _get_memory_client()
        return self._memory

    def _calculate_expiry(self, category: str) -> datetime | None:
        """Calculate expiry time based on category (MEMO-06)."""
        if category == "constitution":
            # Constitution type: permanent retention
            return datetime.now() + timedelta(
                days=settings.MEMORY_TTL_CONSTITUTION_DAYS
            )
        elif category in ("symptoms", "history"):
            # Symptom and history: 30 days expiry
            return datetime.now() + timedelta(days=settings.MEMORY_TTL_SYMPTOM_DAYS)
        else:
            # Other types (allergies, preferences): permanent
            return datetime.now() + timedelta(
                days=settings.MEMORY_TTL_CONSTITUTION_DAYS
            )

    async def add_memory(
        self,
        user_id: str,
        content: str,
        category: str = "history",
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """
        Add user memory (MEMO-03).

        Args:
            user_id: User ID
            content: Memory content
            category: Memory category (constitution/allergies/preferences/history/symptoms)
            metadata: Additional metadata

        Returns:
            Memory ID
        """
        if self.memory is None:
            logger.warning("Memory service unavailable, skipping add")
            return ""

        expires_at = self._calculate_expiry(category)

        full_metadata = {
            "category": category,
            "user_id": user_id,
            **(metadata or {}),
        }

        try:
            # Mem0 sync API - wrap in async context
            result = self.memory.add(
                content,
                user_id=user_id,
                metadata=full_metadata,
                expires_at=expires_at,
            )

            memory_id = result.get("id", "") if result else ""

            logger.info(
                "Memory added",
                extra={
                    "user_id": user_id,
                    "category": category,
                    "memory_id": memory_id,
                },
            )

            return memory_id

        except Exception as e:
            logger.error(
                f"Failed to add memory: {e}",
                extra={"user_id": user_id, "category": category},
            )
            return ""

    async def get_user_memories(self, user_id: str) -> dict[str, Any]:
        """
        Get all user memories organized by category (MEMO-02).

        Returns:
            {
                "constitution": str | None,
                "allergies": list[str],
                "preferences": list[str],
                "history": list[str],
            }
        """
        if self.memory is None:
            logger.warning("Memory service unavailable, returning empty memories")
            return {
                "constitution": None,
                "allergies": [],
                "preferences": [],
                "history": [],
            }

        try:
            memories = self.memory.get_all(user_id=user_id)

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
                "Memories retrieved",
                extra={"user_id": user_id, "count": len(memories)},
            )

            return result

        except Exception as e:
            logger.error(f"Failed to get memories: {e}", extra={"user_id": user_id})
            return {
                "constitution": None,
                "allergies": [],
                "preferences": [],
                "history": [],
            }

    async def search_memories(
        self,
        user_id: str,
        query: str,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        """Search relevant memories."""
        if self.memory is None:
            return []

        try:
            results = self.memory.search(query, user_id=user_id, limit=limit)

            return [
                {
                    "id": r.get("id"),
                    "content": r.get("memory"),
                    "score": r.get("score"),
                    "category": r.get("metadata", {}).get("category"),
                }
                for r in results
            ]

        except Exception as e:
            logger.error(f"Failed to search memories: {e}")
            return []

    async def delete_memory(self, memory_id: str) -> bool:
        """
        Delete specified memory (MEMO-05).

        Returns:
            Success status
        """
        if self.memory is None:
            return False

        try:
            self.memory.delete(memory_id)
            logger.info("Memory deleted", extra={"memory_id": memory_id})
            return True

        except Exception as e:
            logger.error(
                f"Failed to delete memory: {e}", extra={"memory_id": memory_id}
            )
            return False

    async def get_memory_by_id(self, memory_id: str) -> dict[str, Any] | None:
        """Get single memory by ID."""
        if self.memory is None:
            return None

        try:
            # Mem0 may not have direct get_by_id, use get_all and filter
            memories = self.memory.get_all()
            for m in memories:
                if m.get("id") == memory_id:
                    return m
            return None

        except Exception as e:
            logger.error(f"Failed to get memory by ID: {e}")
            return None


# Singleton export
memory_service = MemoryService.get_instance()
