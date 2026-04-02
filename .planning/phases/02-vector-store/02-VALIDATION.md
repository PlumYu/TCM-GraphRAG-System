---
phase: 2
slug: vector-store
status: draft
nyquist_compliant: true
wave_0_complete: false
created: 2026-04-02
---

# Phase 2 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.0+ with pytest-asyncio |
| **Config file** | `backend/pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `cd backend && python -m pytest tests/test_embedding_benchmark.py -v` |
| **Full suite command** | `cd backend && python -m pytest tests/ -v` |
| **Estimated runtime** | ~30 seconds (GPU model load + 50 pair embeddings) |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && python -m pytest tests/test_embedding_benchmark.py -v`
- **After every plan wave:** Run `cd backend && python -m pytest tests/ -v`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 02-01-01 | 01 | 1 | RETR-01 infrastructure | integration | `grep -q "qdrant/qdrant" docker-compose.yml && grep -q "QDRANT_HOST" backend/app/core/config.py` | ✅ created | ⬜ pending |
| 02-02-01 | 02 | 2 | RETR-02 fixture | unit | `pytest tests/test_embedding_benchmark.py::test_synonym_fixture_has_50_pairs -x` | ✅ created | ⬜ pending |
| 02-02-02 | 02 | 2 | RETR-02 dimension | unit (GPU) | `pytest tests/test_embedding_benchmark.py::test_embedding_dimension_is_1024 -x` | ✅ created | ⬜ pending |
| 02-02-03 | 02 | 2 | RETR-02 threshold | unit (GPU) | `pytest tests/test_embedding_benchmark.py::test_synonym_pairs_above_threshold -x` | ✅ created | ⬜ pending |
| 02-03-01 | 03 | 2 | RETR-01 collections | integration | `pytest tests/test_vector_integration.py::test_qdrant_collections_exist -x` | ✅ created | ⬜ pending |
| 02-03-02 | 03 | 2 | RETR-01 idempotency | integration | `pytest tests/test_vector_integration.py::test_idempotent_upsert -x` | ✅ created | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] Qdrant container running: `docker compose up -d qdrant`
- [ ] Neo4j container running: `docker compose up -d neo4j`
- [ ] Install: `uv add qdrant-client sentence-transformers torch` (Plan 01)

*Wave 0 must complete before any plan execution.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Qdrant container persists data across restarts | RETR-01 | Requires docker restart cycle | 1. `docker compose down` 2. `docker compose up -d` 3. Verify collections still exist via REST API |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 30s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** pending