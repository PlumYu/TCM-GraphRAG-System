---
phase: 03-knowledge-management-pipeline
plan: 01
subsystem: backend
tags: [document-upload, text-chunking, jieba, pymupdf4llm, qdrant, tortoise-orm]

requires:
  - phase: 01-stability-architecture-hardening
    provides: VectorService singleton with embed_texts/upsert_points, lifespan DI pattern
  - phase: 01-stability-architecture-hardening
    provides: Tortoise ORM models with TimestampMixin/SoftDeleteMixin
provides:
  - Document Tortoise ORM model with status tracking and user FK
  - DocumentService with parse_file (PDF/DOCX/TXT/MD), chunk_text (Chinese-aware), process_document pipeline
  - tcm_terms.txt jieba custom dictionary with 416 TCM terms
  - DocumentUploadResponse, DocumentOut, DocumentListResponse, DocumentProgressEvent Pydantic schemas
  - tcm_documents Qdrant collection created on startup with document_id payload index
affects: [03-02-PLAN, 03-03-PLAN, 03-04-PLAN]

tech-stack:
  added: [pymupdf4llm, python-multipart, aiofiles, langchain-text-splitters, python-docx]
  patterns: [Chinese-aware text splitting with RecursiveCharacterTextSplitter, jieba custom dictionary for TCM terms, Redis PubSub progress reporting, batched embedding with OOM guard]

key-files:
  created:
    - backend/app/models/document.py
    - backend/app/schemas/document.py
    - backend/app/services/document_service.py
    - backend/app/data/tcm_terms.txt
    - backend/tests/test_document_service.py
  modified:
    - backend/pyproject.toml
    - backend/app/core/config.py
    - backend/app/models/__init__.py
    - backend/app/main.py
    - backend/uv.lock

key-decisions:
  - "Use RecursiveCharacterTextSplitter with Chinese sentence separators for TCM text chunking"
  - "Generate tcm_terms.txt from scripts/data JSON files plus common TCM terms (416 total)"
  - "Batch embedding at EMBEDDING_BATCH_SIZE=100 to prevent OOM on large documents"
  - "Add python-docx and langchain-text-splitters as missing dependencies for DOCX parsing and text splitting"

patterns-established:
  - "Chinese-aware chunking: CHINESE_SEPARATORS list with sentence-ending punctuation"
  - "Document processing pipeline: parse -> chunk -> embed -> index with status tracking per stage"
  - "Progress reporting via Redis PubSub with channel prefix doc_progress:{doc_id}"

requirements-completed: [KNOW-01, KNOW-03]

duration: 58min
completed: 2026-04-05
---

# Phase 03 Plan 01: Document Model, Parsing, and TCM-Aware Chunking Summary

**Document Tortoise model with status tracking, DocumentService parsing PDF/DOCX/TXT/MD via pymupdf4llm, Chinese-aware chunking with jieba TCM dictionary (416 terms), and tcm_documents Qdrant collection**

## Performance

- **Duration:** 58 min
- **Started:** 2026-04-05T03:50:20Z
- **Completed:** 2026-04-05T04:48:35Z
- **Tasks:** 2
- **Files modified:** 10

## Accomplishments
- Document model with full lifecycle status tracking (pending/parsing/chunking/embedding/completed/error) and user FK
- DocumentService with file parsing (4 formats), Chinese-aware text chunking, and batched embedding pipeline
- tcm_terms.txt jieba dictionary with 416 TCM terms extracted from project data files plus common TCM vocabulary
- tcm_documents Qdrant collection auto-created on app startup with document_id payload index
- 11 passing unit tests for parse_file and chunk_text methods

## Task Commits

Each task was committed atomically:

1. **Task 1: Install dependencies, create Document model and schemas** - `1dbb6d8` (feat)
2. **Task 2: Build DocumentService with parsing, chunking, and TCM dictionary** - `a70d901` (feat)

## Files Created/Modified
- `backend/app/models/document.py` - Document Tortoise ORM model with status, chunk_count, user FK, soft delete
- `backend/app/schemas/document.py` - DocumentUploadResponse, DocumentOut, DocumentListResponse, DocumentProgressEvent
- `backend/app/services/document_service.py` - DocumentService with parse_file, chunk_text, process_document
- `backend/app/data/tcm_terms.txt` - 416-line jieba custom dictionary with TCM drug/formula/syndrome/symptom terms
- `backend/tests/test_document_service.py` - 11 unit tests covering parsing, chunking, constants
- `backend/pyproject.toml` - Added pymupdf4llm, python-multipart, aiofiles, langchain-text-splitters, python-docx
- `backend/app/core/config.py` - Added UPLOAD_DIR, MAX_UPLOAD_SIZE, DOCUMENT_COLLECTION settings; app.models.document in TORTOISE_ORM
- `backend/app/models/__init__.py` - Exported Document class
- `backend/app/main.py` - tcm_documents collection creation, DocumentService initialization, service registry

## Decisions Made
- Used RecursiveCharacterTextSplitter with Chinese sentence separators (chunk_size=512, overlap=64)
- Generated tcm_terms.txt from project's scripts/data JSON files (formulas, constitutions, syndrome_types, treatment_methods, mock CSV) plus 250+ additional common TCM terms
- Added langchain-text-splitters and python-docx as additional dependencies (not in original plan but required for chunking and DOCX parsing)
- Batch size of 100 for embedding upsert to prevent GPU OOM on large documents

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Added langchain-text-splitters dependency**
- **Found during:** Task 2 (DocumentService creation)
- **Issue:** RecursiveCharacterTextSplitter requires langchain-text-splitters package, not installed
- **Fix:** Added langchain-text-splitters>=1.1.1 to pyproject.toml via `uv add`
- **Files modified:** backend/pyproject.toml, backend/uv.lock
- **Verification:** Import succeeds
- **Committed in:** a70d901 (Task 2 commit)

**2. [Rule 3 - Blocking] Added python-docx dependency**
- **Found during:** Task 2 (DocumentService creation)
- **Issue:** DOCX parsing requires python-docx package, not installed
- **Fix:** Added python-docx>=1.2.0 to pyproject.toml via `uv add`
- **Files modified:** backend/pyproject.toml, backend/uv.lock
- **Verification:** Import succeeds
- **Committed in:** a70d901 (Task 2 commit)

---

**Total deviations:** 2 auto-fixed (2 blocking)
**Impact on plan:** Both auto-fixes necessary for planned functionality. No scope creep.

## Issues Encountered
- Worktree was based on an old commit; merged zhq_dev to get the current Tortoise ORM codebase
- CSV data file used GBK encoding, handled with explicit encoding parameter

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Document model and service ready for Plan 02 (upload/download REST API endpoints)
- tcm_documents Qdrant collection ready for Plan 03 (document-enhanced retrieval)
- DocumentProgressEvent schema ready for SSE progress streaming

## Self-Check: PASSED

All 5 created files exist. Both commit hashes (1dbb6d8, a70d901) verified in git log.

---
*Phase: 03-knowledge-management-pipeline*
*Completed: 2026-04-05*
