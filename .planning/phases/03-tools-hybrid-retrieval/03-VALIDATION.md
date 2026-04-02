---
phase: 03
slug: tools-hybrid-retrieval
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-02
---

# Phase 03 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.0+ |
| **Config file** | pyproject.toml (tool.pytest.ini_options) |
| **Quick run command** | `pytest tests/test_tools.py -v -x` |
| **Full suite command** | `pytest tests/ -v --cov=app/tools --cov-report=term-missing` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/test_tools.py -v -x` (affected tool tests)
- **After every plan wave:** Run `pytest tests/ -v --cov=app/tools` (all tool tests + coverage)
- **Before `/gsd:verify-work`:** Full suite green + coverage > 80%
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 03-01-01 | 01 | 1 | TOOL-01 | unit | `pytest tests/test_drug_tools.py::test_search_drug_by_name_returns_structured_response -x` | ❌ W0 | ⬜ pending |
| 03-01-02 | 01 | 1 | TOOL-02 | unit | `pytest tests/test_drug_tools.py::test_search_drugs_by_symptom_filters_constitution -x` | ❌ W0 | ⬜ pending |
| 03-01-03 | 01 | 1 | TOOL-03 | unit | `pytest tests/test_drug_tools.py::test_check_drug_conflicts_returns_conflicts -x` | ❌ W0 | ⬜ pending |
| 03-02-01 | 02 | 1 | TOOL-04 | unit | `pytest tests/test_user_tools.py::test_get_constitution_profile_returns_user_constitutions -x` | ❌ W0 | ⬜ pending |
| 03-02-02 | 02 | 1 | TOOL-05 | unit | `pytest tests/test_retrieval_tools.py::test_retrieve_hybrid_rrf_scoring -x` | ❌ W0 | ⬜ pending |
| 03-03-01 | 03 | 2 | TOOL-06 | unit | `pytest tests/test_tools_registry.py::test_all_tools_registered -x` | ❌ W0 | ⬜ pending |
| 03-03-02 | 03 | 2 | RETR-03 | unit | `pytest tests/test_hybrid_retrieval.py::test_rrf_merges_vector_and_graph -x` | ❌ W0 | ⬜ pending |
| 03-03-03 | 03 | 2 | RETR-04 | unit | `pytest tests/test_responses.py::test_all_responses_have_neo4j_id -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_drug_tools.py` — covers TOOL-01, TOOL-02, TOOL-03 (mock Neo4j)
- [ ] `tests/test_user_tools.py` — covers TOOL-04 (mock User model)
- [ ] `tests/test_retrieval_tools.py` — covers TOOL-05 (mock VectorService + TCMGraphService)
- [ ] `tests/test_tools_registry.py` — covers TOOL-06 (import verification)
- [ ] `tests/test_hybrid_retrieval.py` — covers RETR-03 (RRF algorithm unit tests)
- [ ] `tests/test_responses.py` — covers RETR-04 (Pydantic model validation)
- [ ] `tests/fixtures/mock_services.py` — shared fixtures for mock Neo4j/Qdrant
- [ ] Update `tests/conftest.py` — add mock service fixtures

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| None | - | - | All phase behaviors have automated verification |

*All phase behaviors have automated verification.*

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending