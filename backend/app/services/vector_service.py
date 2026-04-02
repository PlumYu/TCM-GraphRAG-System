"""Vector search service wrapping Qdrant client and SentenceTransformer.

Provides embedding generation, collection management, upsert, and search
operations for the TCM knowledge graph vector index.
"""

import hashlib
import logging

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams
from sentence_transformers import SentenceTransformer

from app.core.config import settings

logger = logging.getLogger(__name__)

# BGE query instruction prefix for retrieval tasks (Chinese)
# Used ONLY for queries, NEVER for document indexing
BGE_QUERY_PREFIX = "为这个句子生成表示以用于检索相关文章："

# Collection configurations per D-04
COLLECTIONS: dict[str, str] = {
    "tcm_drugs": "Drug node embeddings",
    "tcm_ingredients": "Ingredient node embeddings",
    "tcm_symptoms": "Symptom node embeddings",
}

# Vector dimension for bge-large-zh-v1.5 per D-01
VECTOR_DIMENSION = 1024


def stable_point_id(label: str, name: str) -> int:
    """Generate stable integer ID from label+name hash.

    NOTE: D-09 states "idempotency via neo4j_id", but Neo4j internal id()
    is unstable across restarts (Pitfall 1 from RESEARCH.md). Hash-based IDs
    are deterministic and enable idempotent upserts. The neo4j_id is instead
    stored in the payload for traceability back to source nodes.

    Uses first 16 hex chars (64 bits) to avoid collision in ~1000 node dataset.
    """
    hash_hex = hashlib.md5(f"{label}:{name}".encode()).hexdigest()
    return int(hash_hex[:16], 16)


class VectorService:
    """Singleton service for Qdrant vector operations and embedding generation."""

    def __init__(self) -> None:
        client_kwargs: dict = {
            "host": settings.QDRANT_HOST,
            "port": settings.QDRANT_PORT,
            "https": False,  # HTTP for local development
        }
        if settings.QDRANT_API_KEY:
            client_kwargs["api_key"] = settings.QDRANT_API_KEY
        self.client = QdrantClient(**client_kwargs)
        self.model = SentenceTransformer(
            settings.EMBEDDING_MODEL,
            device=settings.EMBEDDING_DEVICE,
        )
        # FP16 for reduced VRAM usage (~621MB vs ~1.2 GB)
        self.model.half()
        logger.info(
            "VectorService initialized",
            extra={
                "qdrant_host": settings.QDRANT_HOST,
                "qdrant_port": settings.QDRANT_PORT,
                "model": settings.EMBEDDING_MODEL,
                "device": settings.EMBEDDING_DEVICE,
            },
        )

    def ensure_collections(self) -> None:
        """Create collections if they do not exist (idempotent).

        Uses collection_exists() guard instead of recreate_collection()
        which is destructive (Anti-pattern from RESEARCH.md).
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
                    "Created Qdrant collection",
                    extra={"collection": name, "description": description},
                )
            else:
                logger.info(
                    "Collection already exists",
                    extra={"collection": name},
                )

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed texts without query prefix (for indexing documents).

        NO BGE_QUERY_PREFIX -- prefix is for queries only (Pitfall 2).
        """
        embeddings = self.model.encode(
            texts,
            batch_size=settings.EMBEDDING_BATCH_SIZE,
            show_progress_bar=True,
            normalize_embeddings=True,
        )
        return embeddings.tolist()

    def embed_query(self, query: str) -> list[float]:
        """Embed a query with BGE instruction prefix (for search).

        Applies BGE_QUERY_PREFIX for asymmetric retrieval.
        """
        text = BGE_QUERY_PREFIX + query
        embedding = self.model.encode(
            text,
            normalize_embeddings=True,
        )
        return embedding.tolist()

    def upsert_points(
        self,
        collection_name: str,
        ids: list[int],
        vectors: list[list[float]],
        payloads: list[dict[str, str | int | list[str]]],
    ) -> None:
        """Upsert points into collection. Same ID = update, not duplicate (per D-09)."""
        points = [
            PointStruct(id=point_id, vector=vector, payload=payload)
            for point_id, vector, payload in zip(ids, vectors, payloads)
        ]
        self.client.upsert(
            collection_name=collection_name,
            points=points,
        )

    def search(
        self,
        collection_name: str,
        query: str,
        limit: int = 10,
    ) -> list[dict]:
        """Search collection with query (auto-applies BGE prefix)."""
        query_vector = self.embed_query(query)
        results = self.client.search(
            collection_name=collection_name,
            query_vector=query_vector,
            limit=limit,
        )
        return [
            {
                "id": hit.id,
                "score": hit.score,
                "payload": hit.payload,
            }
            for hit in results
        ]

    def get_collection_count(self, collection_name: str) -> int:
        """Return number of points in a collection."""
        info = self.client.get_collection(collection_name)
        return info.points_count

    def close(self) -> None:
        """Close Qdrant client connection."""
        self.client.close()
