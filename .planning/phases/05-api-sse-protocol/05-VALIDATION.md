---
phase: 05
slug: api-sse-protocol
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-02
---

# Phase 5 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.0+ with pytest-asyncio 0.23+ |
| **Config file** | pyproject.toml `[tool.pytest.ini_options]` |
| **Quick run command** | `pytest tests/test_event_mapper.py -v -x` |
| **Full suite command** | `pytest tests/ -v --cov=app/api --cov-report=term-missing` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/test_event_mapper.py -x`
- **After every plan wave:** Run `pytest tests/ -v --cov=app/api`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 05-01-01 | 01 | 1 | APIL-04 | unit | `pytest tests/test_sse_events.py -v` | ❌ W0 | ⬜ pending |
| 05-01-02 | 01 | 1 | APIL-04 | unit | `pytest tests/test_sse_models.py -v` | ❌ W0 | ⬜ pending |
| 05-02-01 | 02 | 1 | APIL-02 | unit | `pytest tests/test_event_mapper.py::test_map_tool_call -v` | ❌ W0 | ⬜ pending |
| 05-02-02 | 02 | 1 | APIL-03 | unit | `pytest tests/test_event_mapper.py::test_conflict_warning_extraction -v` | ❌ W0 | ⬜ pending |
| 05-03-01 | 03 | 2 | APIL-01 | integration | `pytest tests/test_sse_stream.py::test_terminal_event_on_success -v` | ❌ W0 | ⬜ pending |
| 05-03-02 | 03 | 2 | APIL-01 | integration | `pytest tests/test_sse_stream.py::test_error_event_on_llm_failure -v` | ❌ W0 | ⬜ pending |
| 05-03-03 | 03 | 2 | APIL-02 | integration | `pytest tests/test_sse_stream.py::test_tool_call_result_sequence -v` | ❌ W0 | ⬜ pending |
| 05-03-04 | 03 | 2 | APIL-04 | integration | `pytest tests/test_sse_stream.py::test_astream_v2_called -v` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_sse_events.py` — unit tests for SSEEventType enum and sse_event helper
- [ ] `tests/test_sse_models.py` — unit tests for Pydantic event payload models
- [ ] `tests/test_event_mapper.py` — unit tests for map_astream_event() and build_conflict_warning()
- [ ] `tests/test_sse_stream.py` — integration tests for SSE generator behavior
- [ ] `tests/fixtures/mock_agent.py` — mock LangGraph stream generator for tests
- [ ] SSE event schema models in `backend/app/api/sse_models.py`

*(Existing test infrastructure: `tests/conftest.py`, `tests/fixtures/mock_services.py` provides mock_graph_service, mock_vector_service, mock_user)*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Swagger UI event docs display | APIL-04 | OpenAPI schema correctness needs visual verification | Navigate to `/docs`, verify SSE event models appear in schema section |
| SSE stream connection persistence | APIL-01 | Real network behavior hard to mock reliably | Use browser DevTools Network tab, observe SSE connection stays open until done/error |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending