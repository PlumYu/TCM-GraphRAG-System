# Phase 9: chat.py 集成修复与非流式端点清理 - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

修复 chat.py 中审计发现的 4 项预存集成问题（GAP-01~04）：补齐 `initial_state` 缺失字段、移除已废弃的非流式端点及死代码、清理 ORM 默认值残留、移除测试 hack。同时确保 `ruff check` 全局无 F841 未使用变量警告。

</domain>

<decisions>
## Implementation Decisions

### initial_state 字段补齐 (GAP-01)
- **D-01:** `user_id` 使用 `current_user.id` 直接填充到 `initial_state`，chat_stream 函数已有 `current_user` 参数。
- **D-02:** `metrics` 初始化为空 MetricsAccumulator：`{"token_usage": [], "latency_ms": {}}`，节点运行过程中累加数据。
- **D-03:** `model_tier` 默认值设为 `"heavy"`，triage_node 根据意图分流可降级为 `"light"`。

### 非流式端点移除 (GAP-02)
- **D-04:** 直接删除 `POST /api/chat`（chat.py:160-287 整个 `chat_with_tcm` 函数），不保留兼容接口。前端已全部使用 `/chat/stream`。
- **D-05:** 同时删除 `from app.services.llm import call_qwen_multi_turn` 导入（chat.py:21）。
- **D-06:** 全局引用清理 — 检查前端 API 封装、测试文件、文档中是否有对 `POST /api/chat` 的引用并一并清理。
- **D-07:** `current_round_prompt` 变量随端点删除自然消失，无需单独处理。

### ORM 默认值迁移 (GAP-03)
- **D-08:** 代码层面：移除 `ChatHistory.session_id` 的 `default="default"` 参数。
- **D-09:** 数据库层面：使用 Aerich 生成迁移脚本，ALTER TABLE 移除 column 的 DEFAULT 值。用户明确要求使用 Aerich，覆盖 REQUIREMENTS.md 中的 v3.0 Out of Scope 限制。

### 测试 hack 清理 (GAP-04)
- **D-10:** 移除 `test_session_endpoints.py` 的 pre-import patch hack（第 9-12 行），GAP-02 修复后 `call_qwen_multi_turn` 导入不再存在，hack 自然失效。

### ruff F841 清理
- **D-11:** 对整个 `backend/` 目录执行 `ruff check`，一次性清理所有 F841 未使用变量警告，不限于 chat.py。

### Claude's Discretion
- Aerich 迁移脚本的具体配置和执行步骤
- 全局引用清理时发现的额外死代码处理方式
- F841 清理中涉及非 chat.py 文件的具体修复方式

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 核心修改文件
- `backend/app/routers/chat.py` — 主要修改目标：initial_state 补齐（L102-111）、非流式端点删除（L160-287）、dead import 删除（L21）
- `backend/app/agent/state.py` — AgentState TypedDict 定义，包含 user_id/metrics/model_tier 字段规范
- `backend/app/models/history.py` — ChatHistory 模型，session_id default="default" 待移除（L13）

### 测试文件
- `backend/tests/test_session_endpoints.py` — pre-import patch hack 待移除（L9-12）

### 依赖上下文
- `.planning/REQUIREMENTS.md` — GAP-01~04 需求定义和成功标准
- `.planning/ROADMAP.md` — Phase 9 成功标准（5 项验证条件）
- `backend/pyproject.toml` — Aerich 配置（[tool.aerich] 部分）

### 前序修复参考
- `backend/app/services/llm.py` — call_qwen_multi_turn 函数（将不再被引用）
- `backend/app/agent/prompts.py` — build_system_prompt 函数签名（非流式端点调用了 memories=None）

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `AgentState` TypedDict（state.py）已定义完整字段，initial_state 只需对齐
- `MetricsAccumulator` TypedDict（state.py）提供 metrics 字段的类型规范
- Aerich 已在 pyproject.toml 配置，可直接使用 `aerich migrate` 生成迁移

### Established Patterns
- Phase 5 已通过 `Query(..., min_length=1)` 强制 session_id 必传（BUG-02 修复）
- Phase 7 已将 `tcm_graph` 死导入替换为 `get_service` DI 模式
- `ruff check` 已配置在 pyproject.toml 中（rules: E, F, I）

### Integration Points
- `chat_stream` 函数的 `initial_state` 构建（chat.py:102-111）
- `test_session_endpoints.py` 的模块导入头部（L9-12）
- `ChatHistory.session_id` 字段定义（history.py:13）
- 前端 `frontend/src/api/` 下可能存在对 `/api/chat` 的引用

</code_context>

<specifics>
## Specific Ideas

No specific requirements — open to standard approaches

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 09-chat-integration-fix*
*Context gathered: 2026-04-08*
