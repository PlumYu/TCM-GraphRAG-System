---
phase: 02-vector-store
plan: 01
subsystem: infra
tags: [qdrant, docker, embedding, sentence-transformers, torch, cuda]

# Dependency graph
requires:
  - phase: 01-foundation
    provides: Settings class, pyproject.toml, docker-compose.yml
provides:
  - Qdrant container service definition alongside Neo4j
  - QDRANT_HOST/PORT and EMBEDDING_* configuration fields in Settings
  - qdrant-client, sentence-transformers, torch dependencies with CUDA support
affects: [02-02, 02-03]

# Tech tracking
tech-stack:
  added: [qdrant-client 1.17.1, sentence-transformers 5.3.0, torch 2.11.0+cu128]
  patterns: [Settings extension pattern, docker-compose service addition]

key-files:
  created: []
  modified:
    - docker-compose.yml
    - backend/app/core/config.py
    - backend/pyproject.toml
    - backend/uv.lock

key-decisions:
  - "torch installed via pip from PyTorch CUDA wheel index (uv add --index-url incompatible with PyPI packages)"
  - "torch version locked to >=2.6.0 in pyproject.toml to ensure CUDA support"

patterns-established:
  - "Settings class extension pattern: add new config fields with defaults before @property methods"
  - "docker-compose service addition pattern: add services at same indentation level under services:"

requirements-completed: [RETR-01]

# Metrics
duration: 36min
completed: 2026-04-02
---
# Phase 02 Plan 01: Qdrant Infrastructure Summary

**Qdrant v1.17.1 container service added to docker-compose, Settings class extended with QDRANT_HOST/PORT and EMBEDDING_MODEL/DEVICE/BATCH_SIZE fields, torch with CUDA 12.8 support verified working**

## Performance

- **Duration:** 36 min
- **Started:** 2026-04-02T09:40:44Z
- **Completed:** 2026-04-02T10:16:44Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments
- Qdrant v1.17.1 service definition added to docker-compose.yml with persistent storage volume
- Settings class extended with 5 new configuration fields for Qdrant and embedding model
- torch installed with CUDA 12.8 support (torch.cuda.is_available() verified True)
- qdrant-client and sentence-transformers dependencies added to pyproject.toml

## Task Commits

Each task was committed atomically:

1. **Task 1: Add Qdrant to docker-compose and extend Settings** - `3ba730c` (feat)
2. **Task 2: Install Python dependencies (qdrant-client, sentence-transformers, torch CUDA)** - `daa6968` (feat)

## Files Created/Modified
- `docker-compose.yml` - Added Qdrant v1.17.1 service with ports 6333/6334 and persistent volume
- `backend/app/core/config.py` - Added QDRANT_HOST, QDRANT_PORT, EMBEDDING_MODEL, EMBEDDING_DEVICE, EMBEDDING_BATCH_SIZE fields
- `backend/pyproject.toml` - Added qdrant-client>=1.17.1, sentence-transformers>=5.3.0, torch>=2.6.0 dependencies
- `backend/uv.lock` - Updated lockfile with new dependency resolutions

## Decisions Made
- torch installed via `uv pip install` from PyTorch CUDA wheel index instead of `uv add --index-url` because uv's index-url flag is incompatible with PyPI packages (aerich dependency resolution failed)
- torch version constraint set to >=2.6.0 in pyproject.toml to ensure CUDA-compatible builds are used

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] torch installation method changed**
- **Found during:** Task 2 (Install Python dependencies)
- **Issue:** `uv add torch --index-url https://download.pytorch.org/whl/cu128` failed because PyTorch wheel index doesn't have aerich and other PyPI packages, causing dependency resolution to fail
- **Fix:** Used `uv pip install torch --index-url https://download.pytorch.org/whl/cu128` to install torch from CUDA wheel index, then manually added `torch>=2.6.0` to pyproject.toml dependencies
- **Files modified:** backend/pyproject.toml
- **Verification:** torch.cuda.is_available() returns True, CUDA version 12.8, device count 1
- **Committed in:** daa6968 (Task 2 commit)

**2. [Rule 3 - Blocking] Network timeout handling**
- **Found during:** Task 2 (Initial uv add attempt)
- **Issue:** uv add qdrant-client sentence-transformers timed out downloading protobuf and torch (UV_HTTP_TIMEOUT default 30s insufficient for large packages)
- **Fix:** Increased UV_HTTP_TIMEOUT to 180s for retry, then 600s for torch installation
- **Files modified:** None (environment variable change)
- **Verification:** All packages installed successfully after timeout increase
- **Committed in:** daa6968 (Task 2 commit)

---

**Total deviations:** 2 auto-fixed (2 blocking issues)
**Impact on plan:** Both auto-fixes necessary for completing Task 2. torch CUDA installation required alternative method due to uv index-url limitations. No scope creep.

## Issues Encountered
- Docker container status commands returned empty output during verification - Docker daemon may not be fully accessible in automation environment. Container startup deferred to manual testing.

## User Setup Required
None - no external service configuration required beyond starting the Qdrant container.

**Manual verification recommended:**
```bash
# Start Qdrant container
docker-compose up -d qdrant

# Check container status
docker ps --filter "name=tcm_qdrant"

# Verify health endpoint
curl http://localhost:6333/healthz
```

## Next Phase Readiness
- Qdrant infrastructure defined, ready for Phase 02-02 (VectorService implementation)
- Settings.QDRANT_HOST/PORT/EMBEDDING_* fields available for VectorService initialization
- torch CUDA verified working, ready for bge-large-zh-v1.5 embedding model

---
*Phase: 02-vector-store*
*Completed: 2026-04-02*

## Self-Check: PASSED

- SUMMARY.md exists at .planning/phases/02-vector-store/02-01-SUMMARY.md
- Task 1 commit 3ba730c verified in git log
- Task 2 commit daa6968 verified in git log