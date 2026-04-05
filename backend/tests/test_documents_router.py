"""Tests for documents router endpoints (KNOW-01/02/05/06)."""

from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.routers.documents import (
    _STAGE_PROGRESS,
    _VALID_SORT_FIELDS,
    ALLOWED_EXTENSIONS,
    delete_document,
    document_progress,
    list_documents,
    upload_document,
)
from app.schemas.document import DocumentListResponse, DocumentUploadResponse


class TestUploadValidation:
    """Test file upload validation logic."""

    @pytest.mark.asyncio
    async def test_upload_rejects_unsupported_extension(self) -> None:
        """POST /upload rejects .exe files with 400."""
        mock_file = MagicMock()
        mock_file.filename = "malware.exe"
        mock_file.read = AsyncMock(return_value=b"data")

        mock_user = MagicMock()
        mock_user.id = 1

        mock_doc_service = MagicMock()

        from fastapi import HTTPException

        with pytest.raises(HTTPException) as exc_info:
            await upload_document(
                file=mock_file,
                user=mock_user,
                document_service=mock_doc_service,
            )

        assert exc_info.value.status_code == 400
        assert "Unsupported file type" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_upload_rejects_unknown_extension(self) -> None:
        """POST /upload rejects files with no extension."""
        mock_file = MagicMock()
        mock_file.filename = "noextension"
        mock_file.read = AsyncMock(return_value=b"data")

        mock_user = MagicMock()
        mock_user.id = 1

        mock_doc_service = MagicMock()

        from fastapi import HTTPException

        with pytest.raises(HTTPException) as exc_info:
            await upload_document(
                file=mock_file,
                user=mock_user,
                document_service=mock_doc_service,
            )

        assert exc_info.value.status_code == 400

    @pytest.mark.asyncio
    @patch("app.routers.documents.aiofiles.open")
    @patch("app.routers.documents.Document")
    @patch("app.routers.documents.asyncio.create_task")
    @patch("app.routers.documents.Path")
    async def test_upload_accepts_pdf_extension(
        self,
        mock_path_cls: MagicMock,
        mock_create_task: MagicMock,
        mock_document: MagicMock,
        mock_aiofiles_open: MagicMock,
    ) -> None:
        """POST /upload accepts .pdf files and returns DocumentUploadResponse."""
        # Setup mock file
        mock_file = MagicMock()
        mock_file.filename = "test_document.pdf"
        content = b"PDF content here"
        mock_file.read = AsyncMock(side_effect=[content, b""])

        mock_user = MagicMock()
        mock_user.id = 1

        mock_doc_service = MagicMock()
        mock_doc_service.process_document = AsyncMock()

        # Mock Path operations
        mock_path_instance = MagicMock()
        mock_path_instance.suffix = ".pdf"
        mock_path_cls.return_value = mock_path_instance

        # Make Path("test_document.pdf").suffix work for filename validation
        def path_side_effect(arg):
            p = MagicMock()
            if isinstance(arg, str) and arg.endswith(".pdf"):
                p.suffix = ".pdf"
            elif isinstance(arg, str):
                p.suffix = ""
            else:
                p.suffix = ".pdf"
            p.mkdir = MagicMock()
            p.__truediv__ = MagicMock(return_value=MagicMock())
            return p

        mock_path_cls.side_effect = path_side_effect

        # Mock aiofiles context manager
        mock_out_file = AsyncMock()
        mock_aiofiles_open.return_value.__aenter__ = AsyncMock(
            return_value=mock_out_file
        )
        mock_aiofiles_open.return_value.__aexit__ = AsyncMock(return_value=False)

        # Mock Document.create
        mock_doc = MagicMock()
        mock_doc.id = 42
        mock_document.create = AsyncMock(return_value=mock_doc)

        result = await upload_document(
            file=mock_file,
            user=mock_user,
            document_service=mock_doc_service,
        )

        assert isinstance(result, DocumentUploadResponse)
        assert result.id == 42
        assert result.filename == "test_document.pdf"
        assert result.status == "processing"
        mock_create_task.assert_called_once()


class TestListDocuments:
    """Test document listing endpoint."""

    @pytest.mark.asyncio
    @patch("app.routers.documents.Document")
    async def test_list_documents_returns_paginated_results(
        self, mock_document: MagicMock
    ) -> None:
        """GET / returns paginated DocumentListResponse."""
        mock_user = MagicMock()
        mock_user.id = 1

        # Build mock query chain
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.count = AsyncMock(return_value=2)

        mock_doc1 = MagicMock()
        mock_doc1.id = 1
        mock_doc1.filename = "doc1.pdf"
        mock_doc1.file_type = "pdf"
        mock_doc1.file_size = 1024
        mock_doc1.status = "completed"
        mock_doc1.chunk_count = 10
        mock_doc1.error_message = None
        mock_doc1.created_at = datetime(2026, 1, 1)
        mock_doc1.updated_at = datetime(2026, 1, 1)

        mock_doc2 = MagicMock()
        mock_doc2.id = 2
        mock_doc2.filename = "doc2.txt"
        mock_doc2.file_type = "txt"
        mock_doc2.file_size = 512
        mock_doc2.status = "completed"
        mock_doc2.chunk_count = 5
        mock_doc2.error_message = None
        mock_doc2.created_at = datetime(2026, 1, 2)
        mock_doc2.updated_at = datetime(2026, 1, 2)

        mock_offset_query = MagicMock()
        mock_offset_query.limit = AsyncMock(return_value=[mock_doc1, mock_doc2])
        mock_query.offset.return_value = mock_offset_query

        mock_document.filter.return_value = mock_query

        result = await list_documents(
            page=1,
            page_size=20,
            search=None,
            sort_by="created_at",
            sort_order="desc",
            user=mock_user,
        )

        assert isinstance(result, DocumentListResponse)
        assert result.total == 2
        assert result.page == 1
        assert result.page_size == 20
        assert len(result.documents) == 2

    @pytest.mark.asyncio
    @patch("app.routers.documents.Document")
    async def test_list_documents_with_search_filter(
        self, mock_document: MagicMock
    ) -> None:
        """GET / with search parameter filters by filename."""
        mock_user = MagicMock()
        mock_user.id = 1

        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.count = AsyncMock(return_value=0)
        mock_offset_query = MagicMock()
        mock_offset_query.limit = AsyncMock(return_value=[])
        mock_query.offset.return_value = mock_offset_query

        mock_document.filter.return_value = mock_query

        result = await list_documents(
            page=1,
            page_size=20,
            search="test",
            sort_by="created_at",
            sort_order="desc",
            user=mock_user,
        )

        # Verify search filter was applied (filter called twice:
        # once from base query filter return, once for search)
        assert mock_query.filter.called
        assert isinstance(result, DocumentListResponse)
        assert result.total == 0


class TestDeleteDocument:
    """Test document deletion endpoint."""

    @pytest.mark.asyncio
    @patch("app.routers.documents.Path")
    @patch("app.routers.documents.Document")
    async def test_delete_removes_vectors_then_soft_deletes(
        self, mock_document: MagicMock, mock_path_cls: MagicMock
    ) -> None:
        """DELETE /{doc_id} removes Qdrant vectors before soft-deleting MySQL."""
        mock_user = MagicMock()
        mock_user.id = 1

        mock_doc = MagicMock()
        mock_doc.id = 10
        mock_doc.storage_path = "/tmp/test.pdf"
        mock_doc.save = AsyncMock()
        mock_doc.deleted_at = None
        mock_document.get_or_none = AsyncMock(return_value=mock_doc)

        mock_vector_service = MagicMock()
        mock_vector_service.client.delete = MagicMock()

        mock_path_instance = MagicMock()
        mock_path_cls.return_value = mock_path_instance

        call_order: list[str] = []
        original_delete = mock_vector_service.client.delete

        def track_qdrant_delete(*args, **kwargs):
            call_order.append("qdrant_delete")
            return original_delete(*args, **kwargs)

        mock_vector_service.client.delete = track_qdrant_delete

        original_save = mock_doc.save

        async def track_save(*args, **kwargs):
            call_order.append("mysql_save")
            return await original_save(*args, **kwargs)

        mock_doc.save = track_save

        result = await delete_document(
            doc_id=10,
            user=mock_user,
            vector_service=mock_vector_service,
        )

        assert result["message"] == "Document deleted"
        assert result["id"] == 10
        # Verify Qdrant delete happens before MySQL soft-delete
        assert call_order == ["qdrant_delete", "mysql_save"]

    @pytest.mark.asyncio
    @patch("app.routers.documents.Document")
    async def test_delete_nonexistent_returns_404(
        self, mock_document: MagicMock
    ) -> None:
        """DELETE /{doc_id} returns 404 when document not found."""
        mock_user = MagicMock()
        mock_user.id = 1

        mock_document.get_or_none = AsyncMock(return_value=None)

        mock_vector_service = MagicMock()

        from fastapi import HTTPException

        with pytest.raises(HTTPException) as exc_info:
            await delete_document(
                doc_id=999,
                user=mock_user,
                vector_service=mock_vector_service,
            )

        assert exc_info.value.status_code == 404


class TestProgressEndpoint:
    """Test SSE progress endpoint."""

    @pytest.mark.asyncio
    @patch("app.routers.documents.Document")
    async def test_progress_endpoint_returns_streaming_response(
        self, mock_document: MagicMock
    ) -> None:
        """GET /{doc_id}/progress returns StreamingResponse with SSE media type."""
        from fastapi.responses import StreamingResponse

        mock_user = MagicMock()
        mock_user.id = 1

        mock_doc = MagicMock()
        mock_doc.id = 5
        mock_doc.status = "completed"
        mock_document.get_or_none = AsyncMock(return_value=mock_doc)

        # No redis => fallback to polling
        result = await document_progress(
            doc_id=5,
            user=mock_user,
            redis=None,
        )

        assert isinstance(result, StreamingResponse)
        assert result.media_type == "text/event-stream"

    @pytest.mark.asyncio
    @patch("app.routers.documents.Document")
    async def test_progress_nonexistent_document_returns_404(
        self, mock_document: MagicMock
    ) -> None:
        """GET /{doc_id}/progress returns 404 for missing document."""
        mock_user = MagicMock()
        mock_user.id = 1

        mock_document.get_or_none = AsyncMock(return_value=None)

        from fastapi import HTTPException

        with pytest.raises(HTTPException) as exc_info:
            await document_progress(
                doc_id=999,
                user=mock_user,
                redis=None,
            )

        assert exc_info.value.status_code == 404


class TestConstants:
    """Verify module-level constants."""

    def test_allowed_extensions(self) -> None:
        """ALLOWED_EXTENSIONS contains expected file types."""
        assert ALLOWED_EXTENSIONS == {".pdf", ".docx", ".txt", ".md"}

    def test_stage_progress_mapping(self) -> None:
        """Stage progress mapping covers all document states."""
        assert _STAGE_PROGRESS["pending"] == 0
        assert _STAGE_PROGRESS["completed"] == 100
        assert _STAGE_PROGRESS["error"] == -1

    def test_valid_sort_fields(self) -> None:
        """Valid sort fields include expected columns."""
        assert "created_at" in _VALID_SORT_FIELDS
        assert "filename" in _VALID_SORT_FIELDS
        assert "file_size" in _VALID_SORT_FIELDS
        assert "status" in _VALID_SORT_FIELDS
