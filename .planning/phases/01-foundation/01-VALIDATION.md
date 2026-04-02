---
phase: 1
slug: foundation
status: draft
nyquist_compliant: true
wave_0_complete: true
created: 2026-04-02
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x (Wave 0 creates scaffolds, Plan 01 installs) |
| **Config file** | pyproject.toml [tool.pytest] |
| **Quick run command** | `pytest tests/ -x -q` |
| **Full suite command** | `pytest tests/ -v --cov=app` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/ -x -q`
- **After every plan wave:** Run `pytest tests/ -v --cov=app`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 01-00-01 | 00 | 0 | - | scaffold | `ls backend/tests/conftest.py` | ✅ W0 | ⬜ pending |
| 01-00-02 | 00 | 0 | - | scaffold | `ls backend/tests/test_*.py` (4 files) | ✅ W0 | ⬜ pending |
| 01-01-01 | 01 | 1 | FOUN-04 | unit | `pytest tests/test_config.py::test_settings_neo4j_defaults -x` | ✅ W0 | ⬜ pending |
| 01-02-01 | 02 | 2 | FOUN-05 | unit | `pytest tests/test_logging.py::test_setup_logging_text_mode -x` | ✅ W0 | ⬜ pending |
| 01-03-01 | 03 | 2 | FOUN-01 | integration | `pytest tests/test_tortoise_models.py::test_user_model_fields -x` | ✅ W0 | ⬜ pending |
| 01-04-01 | 04 | 2 | FOUN-02 | unit | `pytest tests/test_llm_provider.py::test_llm_service_provider_configs -x` | ✅ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

**Status: ✅ COMPLETE** — 00-PLAN.md addresses all Wave 0 requirements.

- [x] `tests/conftest.py` — shared fixtures (db session, settings) — **Created by 00-PLAN.md Task 1**
- [x] `tests/test_config.py` — Settings class tests — **Created by 00-PLAN.md Task 2**
- [x] `tests/test_tortoise_models.py` — Tortoise model tests — **Created by 00-PLAN.md Task 2**
- [x] `tests/test_llm_provider.py` — LLM provider tests — **Created by 00-PLAN.md Task 2**
- [x] `tests/test_logging.py` — Logging configuration tests — **Created by 00-PLAN.md Task 2**
- [x] pytest installed in pyproject.toml — **Plan 01 Task 1 adds pytest to dev dependencies**

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| App starts with Tortoise ORM | FOUN-01 | Requires running server | `uvicorn app.main:app --reload` — check startup logs |
| LLM provider switching | FOUN-02 | Requires API keys | Set LLM_PROVIDER=qwen, start app, call /api/chat |
| /health endpoint returns 200 | FOUN-01 | Requires running server | `curl http://localhost:8000/health` |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 30s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** ✅ Wave 0 plan created, Nyquist compliance achieved