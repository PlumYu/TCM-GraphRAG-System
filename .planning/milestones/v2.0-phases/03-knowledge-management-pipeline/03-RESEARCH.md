# Phase 3: Knowledge Management Pipeline - Research

**Researched:** 2026-04-05
**Domain:** Document upload/parsing, async task processing, Chinese text chunking, three-database CRUD sync
**Confidence:** HIGH

## Summary

Phase 3 adds two major capabilities: (1) document upload with async processing pipeline (parse -> chunk -> embed -> index), and (2) CRUD management of drug entries with three-database synchronization (MySQL + Neo4j + Qdrant). The project already has all core infrastructure in place -- VectorService with BGE embedding, graph_service for Neo4j, Tortoise ORM for MySQL, Redis for pub/sub progress, and the SSE event system for streaming progress. The main new work is building the document processing pipeline, the chunking strategy for Chinese TCM text, and the admin CRUD with atomic three-database writes.

For the async task queue, the recommendation is to use Redis pub/sub with `asyncio.create_task` rather than introducing a separate worker process (arq/celery). This is a single-server application that already has Redis available, and the embedding model runs in-process. A separate worker would require duplicating GPU model loading. Redis pub/sub provides the cross-concern communication needed for SSE progress updates.

**Primary recommendation:** Use `asyncio.create_task` + Redis pub/sub for async document processing; `pymupdf4llm` for PDF parsing; `python-docx` (already installed) for DOCX; jieba with custom TCM dictionary for terminology-aware chunking boundaries; a single new Qdrant collection `tcm_documents` with payload-based document isolation for uploaded content.

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| KNOW-01 | Upload PDF/Word/TXT/Markdown, auto-parse and index to vector store | PyMuPDF4LLM (PDF), python-docx (DOCX), plain read (TXT/MD); new `tcm_documents` Qdrant collection; DocumentService |
| KNOW-02 | Async task queue with frontend progress (parsing -> chunking -> embedding -> done) | `asyncio.create_task` + Redis pub/sub for progress; SSE endpoint polling Redis channel; new SSE event types |
| KNOW-03 | TCM-terminology-aware chunking, never split herb/formula names | jieba custom dictionary from existing Drug/Formula data; RecursiveCharacterTextSplitter with Chinese separators + dictionary-constrained boundaries |
| KNOW-04 | CRUD drug entries with MySQL + Neo4j + Qdrant sync | New admin router; transactional pattern with rollback; extend Drug model schema |
| KNOW-05 | Browse uploaded documents (search by name, sort by date) | New `Document` Tortoise model with user FK, pagination, search |
| KNOW-06 | Delete document + associated vector index entries | Qdrant `delete_points` by `document_id` payload filter; cascade delete in MySQL |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- Tech stack: Python 3.11+ / FastAPI / LangGraph / Vue 3 -- no stack changes
- Three-database architecture (MySQL + Neo4j + Qdrant) preserved
- GPU required for embedding model (CUDA)
- v1.0 API compatibility -- new features added incrementally
- Each phase must have corresponding tests
- Dependency management via `uv` + `pyproject.toml`
- All services use lifespan-managed DI (Phase 1 decision)
- Code style: ruff format, line-length 88, double quotes
- Comments: Chinese for business logic, English for technical notes

## Standard Stack

### Core (New Dependencies)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| pymupdf4llm | 1.27.2.2 | PDF -> Markdown extraction | Built on PyMuPDF; structured output with layout preservation; purpose-built for LLM/RAG pipelines |
| python-multipart | latest | FastAPI file upload support | Required by FastAPI for `UploadFile` -- currently NOT installed |
| aiofiles | latest | Async file I/O for upload saving | Non-blocking file writes; standard for async FastAPI apps |

### Already Available (No New Install)

| Library | Version | Purpose | Status |
|---------|---------|---------|--------|
| python-docx | 1.2.0 | DOCX text extraction | Already installed in venv |
| jieba | 0.42.1 | Chinese word segmentation with custom dictionary | Already installed; supports `load_userdict()` for TCM terms |
| redis (async) | 7.4.0 | Pub/sub for progress updates + task state | Already installed; Redis container in docker-compose |
| sentence-transformers | 5.0.0+ | BGE embedding model | Already loaded by VectorService |
| qdrant-client | 1.17.0+ | Vector operations including delete_points by filter | Already installed |
| langchain | 1.2.13+ | RecursiveCharacterTextSplitter for chunking | Already installed |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| pymupdf4llm | Docling | Docling is heavier, supports more formats (PPTX, XLSX) but we only need PDF; pymupdf4llm is lighter and faster |
| asyncio.create_task + Redis | arq (async task queue) | arq requires a separate worker process, which means duplicating GPU model loading for embeddings; in-process task with Redis pub/sub avoids this |
| asyncio.create_task + Redis | Celery | Celery is synchronous-first, heavy dependency, overkill for single-server; Redis broker already available but worker process issue same as arq |
| RecursiveCharacterTextSplitter | Custom chunker | LangChain splitter is well-tested, supports custom separators and overlap; custom TCM boundary detection layered on top via jieba |

**Installation:**
```bash
cd backend
uv add pymupdf4llm python-multipart aiofiles
```

## Architecture Patterns

### Recommended Project Structure (New Files)

```
backend/app/
├── models/
│   └── document.py          # Document Tortoise model (KNOW-05)
├── routers/
│   ├── documents.py          # Upload, list, delete documents (KNOW-01/05/06)
│   └── admin.py              # Drug CRUD admin (KNOW-04)
├── services/
│   └── document_service.py   # Document processing pipeline (KNOW-01/02/03)
├── schemas/
│   └── document.py           # Request/response models for documents
└── data/
    └── tcm_terms.txt         # jieba custom dictionary for TCM terms

frontend/src/
├── api/
│   └── documents.js          # Document upload/list/delete API
├── views/
│   ├── Documents.vue         # Document management page (KNOW-05)
│   └── Admin.vue             # Drug CRUD admin page (KNOW-04)
└── stores/
    └── documentStore.ts      # Document upload state + progress tracking
```

### Pattern 1: Async Document Processing Pipeline

**What:** Upload endpoint saves file, creates DB record, starts async task that reports progress via Redis pub/sub. Frontend connects to SSE endpoint that subscribes to the Redis channel.

**When to use:** Any long-running processing that needs real-time progress feedback.

**Flow:**
```
POST /api/documents/upload
  -> save file to disk (uploads/{uuid}.{ext})
  -> create Document record in MySQL (status=pending)
  -> asyncio.create_task(process_document(doc_id))
  -> return {document_id, status: "processing"}

async process_document(doc_id):
  -> publish progress "parsing" to Redis channel doc:{doc_id}
  -> parse file (PDF/DOCX/TXT/MD) -> raw text
  -> publish progress "chunking"
  -> chunk text with TCM-aware splitter
  -> publish progress "embedding"
  -> embed chunks via VectorService.embed_texts()
  -> upsert to Qdrant tcm_documents collection
  -> publish progress "done"
  -> update Document record (status=completed, chunk_count=N)

GET /api/documents/{doc_id}/progress (SSE)
  -> subscribe to Redis channel doc:{doc_id}
  -> yield SSE events as progress updates arrive
```

**Example:**
```python
# document_service.py
import asyncio
import logging
import redis.asyncio as aioredis
import orjson

from app.services.vector_service import VectorService

logger = logging.getLogger(__name__)

PROGRESS_CHANNEL_PREFIX = "doc_progress:"


class DocumentService:
    """Document processing pipeline with progress tracking."""

    def __init__(
        self,
        vector_service: VectorService,
        redis_client: aioredis.Redis | None,
    ) -> None:
        self.vector_service = vector_service
        self.redis = redis_client

    async def _publish_progress(
        self, doc_id: int, stage: str, progress: int
    ) -> None:
        """Publish processing progress to Redis pub/sub."""
        if self.redis is not None:
            payload = orjson.dumps({"stage": stage, "progress": progress})
            await self.redis.publish(
                f"{PROGRESS_CHANNEL_PREFIX}{doc_id}", payload
            )

    async def process_document(self, doc_id: int, file_path: str) -> None:
        """Full pipeline: parse -> chunk -> embed -> index."""
        try:
            await self._publish_progress(doc_id, "parsing", 10)
            text = await self._parse_file(file_path)

            await self._publish_progress(doc_id, "chunking", 30)
            chunks = self._chunk_text(text)

            await self._publish_progress(doc_id, "embedding", 50)
            vectors = self.vector_service.embed_texts(
                [c["text"] for c in chunks]
            )

            await self._publish_progress(doc_id, "indexing", 80)
            # upsert to Qdrant with document_id in payload
            # ...

            await self._publish_progress(doc_id, "done", 100)
        except Exception as e:
            logger.error(
                "Document processing failed",
                extra={"doc_id": doc_id, "error": str(e)},
            )
            await self._publish_progress(doc_id, "error", -1)
```

### Pattern 2: Three-Database Atomic CRUD

**What:** Drug CRUD operations that write to MySQL, Neo4j, and Qdrant atomically. On partial failure, log the inconsistency and flag for reconciliation rather than attempting distributed transactions.

**When to use:** Any entity that exists across all three databases.

**Flow (Create Drug):**
```
1. Create Drug in MySQL (Tortoise ORM) -> get drug_id
2. Create Drug node in Neo4j (Cypher MERGE) -> get neo4j_id
3. Embed drug text, upsert to Qdrant tcm_drugs collection
4. If step 2 or 3 fails: log error, mark MySQL record as "sync_pending"
```

**Example:**
```python
# In admin router or drug_management_service.py
async def create_drug_entry(data: DrugCreateRequest) -> DrugOut:
    """Create drug across MySQL + Neo4j + Qdrant."""
    # Step 1: MySQL
    drug = await Drug.create(**data.model_dump())

    # Step 2: Neo4j
    try:
        neo4j_id = graph_service.create_drug_node(
            name=drug.name,
            ingredients=data.ingredients_list,
            symptoms=data.symptoms_list,
        )
    except Exception as e:
        logger.error(
            "Neo4j sync failed for new drug",
            extra={"drug_id": drug.id, "error": str(e)},
        )
        neo4j_id = -1

    # Step 3: Qdrant
    try:
        text = build_drug_text(drug)
        vectors = vector_service.embed_texts([text])
        point_id = stable_point_id("Drug", drug.name)
        vector_service.upsert_points(
            "tcm_drugs", [point_id], vectors,
            [{"name": drug.name, "neo4j_id": neo4j_id, "type": "Drug"}]
        )
    except Exception as e:
        logger.error(
            "Qdrant sync failed for new drug",
            extra={"drug_id": drug.id, "error": str(e)},
        )

    return drug
```

### Pattern 3: TCM-Aware Text Chunking

**What:** Two-layer chunking strategy: (1) structural splitting by Chinese punctuation and section headers, (2) boundary validation via jieba with custom TCM dictionary to prevent splitting multi-character terms.

**When to use:** All uploaded TCM documents before embedding.

**Example:**
```python
from langchain_text_splitters import RecursiveCharacterTextSplitter
import jieba

# Load TCM custom dictionary once at service init
jieba.load_userdict("app/data/tcm_terms.txt")

CHINESE_SEPARATORS = [
    "\n\n",   # paragraph breaks
    "\n",     # line breaks
    "。",     # Chinese period
    "！",     # exclamation
    "？",     # question
    "；",     # semicolon
    "，",     # comma
    " ",      # space
    "",       # fallback: character-level
]

splitter = RecursiveCharacterTextSplitter(
    chunk_size=512,
    chunk_overlap=64,
    separators=CHINESE_SEPARATORS,
    is_separator_regex=False,
)

def chunk_tcm_text(text: str) -> list[str]:
    """Chunk text with Chinese separators, then validate boundaries."""
    raw_chunks = splitter.split_text(text)
    validated = []
    for chunk in raw_chunks:
        # Validate: no TCM term is split at chunk boundaries
        validated.append(_validate_tcm_boundaries(chunk))
    return validated
```

### Anti-Patterns to Avoid

- **Separate Qdrant collection per document:** Creates management overhead and resource waste. Use a single `tcm_documents` collection with `document_id` payload filter.
- **Loading entire file into memory with `await file.read()`:** For large PDFs, stream in chunks via `shutil.copyfileobj` or `aiofiles`.
- **Distributed transactions across three databases:** MySQL, Neo4j, and Qdrant have no shared transaction protocol. Use "best-effort sync with reconciliation" pattern instead.
- **Running embedding in a separate worker process:** The BGE model is already loaded in the main process on GPU. Starting a second process would either need its own GPU memory or CPU-only mode (very slow).
- **Fixed character-count chunking for Chinese text:** Chinese has no word boundaries; fixed-length splitting tears multi-character terms. Always use semantic separators (Chinese punctuation) first.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| PDF text extraction | Custom PDF parser | pymupdf4llm `to_markdown()` | Handles layout, tables, multi-column; actively maintained |
| DOCX text extraction | ZIP file manipulation | python-docx `Document()` | Already installed; handles paragraphs, tables, headers |
| Text chunking | Custom character splitter | LangChain `RecursiveCharacterTextSplitter` | Battle-tested, supports overlap, custom separators; already a dependency |
| Chinese term protection | Regex-based term matching | jieba with custom dictionary | Already used in project; handles word boundary ambiguity natively |
| File type detection | Extension-based detection | Content-type header + extension validation | Sufficient for 4 supported types; `python-magic` not needed on Windows (requires libmagic) |
| Progress broadcasting | Custom WebSocket server | Redis pub/sub + SSE | Redis already available; SSE pattern already established in project |
| File upload parsing | Custom multipart handling | FastAPI `UploadFile` + `python-multipart` | Framework-native; handles streaming, temp files, content type |

## Common Pitfalls

### Pitfall 1: python-multipart Not Installed
**What goes wrong:** FastAPI silently fails or raises confusing errors when receiving file uploads without `python-multipart` installed.
**Why it happens:** FastAPI docs mention it but it is not auto-installed with FastAPI.
**How to avoid:** Add `python-multipart` to dependencies before implementing upload endpoints.
**Warning signs:** `422 Unprocessable Entity` on upload requests.

### Pitfall 2: GPU Memory Contention During Batch Embedding
**What goes wrong:** Processing a large document (100+ pages) generates thousands of chunks. Embedding them all at once can OOM the GPU.
**Why it happens:** VectorService.embed_texts() processes in batches (EMBEDDING_BATCH_SIZE=16), but the vectors list grows in memory.
**How to avoid:** Process chunks in batches of ~100, upsert to Qdrant after each batch, don't accumulate all vectors in memory.
**Warning signs:** CUDA out-of-memory errors during document processing.

### Pitfall 3: Redis Container Not Running
**What goes wrong:** Progress updates silently fail; frontend shows no progress.
**Why it happens:** The project's docker-compose.yml includes Redis, but the container may not be started (currently not running per environment check).
**How to avoid:** DocumentService must handle `redis=None` gracefully -- fall back to polling the Document model's status field in MySQL.
**Warning signs:** `docker ps` shows no tcm_redis container.

### Pitfall 4: File Path Security (Path Traversal)
**What goes wrong:** Malicious filename like `../../etc/passwd` could overwrite system files.
**Why it happens:** Using `file.filename` directly in save path without sanitization.
**How to avoid:** Generate UUID-based filenames: `{uuid4()}.{extension}`. Never use client-provided filenames in file paths.
**Warning signs:** Filenames containing `..` or `/`.

### Pitfall 5: Orphaned Vector Points After Document Deletion
**What goes wrong:** Document deleted from MySQL but vector points remain in Qdrant.
**Why it happens:** Deletion only targets MySQL, forgets Qdrant cleanup.
**How to avoid:** Delete from Qdrant first (by `document_id` filter), then delete from MySQL. If Qdrant delete fails, abort and return error.
**Warning signs:** Search results returning chunks from deleted documents.

### Pitfall 6: TCM Term Splitting During Chunking
**What goes wrong:** Multi-character herb names like "当归" or formula names like "四君子汤" get split across chunk boundaries.
**Why it happens:** Character-based chunking without awareness of Chinese word boundaries.
**How to avoid:** Use jieba with TCM custom dictionary to identify term boundaries; ensure chunk boundaries only occur between complete terms.
**Warning signs:** Search results returning partial herb names.

### Pitfall 7: Tortoise ORM Model Registration
**What goes wrong:** New `Document` model not recognized by Tortoise ORM; table not created.
**Why it happens:** Model not added to `TORTOISE_ORM` config in `config.py`.
**How to avoid:** Add `"app.models.document"` to the models list in `TORTOISE_ORM` config.
**Warning signs:** `OperationalError: table 'documents' doesn't exist`.

## Code Examples

### File Upload Endpoint
```python
# routers/documents.py
import uuid
from pathlib import Path

import aiofiles
from fastapi import APIRouter, Depends, HTTPException, UploadFile

from app.deps import get_current_user
from app.models.user import User

router = APIRouter()

UPLOAD_DIR = Path("uploads")
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB


@router.post("/documents/upload")
async def upload_document(
    file: UploadFile,
    user: User = Depends(get_current_user),
):
    """Upload a document for processing (KNOW-01)."""
    # Validate extension
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {ext}",
        )

    # Generate safe filename
    safe_name = f"{uuid.uuid4()}{ext}"
    save_path = UPLOAD_DIR / safe_name

    # Stream file to disk
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    async with aiofiles.open(save_path, "wb") as f:
        while chunk := await file.read(1024 * 1024):  # 1MB chunks
            await f.write(chunk)

    # Create DB record, start async processing
    # ... (see Pattern 1 above)
```

### Document Model (Tortoise ORM)
```python
# models/document.py
from tortoise import Model, fields
from app.models.mixins import TimestampMixin, SoftDeleteMixin


class Document(Model, TimestampMixin, SoftDeleteMixin):
    """Uploaded document metadata."""

    id = fields.IntField(primary_key=True, autoincrement=True)
    filename = fields.CharField(max_length=255, description="Original filename")
    storage_path = fields.CharField(max_length=500, description="UUID-based disk path")
    file_type = fields.CharField(max_length=10, description="pdf/docx/txt/md")
    file_size = fields.IntField(description="File size in bytes")
    status = fields.CharField(
        max_length=20,
        default="pending",
        description="pending/parsing/chunking/embedding/completed/error",
    )
    chunk_count = fields.IntField(default=0, description="Number of chunks created")
    error_message = fields.TextField(null=True, description="Error details if failed")

    # Foreign key to User
    user: fields.ForeignKeyRelation["User"] = fields.ForeignKeyField(
        "models.User", related_name="documents", db_index=True
    )

    class Meta:
        table = "documents"
        ordering = ["-created_at"]

    def __repr__(self) -> str:
        return f"<Document(id={self.id}, filename={self.filename}, status={self.status})>"
```

### Qdrant Delete by Document ID
```python
# In document_service.py
from qdrant_client import models as qmodels

async def delete_document_vectors(
    self, document_id: int
) -> None:
    """Delete all vector points for a document (KNOW-06)."""
    self.vector_service.client.delete_points(
        collection_name="tcm_documents",
        points=qmodels.Filter(
            must=[
                qmodels.FieldCondition(
                    key="document_id",
                    match=qmodels.MatchValue(value=document_id),
                )
            ]
        ),
        wait=True,
    )
```

### TCM Custom Dictionary Generation
```python
# Script to generate tcm_terms.txt from existing data
# Run once, then ship the file with the repo

def generate_tcm_dictionary() -> None:
    """Extract drug names, ingredient names, formula names from Neo4j."""
    # Query all Drug, Ingredient, Symptom, Formula, SyndromeType names
    # Format: "term frequency pos_tag"
    # Example:
    #   当归 1000 n
    #   四君子汤 500 n
    #   气虚 800 n
    with open("app/data/tcm_terms.txt", "w", encoding="utf-8") as f:
        for term in all_terms:
            f.write(f"{term} 1000 n\n")
```

### SSE Progress Endpoint
```python
# routers/documents.py
import asyncio
from fastapi.responses import StreamingResponse


@router.get("/documents/{doc_id}/progress")
async def document_progress(doc_id: int):
    """SSE stream for document processing progress (KNOW-02)."""
    redis = request.app.state.redis

    async def event_stream():
        if redis is None:
            # Fallback: poll MySQL status
            while True:
                doc = await Document.get_or_none(id=doc_id)
                if doc is None:
                    yield sse_event(SSEEventType.ERROR, {"message": "Not found"})
                    return
                yield f"data: {orjson.dumps({'stage': doc.status, 'progress': _stage_pct(doc.status)}).decode()}\n\n"
                if doc.status in ("completed", "error"):
                    return
                await asyncio.sleep(1)
        else:
            # Redis pub/sub path
            pubsub = redis.pubsub()
            await pubsub.subscribe(f"doc_progress:{doc_id}")
            try:
                async for message in pubsub.listen():
                    if message["type"] == "message":
                        yield f"data: {message['data'].decode()}\n\n"
                        data = orjson.loads(message["data"])
                        if data.get("stage") in ("done", "error"):
                            return
            finally:
                await pubsub.unsubscribe()

    return StreamingResponse(
        event_stream(), media_type="text/event-stream"
    )
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Separate Qdrant collections per doc type | Single collection with payload filters (multitenancy) | Qdrant v1.16+ (2024) | Reduced resource overhead, simpler management |
| Fixed-length text splitting | Semantic/structure-aware splitting with Chinese punctuation | 2024-2025 | Preserves meaning across chunk boundaries |
| Celery for all async tasks | asyncio.create_task for in-process GPU tasks | 2024-2025 (FastAPI ecosystem) | Avoids GPU model duplication across processes |
| PyPDF2 for PDF parsing | pymupdf4llm for structured Markdown output | 2024-2025 | Layout-aware extraction, direct LLM-ready output |

**Deprecated/outdated:**
- PyPDF2: Superseded by pypdf and pymupdf4llm for extraction quality
- Creating hundreds of Qdrant collections: Officially discouraged by Qdrant docs
- Celery for single-server async: Overkill when asyncio.create_task + Redis suffices

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| MySQL | Document model storage | Yes | 5.7 (Docker) | -- |
| Neo4j | Drug CRUD sync | Yes | 5.15.0 (Docker) | -- |
| Qdrant | Vector indexing | Yes | 1.17.1 (Docker) | -- |
| Redis | Progress pub/sub + task state | NO (container not started) | 7.4-alpine (in docker-compose) | Poll MySQL document.status field |
| python-multipart | FastAPI UploadFile | NO (not installed) | -- | Must install before uploads work |
| aiofiles | Async file I/O | NO (not installed) | -- | Must install; sync fallback works but blocks event loop |
| pymupdf4llm | PDF parsing | NO (not installed) | 1.27.2.2 | Must install for PDF support |
| python-docx | DOCX parsing | Yes | 1.2.0 | -- |
| jieba | Chinese segmentation | Yes | 0.42.1 | -- |
| CUDA GPU | Embedding model | Yes (per project config) | -- | -- |

**Missing dependencies with no fallback:**
- `python-multipart` -- must install; uploads cannot work without it
- `pymupdf4llm` -- must install; PDF parsing has no alternative in current deps
- `aiofiles` -- must install; sync file I/O blocks the async event loop

**Missing dependencies with fallback:**
- Redis container -- not currently running; fallback to MySQL polling for progress. Should be started via `docker-compose up -d redis` before development.

## Open Questions

1. **Upload file size limit**
   - What we know: FastAPI supports configurable limits; Nginx/Uvicorn have defaults
   - What's unclear: What is the practical max for a TCM pharmacopoeia PDF? 50MB should be safe
   - Recommendation: Set 50MB limit initially; configurable via settings

2. **Document storage location**
   - What we know: Files need to be saved to disk for processing
   - What's unclear: Should use a dedicated volume mount or just `backend/uploads/`?
   - Recommendation: Use `backend/uploads/` with UUID filenames; add to `.gitignore`. For production, make configurable via env var.

3. **Cache invalidation on drug CRUD**
   - What we know: Phase 1 added Redis caching for retrieval results (STAB-04)
   - What's unclear: When a drug is created/updated/deleted, cached retrieval results may become stale
   - Recommendation: Invalidate all retrieval cache keys when drug CRUD occurs (same pattern as existing cache service)

4. **Admin role enforcement**
   - What we know: User model has `is_superuser` field
   - What's unclear: Should drug CRUD be restricted to superusers only, or all authenticated users?
   - Recommendation: Restrict to `is_superuser=True` for drug CRUD; document upload open to all authenticated users

## Sources

### Primary (HIGH confidence)
- Qdrant official docs -- multitenancy, delete_points by filter, payload indexing
- FastAPI official docs -- UploadFile, python-multipart requirement, SSE streaming
- LangChain docs -- RecursiveCharacterTextSplitter separators, Chinese text handling
- jieba docs -- load_userdict(), add_word() for custom dictionary
- PyPI package registry -- verified versions: pymupdf4llm 1.27.2.2, python-docx 1.2.0, arq 0.27.0, PyMuPDF 1.27.2.2

### Secondary (MEDIUM confidence)
- Web search results on asyncio.create_task + Redis pub/sub pattern for FastAPI progress tracking
- Web search results on TCM text chunking strategies with terminology preservation
- Web search results on document parsing library comparison (PyMuPDF vs Docling vs Kreuzberg)

### Tertiary (LOW confidence)
- None -- all findings cross-verified with official docs or multiple sources

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - all libraries verified via PyPI, existing project deps confirmed via pip show
- Architecture: HIGH - patterns extend existing project infrastructure (VectorService, SSE, Redis, DI)
- Pitfalls: HIGH - derived from actual environment audit (python-multipart missing, Redis not running, TORTOISE_ORM config)
- Chinese chunking: MEDIUM - jieba custom dictionary approach is well-documented, but TCM-specific term coverage depends on dictionary quality

**Research date:** 2026-04-05
**Valid until:** 2026-05-05 (stable libraries, 30-day window)
