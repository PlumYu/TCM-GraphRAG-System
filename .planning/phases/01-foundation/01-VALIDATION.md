---
phase: 1
slug: foundation
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-02
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x (Wave 0 installs) |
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
| 01-01-01 | 01 | 1 | FOUN-04 | unit | `pytest tests/test_config.py -x` | ❌ W0 | ⬜ pending |
| 01-02-01 | 02 | 1 | FOUN-03 | unit | `pytest tests/test_settings.py -x` | ❌ W0 | ⬜ pending |
| 01-03-01 | 03 | 1 | FOUN-01 | integration | `pytest tests/test_tortoise_models.py -x` | ❌ W0 | ⬜ pending |
| 01-04-01 | 04 | 2 | FOUN-02 | unit | `pytest tests/test_llm_provider.py -x` | ❌ W0 | ⬜ pending |
| 01-05-01 | 05 | 2 | FOUN-05 | unit | `pytest tests/test_logging.py -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/conftest.py` — shared fixtures (db session, settings)
- [ ] `tests/test_config.py` — Settings class tests
- [ ] `tests/test_tortoise_models.py` — Tortoise model tests
- [ ] `tests/test_llm_provider.py` — LLM provider tests
- [ ] `tests/test_logging.py` — Logging configuration tests
- [ ] pytest installed in pyproject.toml

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| App starts with Tortoise ORM | FOUN-01 | Requires running server | `uvicorn app.main:app --reload` — check startup logs |
| LLM provider switching | FOUN-02 | Requires API keys | Set LLM_PROVIDER=qwen, start app, call /api/chat |
| /health endpoint returns 200 | FOUN-01 | Requires running server | `curl http://localhost:8000/health` |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending