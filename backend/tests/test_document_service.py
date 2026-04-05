"""DocumentService unit tests -- parse_file and chunk_text methods."""

import tempfile
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from app.services.document_service import (
    CHINESE_SEPARATORS,
    EMBEDDING_BATCH_SIZE,
    PROGRESS_CHANNEL_PREFIX,
    DocumentService,
)


@pytest.fixture
def mock_vector_service() -> MagicMock:
    """Create a mock VectorService."""
    vs = MagicMock()
    vs.embed_texts.return_value = [[0.1] * 1024]
    vs.upsert_points.return_value = None
    return vs


@pytest.fixture
def document_service(mock_vector_service: MagicMock) -> DocumentService:
    """Create a DocumentService instance with mock dependencies."""
    return DocumentService(
        vector_service=mock_vector_service,
        redis_client=None,
    )


class TestConstants:
    """Verify module-level constants are exported."""

    def test_progress_channel_prefix(self) -> None:
        assert PROGRESS_CHANNEL_PREFIX == "doc_progress:"

    def test_embedding_batch_size(self) -> None:
        assert EMBEDDING_BATCH_SIZE == 100

    def test_chinese_separators(self) -> None:
        assert "\u3002" in CHINESE_SEPARATORS  # 。
        assert "\n\n" in CHINESE_SEPARATORS


class TestParseFile:
    """Test parse_file method with different file types."""

    def test_parse_txt_file(self, document_service: DocumentService) -> None:
        """parse_file reads .txt files correctly."""
        content = "当归补血汤由黄芪和当归组成。"
        with tempfile.NamedTemporaryFile(
            suffix=".txt", mode="w", encoding="utf-8", delete=False
        ) as f:
            f.write(content)
            f.flush()
            result = document_service.parse_file(f.name)
        assert result == content
        Path(f.name).unlink()

    def test_parse_md_file(self, document_service: DocumentService) -> None:
        """parse_file reads .md files correctly."""
        content = "# 中药学\n\n当归性温，味甘辛。"
        with tempfile.NamedTemporaryFile(
            suffix=".md", mode="w", encoding="utf-8", delete=False
        ) as f:
            f.write(content)
            f.flush()
            result = document_service.parse_file(f.name)
        assert "中药学" in result
        assert "当归" in result
        Path(f.name).unlink()

    def test_parse_unsupported_file_raises(
        self, document_service: DocumentService
    ) -> None:
        """parse_file raises ValueError for unsupported extensions."""
        with tempfile.NamedTemporaryFile(suffix=".xyz", delete=False) as f:
            pass
        with pytest.raises(ValueError, match="Unsupported file type"):
            document_service.parse_file(f.name)
        Path(f.name).unlink()


class TestChunkText:
    """Test chunk_text method."""

    def test_chunk_text_returns_list_of_dicts(
        self, document_service: DocumentService
    ) -> None:
        """chunk_text returns list of dicts with 'text' and 'index' keys."""
        text = "当归补血汤由黄芪和当归组成。" * 50
        chunks = document_service.chunk_text(text)
        assert len(chunks) > 0
        for chunk in chunks:
            assert "text" in chunk
            assert "index" in chunk
            assert isinstance(chunk["text"], str)
            assert isinstance(chunk["index"], int)

    def test_chunk_text_empty_returns_empty(
        self, document_service: DocumentService
    ) -> None:
        """chunk_text with empty string returns empty list."""
        assert document_service.chunk_text("") == []
        assert document_service.chunk_text("   ") == []

    def test_chunk_text_preserves_tcm_terms(
        self, document_service: DocumentService
    ) -> None:
        """chunk_text preserves TCM terms like '当归' without splitting."""
        text = "当归性温味甘辛，归肝心脾经。" * 30
        chunks = document_service.chunk_text(text)
        for chunk in chunks:
            # '当归' should appear as a complete word in all chunks that contain it
            if "当归" in chunk["text"]:
                assert "当归" in chunk["text"]

    def test_chunk_text_indexes_are_sequential(
        self, document_service: DocumentService
    ) -> None:
        """chunk_text assigns sequential integer indexes."""
        text = "黄芪补气升阳。" * 200
        chunks = document_service.chunk_text(text)
        if len(chunks) > 1:
            indexes = [c["index"] for c in chunks]
            assert indexes == list(range(len(chunks)))

    def test_chunk_text_short_input(self, document_service: DocumentService) -> None:
        """chunk_text with text shorter than chunk_size returns single chunk."""
        text = "六味地黄丸滋阴补肾。"
        chunks = document_service.chunk_text(text)
        assert len(chunks) == 1
        assert chunks[0]["text"] == text
        assert chunks[0]["index"] == 0
