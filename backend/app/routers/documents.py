"""文档管理路由：上传、进度查询、列表、删除 (KNOW-01/02/05/06)。"""

import asyncio
import logging
import uuid
from datetime import datetime
from pathlib import Path
from typing import AsyncGenerator

import aiofiles
import orjson
from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from qdrant_client import models as qmodels

from app.core.config import settings
from app.deps import (
    get_current_user,
    get_document_service,
    get_redis,
    get_vector_service,
)
from app.models.document import Document
from app.models.user import User
from app.schemas.document import (
    DocumentListResponse,
    DocumentOut,
    DocumentUploadResponse,
)
from app.services.document_service import PROGRESS_CHANNEL_PREFIX, DocumentService
from app.services.vector_service import VectorService

logger = logging.getLogger(__name__)

router = APIRouter()

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}

# Upload chunk size: 1MB
_UPLOAD_CHUNK_SIZE = 1024 * 1024

# Stage to progress percentage mapping for SSE fallback polling
_STAGE_PROGRESS: dict[str, int] = {
    "pending": 0,
    "parsing": 10,
    "chunking": 30,
    "embedding": 50,
    "completed": 100,
    "error": -1,
}

# Valid sort fields for document listing
_VALID_SORT_FIELDS = {"created_at", "filename", "file_size", "status"}


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile,
    user: User = Depends(get_current_user),
    document_service: DocumentService = Depends(get_document_service),
) -> DocumentUploadResponse:
    """Upload a document for async processing (KNOW-01).

    Validates file extension and size, saves to disk with UUID name,
    creates DB record, and starts async processing pipeline.
    """
    # Validate file extension
    filename = file.filename or "unknown"
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type: {ext}. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    # Generate safe filename and prepare save path
    safe_name = f"{uuid.uuid4()}{ext}"
    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    save_path = upload_dir / safe_name

    # Stream file to disk in chunks, enforce size limit
    total_size = 0
    try:
        async with aiofiles.open(save_path, "wb") as out_file:
            while True:
                chunk = await file.read(_UPLOAD_CHUNK_SIZE)
                if not chunk:
                    break
                total_size += len(chunk)
                if total_size > settings.MAX_UPLOAD_SIZE:
                    # Clean up partial file
                    await out_file.close()
                    save_path.unlink(missing_ok=True)
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"File exceeds maximum size of {settings.MAX_UPLOAD_SIZE} bytes",
                    )
                await out_file.write(chunk)
    except HTTPException:
        raise
    except Exception as e:
        save_path.unlink(missing_ok=True)
        logger.error(
            "File upload failed",
            extra={"filename": filename, "error": str(e)},
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="File upload failed",
        ) from e

    # Create Document record in MySQL
    doc = await Document.create(
        filename=filename,
        storage_path=str(save_path),
        file_type=ext.lstrip("."),
        file_size=total_size,
        user=user,
    )

    # Start async processing pipeline
    asyncio.create_task(document_service.process_document(doc.id, str(save_path)))

    logger.info(
        "Document upload started",
        extra={
            "doc_id": doc.id,
            "filename": filename,
            "file_size": total_size,
            "user_id": user.id,
        },
    )

    return DocumentUploadResponse(
        id=doc.id,
        filename=filename,
        status="processing",
        message="Document upload started",
    )


@router.get("/{doc_id}/progress")
async def document_progress(
    doc_id: int,
    user: User = Depends(get_current_user),
    redis=Depends(get_redis),
) -> StreamingResponse:
    """SSE stream for document processing progress (KNOW-02).

    Uses Redis PubSub when available, falls back to MySQL polling.
    """
    # Verify document exists and belongs to user
    doc = await Document.get_or_none(id=doc_id, user=user)
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    async def _redis_stream() -> AsyncGenerator[str, None]:
        """Stream progress via Redis PubSub."""
        pubsub = redis.pubsub()
        channel = f"{PROGRESS_CHANNEL_PREFIX}{doc_id}"
        await pubsub.subscribe(channel)
        try:
            async for message in pubsub.listen():
                if message["type"] != "message":
                    continue
                data = orjson.loads(message["data"])
                payload = orjson.dumps(data).decode()
                yield f"data: {payload}\n\n"
                # Stop on terminal stages
                if data.get("stage") in ("done", "error"):
                    break
        finally:
            await pubsub.unsubscribe(channel)
            await pubsub.close()

    async def _polling_stream() -> AsyncGenerator[str, None]:
        """Fallback: poll MySQL for status changes."""
        last_status = None
        while True:
            doc_current = await Document.get(id=doc_id)
            current_status = doc_current.status
            if current_status != last_status:
                last_status = current_status
                progress = _STAGE_PROGRESS.get(current_status, 0)
                message = ""
                if current_status == "error":
                    message = doc_current.error_message or "Processing failed"
                elif current_status == "completed":
                    message = f"Indexed {doc_current.chunk_count} chunks"

                data = {
                    "stage": current_status,
                    "progress": progress,
                    "message": message,
                }
                payload = orjson.dumps(data).decode()
                yield f"data: {payload}\n\n"

                # Stop on terminal states
                if current_status in ("completed", "error"):
                    break
            await asyncio.sleep(1)

    if redis is not None:
        generator = _redis_stream()
    else:
        generator = _polling_stream()

    return StreamingResponse(
        generator,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    user: User = Depends(get_current_user),
) -> DocumentListResponse:
    """List user's documents with pagination and search (KNOW-05)."""
    # Build base query: user's non-deleted documents
    query = Document.filter(user=user, deleted_at__isnull=True)

    # Apply search filter
    if search:
        query = query.filter(filename__icontains=search)

    # Validate and apply sorting
    if sort_by not in _VALID_SORT_FIELDS:
        sort_by = "created_at"
    order_prefix = "-" if sort_order == "desc" else ""
    query = query.order_by(f"{order_prefix}{sort_by}")

    # Get total count
    total = await query.count()

    # Paginate
    offset = (page - 1) * page_size
    docs = await query.offset(offset).limit(page_size)

    return DocumentListResponse(
        documents=[DocumentOut.model_validate(d, from_attributes=True) for d in docs],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.delete("/{doc_id}")
async def delete_document(
    doc_id: int,
    user: User = Depends(get_current_user),
    vector_service: VectorService = Depends(get_vector_service),
) -> dict[str, str | int]:
    """Delete document and its vectors (KNOW-06).

    Removes Qdrant vectors first, then soft-deletes MySQL record,
    then removes file from disk.
    """
    # Verify document exists and belongs to user
    doc = await Document.get_or_none(id=doc_id, user=user)
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    # Delete vectors from Qdrant FIRST (before MySQL)
    try:
        vector_service.client.delete(
            collection_name=settings.DOCUMENT_COLLECTION,
            points_selector=qmodels.FilterSelector(
                filter=qmodels.Filter(
                    must=[
                        qmodels.FieldCondition(
                            key="document_id",
                            match=qmodels.MatchValue(value=doc_id),
                        )
                    ]
                )
            ),
        )
    except Exception as e:
        logger.error(
            "Failed to delete vectors from Qdrant",
            extra={"doc_id": doc_id, "error": str(e)},
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete document vectors",
        ) from e

    # Soft-delete Document record
    doc.deleted_at = datetime.now()
    await doc.save()

    # Delete file from disk
    storage_path = Path(doc.storage_path)
    storage_path.unlink(missing_ok=True)

    logger.info(
        "Document deleted",
        extra={"doc_id": doc_id, "user_id": user.id},
    )

    return {"message": "Document deleted", "id": doc_id}
