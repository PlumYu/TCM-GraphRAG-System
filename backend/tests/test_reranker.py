"""RerankerService unit tests — cross-encoder reranking (STAB-03)."""

from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from app.tools.responses import HybridSearchResult


class TestRerankerService:
    """Test RerankerService.rerank() behavior."""

    @pytest.fixture
    def mock_cross_encoder(self):
        """Create a mock CrossEncoder that returns predictable scores."""
        mock_model = MagicMock()
        # Mock the inner model for FP16 conversion
        mock_model.model = MagicMock()
        mock_model.model.half = MagicMock(return_value=mock_model.model)
        return mock_model

    @pytest.fixture
    def reranker(self, mock_cross_encoder):
        """Create RerankerService with mocked CrossEncoder."""
        with patch(
            "app.services.reranker_service.CrossEncoder",
            return_value=mock_cross_encoder,
        ):
            from app.services.reranker_service import RerankerService

            service = RerankerService()
        return service

    def test_rerank_returns_top_k_sorted_desc(self, reranker, mock_cross_encoder):
        """rerank() with 5 passages returns top-3 (idx, score) sorted desc."""
        # Simulate scores: passage 2 is best, then 4, then 0
        scores = np.array([0.5, 0.1, 0.9, 0.3, 0.7])
        mock_cross_encoder.predict.return_value = scores

        result = reranker.rerank(
            query="头痛怎么办",
            passages=["p0", "p1", "p2", "p3", "p4"],
            top_k=3,
        )

        assert len(result) == 3
        # Sorted descending by score
        assert result[0] == (2, pytest.approx(0.9))
        assert result[1] == (4, pytest.approx(0.7))
        assert result[2] == (0, pytest.approx(0.5))

    def test_rerank_empty_passages_returns_empty(self, reranker):
        """rerank() with empty passages returns empty list."""
        result = reranker.rerank(query="test", passages=[], top_k=5)
        assert result == []

    def test_rerank_top_k_greater_than_passages(self, reranker, mock_cross_encoder):
        """rerank() when top_k > len(passages) returns all passages."""
        scores = np.array([0.3, 0.8])
        mock_cross_encoder.predict.return_value = scores

        result = reranker.rerank(query="test", passages=["a", "b"], top_k=10)

        assert len(result) == 2
        # Still sorted descending
        assert result[0] == (1, pytest.approx(0.8))
        assert result[1] == (0, pytest.approx(0.3))


class TestHybridSearchResultTextField:
    """Test HybridSearchResult.text field (D-04)."""

    def test_text_field_default_none(self):
        """HybridSearchResult.text defaults to None."""
        result = HybridSearchResult(
            neo4j_id=1,
            name="人参",
            source="vector",
            rrf_score=0.5,
        )
        assert result.text is None

    def test_text_field_accepts_value(self):
        """HybridSearchResult accepts text field."""
        result = HybridSearchResult(
            neo4j_id=1,
            name="人参",
            text="人参 成分：人参皂苷 主治：气虚",
            source="vector",
            rrf_score=0.5,
        )
        assert result.text == "人参 成分：人参皂苷 主治：气虚"
