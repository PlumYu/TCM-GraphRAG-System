"""向量检索服务，封装 Qdrant 客户端与 SentenceTransformer 嵌入模型。

提供嵌入生成、集合管理、数据写入和语义检索功能，
服务于中医药知识图谱的向量索引。
"""

import hashlib
import logging

from qdrant_client import QdrantClient
from qdrant_client.http.exceptions import UnexpectedResponse
from qdrant_client.models import Distance, PointStruct, VectorParams
from sentence_transformers import SentenceTransformer
from tenacity import (
    before_sleep_log,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.core.config import settings

logger = logging.getLogger(__name__)

_qdrant_retry = retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=0.5, min=0.5, max=2),
    retry=retry_if_exception_type((UnexpectedResponse, ConnectionError, TimeoutError)),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)

# BGE 查询指令前缀，用于中文检索任务
# 仅用于查询，不用于文档索引
BGE_QUERY_PREFIX = "为这个句子生成表示以用于检索相关文章："

# 集合配置
COLLECTIONS: dict[str, str] = {
    "tcm_drugs": "中药节点嵌入",
    "tcm_ingredients": "成分节点嵌入",
    "tcm_symptoms": "症状节点嵌入",
}

# bge-large-zh-v1.5 向量维度
VECTOR_DIMENSION = 1024


def stable_point_id(label: str, name: str) -> int:
    """根据 label+name 的哈希值生成稳定的整数 ID。

    NOTE: D-09 提到 "idempotency via neo4j_id"，但 Neo4j 内部的 id()
    在重启后不稳定（RESEARCH.md Pitfall 1）。基于哈希的 ID 是确定性的，
    支持幂等写入。neo4j_id 改存于 payload 中以便追溯源节点。

    使用前 16 个十六进制字符（64 位），在约 1000 节点的数据集中足够避免碰撞。
    """
    hash_hex = hashlib.md5(f"{label}:{name}".encode()).hexdigest()
    return int(hash_hex[:16], 16)


class VectorService:
    """Qdrant 向量操作与嵌入生成的单例服务。"""

    def __init__(self) -> None:
        client_kwargs: dict = {
            "host": settings.QDRANT_HOST,
            "port": settings.QDRANT_PORT,
            "https": False,  # 本地开发使用 HTTP
        }
        if settings.QDRANT_API_KEY:
            client_kwargs["api_key"] = settings.QDRANT_API_KEY
        self.client = QdrantClient(**client_kwargs)
        self.model = SentenceTransformer(
            settings.EMBEDDING_MODEL,
            device=settings.EMBEDDING_DEVICE,
        )
        # FP16 减少显存占用（~621MB vs ~1.2 GB）
        self.model.half()
        logger.info(
            "VectorService 初始化完成",
            extra={
                "qdrant_host": settings.QDRANT_HOST,
                "qdrant_port": settings.QDRANT_PORT,
                "model": settings.EMBEDDING_MODEL,
                "device": settings.EMBEDDING_DEVICE,
            },
        )

    @_qdrant_retry
    def ensure_collections(self) -> None:
        """若集合不存在则创建（幂等操作）。

        使用 collection_exists() 守卫而非 recreate_collection()，
        后者具有破坏性（RESEARCH.md 反模式）。
        """
        for name, description in COLLECTIONS.items():
            if not self.client.collection_exists(name):
                self.client.create_collection(
                    collection_name=name,
                    vectors_config=VectorParams(
                        size=VECTOR_DIMENSION,
                        distance=Distance.COSINE,
                    ),
                )
                logger.info(
                    "Qdrant 集合已创建",
                    extra={"collection": name, "description": description},
                )
            else:
                logger.info(
                    "Qdrant 集合已存在",
                    extra={"collection": name},
                )

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """对文本列表生成嵌入向量（用于文档索引）。

        不添加 BGE_QUERY_PREFIX —— 前缀仅用于查询（Pitfall 2）。
        """
        embeddings = self.model.encode(
            texts,
            batch_size=settings.EMBEDDING_BATCH_SIZE,
            show_progress_bar=settings.SHOW_EMBEDDING_PROGRESS,
            normalize_embeddings=True,
        )
        return embeddings.tolist()

    def embed_query(self, query: str) -> list[float]:
        """对查询文本生成嵌入向量（用于检索）。

        添加 BGE_QUERY_PREFIX 实现非对称检索。
        """
        text = BGE_QUERY_PREFIX + query
        embedding = self.model.encode(
            text,
            normalize_embeddings=True,
        )
        return embedding.tolist()

    @_qdrant_retry
    def upsert_points(
        self,
        collection_name: str,
        ids: list[int],
        vectors: list[list[float]],
        payloads: list[dict[str, str | int | list[str]]],
    ) -> None:
        """向集合中写入向量点。相同 ID 会更新而非重复插入（D-09）。"""
        points = [
            PointStruct(id=point_id, vector=vector, payload=payload)
            for point_id, vector, payload in zip(ids, vectors, payloads)
        ]
        self.client.upsert(
            collection_name=collection_name,
            points=points,
        )

    @_qdrant_retry
    def search(
        self,
        collection_name: str,
        query: str,
        limit: int = 10,
    ) -> list[dict]:
        """在集合中执行语义检索（自动添加 BGE 前缀）。"""
        query_vector = self.embed_query(query)
        response = self.client.query_points(
            collection_name=collection_name,
            query=query_vector,
            limit=limit,
        )
        return [
            {
                "id": hit.id,
                "score": hit.score,
                "payload": hit.payload,
            }
            for hit in response.points
        ]

    @_qdrant_retry
    def get_collection_count(self, collection_name: str) -> int:
        """返回集合中的向量点数量。"""
        info = self.client.get_collection(collection_name)
        return info.points_count

    def close(self) -> None:
        """关闭 Qdrant 客户端连接。"""
        self.client.close()
