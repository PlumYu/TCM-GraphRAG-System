"""Redis exact-match cache for retrieval results (STAB-04, D-04/D-05/D-06)."""

import hashlib
import logging

import orjson
import redis.asyncio as aioredis

logger = logging.getLogger(__name__)

# Default TTL: 1 hour (D-06)
DEFAULT_TTL = 3600


class CacheService:
    """Exact-match query cache backed by Redis.

    Caches retrieval results only (not LLM responses, per D-05).
    Uses exact string matching (not semantic similarity, per D-04).
    """

    def __init__(self, redis_client: aioredis.Redis) -> None:
        self._redis = redis_client

    def _cache_key(self, query: str, collection: str) -> str:
        """Build deterministic cache key from query + collection."""
        normalized = query.strip().lower()
        query_hash = hashlib.sha256(normalized.encode()).hexdigest()[:16]
        return f"tcm:retrieval:{collection}:{query_hash}"

    async def get(self, query: str, collection: str) -> dict | None:
        """Look up cached retrieval result. Returns None on miss."""
        key = self._cache_key(query, collection)
        raw = await self._redis.get(key)
        if raw is None:
            return None
        return orjson.loads(raw)

    async def set(
        self, query: str, collection: str, data: dict, ttl: int = DEFAULT_TTL
    ) -> None:
        """Cache a retrieval result with TTL."""
        key = self._cache_key(query, collection)
        await self._redis.set(key, orjson.dumps(data), ex=ttl)

    async def invalidate_collection(self, collection: str) -> int:
        """Delete all cached entries for a collection.

        Called when knowledge base data changes (CRUD, document uploads).
        """
        pattern = f"tcm:retrieval:{collection}:*"
        count = 0
        async for key in self._redis.scan_iter(match=pattern, count=100):
            await self._redis.delete(key)
            count += 1
        logger.info(
            "Cache invalidation completed",
            extra={"collection": collection, "invalidated_count": count},
        )
        return count
