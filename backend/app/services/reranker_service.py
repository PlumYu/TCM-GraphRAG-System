"""Cross-encoder reranking service (STAB-03).

Uses bge-reranker-v2-m3 to rescore query-passage pairs after RRF fusion,
improving top-k selection precision beyond bare RRF ordering.
"""

import logging

from sentence_transformers import CrossEncoder

from app.core.config import settings

logger = logging.getLogger(__name__)


class RerankerService:
    """Cross-encoder reranker singleton for query-passage rescoring."""

    def __init__(self) -> None:
        self.model = CrossEncoder(
            settings.RERANKER_MODEL,
            device=settings.EMBEDDING_DEVICE,
            max_length=512,
        )
        # FP16 to reduce VRAM (follows VectorService pattern)
        self.model.model.half()
        logger.info(
            "RerankerService initialized",
            extra={
                "model": settings.RERANKER_MODEL,
                "device": settings.EMBEDDING_DEVICE,
            },
        )

    def rerank(
        self,
        query: str,
        passages: list[str],
        top_k: int = 5,
    ) -> list[tuple[int, float]]:
        """Rescore query-passage pairs and return top-k (index, score) tuples.

        Args:
            query: The user query string.
            passages: List of passage texts to score against the query.
            top_k: Number of top results to return.

        Returns:
            List of (original_index, score) tuples sorted descending by score.
        """
        if not passages:
            return []

        pairs = [[query, p] for p in passages]
        scores = self.model.predict(pairs, batch_size=settings.RERANKER_BATCH_SIZE)

        # Enumerate scores with original indices, sort descending
        indexed_scores = list(enumerate(scores))
        indexed_scores.sort(key=lambda x: x[1], reverse=True)

        return [(idx, float(score)) for idx, score in indexed_scores[:top_k]]
