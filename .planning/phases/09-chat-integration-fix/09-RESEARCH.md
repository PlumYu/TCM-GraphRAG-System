# Phase 9: chat.py 集成修复与非流式端点清理 - Research

**Researched:** 2026-04-08
**Domain:** FastAPI router refactoring, Tortoise ORM migration (Aerich), dead code cleanup
**Confidence:** HIGH

## Summary

Phase 9 is a surgical cleanup phase: remove dead code from `chat.py` (non-streaming endpoint + dead imports), align `initial_state` with `AgentState` TypedDict, remove an ORM default value via Aerich migration, clean up a test hack, and fix all F841 ruff warnings.

All changes are well-scoped and low-risk. The code to remove is clearly identified (lines 160-287 in chat.py), the fields to add to `initial_state` are already defined in `AgentState` TypedDict, and the F841 violations are exactly 4 instances across 4 files. The only non-trivial subtask is the Aerich migration setup, which requires installing aerich, adding `aerich.models` to `TORTOISE_ORM` config, and running `aerich init-db` before generating the actual migration.

**Primary recommendation:** Execute as a single plan with 5 sequential tasks matching the 4 GAP requirements plus F841 cleanup, with Aerich setup as a prerequisite sub-step of GAP-03.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** `user_id` 使用 `current_user.id` 直接填充到 `initial_state`，chat_stream 函数已有 `current_user` 参数。
- **D-02:** `metrics` 初始化为空 MetricsAccumulator：`{"token_usage": [], "latency_ms": {}}`，节点运行过程中累加数据。
- **D-03:** `model_tier` 默认值设为 `"heavy"`，triage_node 根据意图分流可降级为 `"light"`。
- **D-04:** 直接删除 `POST /api/chat`（chat.py:160-287 整个 `chat_with_tcm` 函数），不保留兼容接口。前端已全部使用 `/chat/stream`。
- **D-05:** 同时删除 `from app.services.llm import call_qwen_multi_turn` 导入（chat.py:21）。
- **D-06:** 全局引用清理 -- 检查前端 API 封装、测试文件、文档中是否有对 `POST /api/chat` 的引用并一并清理。
- **D-07:** `current_round_prompt` 变量随端点删除自然消失，无需单独处理。
- **D-08:** 代码层面：移除 `ChatHistory.session_id` 的 `default="default"` 参数。
- **D-09:** 数据库层面：使用 Aerich 生成迁移脚本，ALTER TABLE 移除 column 的 DEFAULT 值。用户明确要求使用 Aerich，覆盖 REQUIREMENTS.md 中的 v3.0 Out of Scope 限制。
- **D-10:** 移除 `test_session_endpoints.py` 的 pre-import patch hack（第 9-12 行），GAP-02 修复后 `call_qwen_multi_turn` 导入不再存在，hack 自然失效。
- **D-11:** 对整个 `backend/` 目录执行 `ruff check`，一次性清理所有 F841 未使用变量警告，不限于 chat.py。

### Claude's Discretion
- Aerich 迁移脚本的具体配置和执行步骤
- 全局引用清理时发现的额外死代码处理方式
- F841 清理中涉及非 chat.py 文件的具体修复方式

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| GAP-01 | `initial_state` 补充 `user_id`/`metrics`/`model_tier` 字段，与 AgentState 定义一致 | AgentState TypedDict 已定义所有字段（state.py:20-37），chat.py:102-111 缺少 3 个字段，直接添加即可 |
| GAP-02 | 移除非流式端点 `/api/chat`（含 `call_qwen_multi_turn` 死导入、`current_round_prompt` 未使用变量、`build_system_prompt(memories=None)` 调用） | chat.py:160-287 为完整的 `chat_with_tcm` 函数，删除后还需清理 5 个仅被该函数使用的 import/常量 + 前端 `chatApi.sendMessage` 死代码 |
| GAP-03 | `ChatHistory.session_id` 移除 `default="default"` ORM 默认值 | history.py:13 确认有 `default="default"`，Aerich 未安装需先 setup |
| GAP-04 | 移除 `test_session_endpoints.py` 的 pre-import patch hack（GAP-02 修复后不再需要） | test_session_endpoints.py:8-12 确认 hack 存在，依赖 GAP-02 先完成 |
</phase_requirements>

## Architecture Patterns

### Current State Analysis

**chat.py imports (line 1-22):** After GAP-02 removes the non-streaming endpoint, these imports become dead code:
- `import jieba` (line 7) -- only used at line 174
- `from app.agent.prompts import build_system_prompt` (line 14) -- only used at line 238
- `from app.services.llm import call_qwen_multi_turn` (line 21) -- only used at line 272
- `from app.tools.registry import get_service` (line 22) -- only used at line 185

Additionally, the `STOP_WORDS` constant (lines 30-59) is only used at line 175 inside the deleted function.

**initial_state (chat.py:102-111):** Currently missing 3 fields that `AgentState` requires:
```python
# Current (incomplete)
initial_state: AgentState = {
    "messages": [...], "question": question,
    "iterations": 0, "max_iterations": 5,
    "tool_call_history": [], "conflicts_checked": False,
    "is_chat": False, "entities": [],
    # MISSING: user_id, metrics, model_tier
}
```

**AgentState definition (state.py:20-37):** Full TypedDict with all required fields:
- `user_id: int` -- used by tools to fetch user constitution
- `metrics: MetricsAccumulator` -- accumulated in `agent_node` (nodes.py:146-149)
- `model_tier: str` -- set by `triage_node` (nodes.py:108), defaults to `"heavy"`

### Dependency Order

GAP-02 must execute before GAP-04 (removing the import hack depends on the dead import being gone first). GAP-01 and GAP-03 are independent.

Recommended execution order:
1. GAP-01 (initial_state fix) -- independent, simple addition
2. GAP-02 (remove non-streaming endpoint + dead imports + frontend dead code)
3. GAP-04 (remove test hack) -- depends on GAP-02
4. GAP-03 (ORM default removal + Aerich migration)
5. F841 cleanup (ruff --select F841)

### Anti-Patterns to Avoid
- **Partial import cleanup:** When removing the endpoint, ALL newly-dead imports must go in the same commit, not left for ruff to catch later.
- **Forgetting frontend dead code:** `chatApi.sendMessage` in `frontend/src/api/chat.js` (lines 7-15) is dead code referencing `POST /api/chat` -- must be cleaned up per D-06.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| DB schema migration | Raw SQL `ALTER TABLE` | Aerich `migrate` + `upgrade` | Reproducible, version-controlled migrations |
| Dead import detection | Manual grep | `ruff check --select F811,F401` after edits | Catches all unused imports automatically |
| F841 fixes | Manual inspection | `ruff check --select F841 --fix` | Auto-fixable for simple cases |

## Aerich Migration Setup (Claude's Discretion)

**Current state:** Aerich is configured in `pyproject.toml` (`[tool.aerich]`) but NOT installed, and `aerich.models` is NOT in the `TORTOISE_ORM` config. The `migrations/models/` directory is empty (no prior migrations).

**Required setup steps (before generating the migration):**

1. Install aerich: `uv add aerich --dev`
2. Add `"aerich.models"` to `TORTOISE_ORM["apps"]["models"]["models"]` list in `config.py`
3. Run `aerich init -t app.core.config.TORTOISE_ORM` (creates `aerich.ini` if not exists)
4. Run `aerich init-db` (creates initial migration snapshot from current models -- requires running MySQL)
5. Make the model change (remove `default="default"` from `session_id`)
6. Run `aerich migrate --name remove_session_id_default` (generates migration file)

**IMPORTANT:** Steps 3-4 and 6 require a running MySQL database (Docker must be up). The `aerich init-db` step will create the `aerich` table in the database to track migration state.

**Fallback if MySQL is not available:** Write the migration SQL manually as `ALTER TABLE chat_history ALTER COLUMN session_id DROP DEFAULT;` and document it, but still set up Aerich config for future use.

**Confidence:** MEDIUM -- Aerich auto-detection of default removal may or may not work perfectly; manual review of generated migration is required.

## F841 Findings (Complete Inventory)

Current `ruff check --select F841` output (4 violations):

| File | Line | Variable | Fix Strategy |
|------|------|----------|-------------|
| `app/routers/chat.py` | 250 | `current_round_prompt` | Deleted with endpoint (GAP-02) |
| `scripts/inspect_data.py` | 19 | `e` in `except Exception as e` | Change to bare `except Exception:` |
| `tests/test_cache_service.py` | 167 | `result` | Prefix with `_` or call directly without assignment |
| `tests/test_conflict_guard.py` | 117 | `msg` | Remove unused variable, keep `msg_cn` |

After GAP-02 removes the non-streaming endpoint, the chat.py F841 is resolved. Remaining 3 fixes are trivial.

## Frontend Dead Code (D-06)

**`frontend/src/api/chat.js` lines 7-15:**
```javascript
// 1. 发送消息接口
sendMessage(question, sessionId) {
    return request.post("/chat", null, {
      params: {
        question: question,
        session_id: sessionId,
      },
    });
  },
```

This `sendMessage` function is **never called** anywhere in the frontend. `chatApi.sendMessage` has zero references in `chatStore.ts`, `Chat.vue`, or any other file. The Chat.vue `sendMessage` is a local function using SSE streaming via `useSSEStream` composable.

**Action:** Remove `sendMessage` method from `chatApi` object and its comment.

## Common Pitfalls

### Pitfall 1: Import Order Matters for Test Hack
**What goes wrong:** If GAP-04 (test hack removal) is done before GAP-02 (dead import removal), tests will fail at import time because `from app.services.llm import call_qwen_multi_turn` in `chat.py` will cause `ImportError`.
**Why it happens:** The test hack exists precisely to work around this broken import.
**How to avoid:** Execute GAP-02 before GAP-04, or do both in the same atomic edit.
**Warning signs:** `ImportError: cannot import name 'call_qwen_multi_turn'` during test collection.

### Pitfall 2: Aerich init-db on Existing Database
**What goes wrong:** `aerich init-db` may try to create tables that already exist.
**Why it happens:** The database was created without Aerich; tables exist but no migration history.
**How to avoid:** Use `aerich init-db --safe` flag (if available) or handle the "table already exists" error gracefully. Alternatively, `aerich init-db` may succeed if it only creates the `aerich` tracking table.
**Warning signs:** SQL errors about duplicate table names.

### Pitfall 3: Forgetting to Clean Imports After Endpoint Removal
**What goes wrong:** `ruff check` reports F401 (unused imports) after removing the endpoint.
**Why it happens:** 4 imports + 1 constant (`STOP_WORDS`) were only used by the deleted function.
**How to avoid:** Remove imports and constants in the same edit as the endpoint deletion.
**Warning signs:** `ruff check` F401 warnings after the change.

### Pitfall 4: Stale `aerich.ini` Configuration
**What goes wrong:** `aerich init` creates `aerich.ini` but uses wrong paths.
**Why it happens:** The `[tool.aerich]` in `pyproject.toml` already has config -- `aerich init` should respect it, but newer versions may create a separate `aerich.ini`.
**How to avoid:** Check if `aerich` reads config from `pyproject.toml` directly (it does -- the `[tool.aerich]` section is the primary config). Running `aerich init` may be unnecessary if `pyproject.toml` config is sufficient.

## Code Examples

### GAP-01: initial_state Fix
```python
# Source: chat.py:102-111, state.py:20-37
initial_state: AgentState = {
    "messages": [{"role": "user", "content": question}],
    "question": question,
    "iterations": 0,
    "max_iterations": 5,
    "tool_call_history": [],
    "conflicts_checked": False,
    "is_chat": False,
    "entities": [],
    # GAP-01: Add missing fields to match AgentState
    "user_id": current_user.id,                       # D-01
    "metrics": {"token_usage": [], "latency_ms": {}},  # D-02
    "model_tier": "heavy",                             # D-03
}
```

### GAP-02: Imports to Remove After Endpoint Deletion
```python
# REMOVE these lines:
# Line 7:  import jieba
# Line 14: from app.agent.prompts import build_system_prompt
# Line 21: from app.services.llm import call_qwen_multi_turn
# Line 22: from app.tools.registry import get_service
# Lines 30-59: STOP_WORDS = { ... }
# Lines 160-287: entire chat_with_tcm function
```

### GAP-03: ORM Model Change
```python
# Before (history.py:12-14):
session_id = fields.CharField(
    max_length=64, null=False, db_index=True, default="default"
)

# After:
session_id = fields.CharField(
    max_length=64, null=False, db_index=True
)
```

### GAP-04: Test Hack Removal
```python
# REMOVE lines 8-12 from test_session_endpoints.py:
# # Patch missing call_qwen_multi_turn before chat module import (legacy dead code)
# import app.services.llm as _llm_mod
# if not hasattr(_llm_mod, "call_qwen_multi_turn"):
#     _llm_mod.call_qwen_multi_turn = lambda *a, **kw: ""  # type: ignore[attr-defined]
```

### F841 Fixes
```python
# scripts/inspect_data.py:19 -- remove unused 'e'
except Exception:      # was: except Exception as e:
    print(f" Failed")

# tests/test_cache_service.py:167 -- prefix with underscore
_result = await svc.hybrid_retrieve(...)  # was: result = ...

# tests/test_conflict_guard.py:117 -- remove unused variable
# REMOVE: msg = MockMessage(content="Ren shen and Huang qi are good")
# Keep only msg_cn on line 119
```

## Project Constraints (from CLAUDE.md)

- **Package manager:** `uv` for Python dependencies
- **Lint:** `ruff check` (rules: E, F, I) + `ruff format`
- **Git:** Atomic commits, `type(scope): description` format
- **No push** unless explicitly requested
- **Diff minimal:** Only change what the task requires
- **Root cause fix:** No workarounds -- the test hack IS the workaround being removed
- **Aerich override:** User explicitly decided to use Aerich for GAP-03 (D-09), overriding REQUIREMENTS.md Out of Scope

## Open Questions

1. **Aerich init-db on existing database**
   - What we know: Database tables exist, Aerich has never been initialized, `aerich.models` not in TORTOISE_ORM config
   - What's unclear: Whether `aerich init-db` will error on existing tables or handle gracefully
   - Recommendation: Try `aerich init-db`, if it fails on existing tables, use `--safe` flag or create initial migration snapshot manually. The critical migration (remove default) can be written by hand if auto-generation fails.

2. **Aerich version compatibility**
   - What we know: aerich is configured in pyproject.toml but not installed; tortoise-orm >= 0.25.4
   - What's unclear: Which aerich version is compatible with tortoise-orm 0.25.4
   - Recommendation: Install latest aerich (`uv add aerich --dev`) and verify compatibility. Recent aerich versions (0.7+) support tortoise-orm 0.20+.

## Sources

### Primary (HIGH confidence)
- `backend/app/routers/chat.py` -- direct code inspection of all modifications
- `backend/app/agent/state.py` -- AgentState TypedDict field definitions
- `backend/app/models/history.py` -- ChatHistory.session_id default value
- `backend/tests/test_session_endpoints.py` -- pre-import patch hack location
- `ruff check --select F841` output -- exact F841 violation inventory
- `frontend/src/api/chat.js` -- dead `sendMessage` function
- `frontend/src/stores/chatStore.ts` -- confirms `sendMessage` is never used

### Secondary (MEDIUM confidence)
- Aerich migration workflow (web search + pyproject.toml config)

## Metadata

**Confidence breakdown:**
- Code changes (GAP-01, GAP-02, GAP-04): HIGH -- all targets verified via direct code inspection
- F841 cleanup: HIGH -- exact violations enumerated from ruff output
- Aerich migration (GAP-03): MEDIUM -- Aerich not installed, init-db on existing DB has unknowns
- Frontend cleanup: HIGH -- grep confirms `sendMessage` has zero call sites

**Research date:** 2026-04-08
**Valid until:** 2026-05-08 (stable -- no version-sensitive findings)
