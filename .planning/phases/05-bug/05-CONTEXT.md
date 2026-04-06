# Phase 5: Bug 修复与死代码清理 - Context

**Gathered:** 2026-04-06
**Status:** Ready for planning

<domain>
## Phase Boundary

修复所有已知 bug 并移除死代码，使代码库达到干净、可信赖的基线状态。

注意：BUG-01、CLEAN-01、CLEAN-02 已在 v2.0 期间实际解决，本阶段需验证并标记完成。剩余工作集中在 BUG-02、BUG-03~06、CLEAN-03。

</domain>

<decisions>
## Implementation Decisions

### 已修复需求处理
- **D-01:** BUG-01 (SSE done 事件)、CLEAN-01 (Legacy graph)、CLEAN-02 (VectorService 双重实例化) 标记为「已在 v2.0 完成」，不再动代码。仅清理残留的 `route_triage_react` 死函数（`graph.py` 中一行 `return "agent"` 的无用函数）。
- **D-02:** 不为这三项补写回归测试，BUG-01 已有 `test_sse_done_event.py` 覆盖。

### session_id 修复 (BUG-02)
- **D-03:** 后端两个端点 (`/chat/stream`, `/chat`) 移除 `session_id: str = "default"` 默认值，改为必传参数并验证 UUID 格式。非 UUID 格式返回 422。
- **D-04:** 只修后端。前端已有 UUID 生成逻辑（chatStore.ts），假设前端行为正确。如果后续发现前端遗漏，单独修复。

### 测试修复 (BUG-03 ~ BUG-06)
- **D-05:** 先跑 `pytest tests/` 看实际失败，根据实际错误信息修复，不预设问题所在。
- **D-06:** BUG-06 (prompts.py 转义引号) 没有 test_prompts.py，修复后只做语法验证（import 不报错），不单独创建测试文件。测试属于 Phase 8 范畴。

### 提示词统一 (CLEAN-03)
- **D-07:** 所有端点统一使用 `prompts.py` 的 `build_system_prompt()` 共享函数。`/chat` 端点的内联提示词删除，改为调用共享函数。`/chat/stream` 也通过 agent state 注入相同提示词。
- **D-08:** 人设以 `prompts.py` 现有的 `BASE_SYSTEM_PROMPT`（「16岁中医世家小师妹」）为基准。`/chat` 端点简略版的规则合并进 `prompts.py`。

### Claude's Discretion
- CLEAN-01 残留清理的具体方式（直接删除 `route_triage_react` 及其 graph 中的引用边）
- BUG-03~06 修复的具体技术细节（根据实际测试输出决定）
- prompts.py 规则合并的具体措辞（保留完整性，不改变业务语义）

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Bug 修复
- `.planning/codebase/CONCERNS.md` — 所有已知 bug 的详细描述、触发条件、文件位置
- `.planning/REQUIREMENTS.md` — BUG-01 ~ BUG-06、CLEAN-01 ~ CLEAN-03 需求定义

### 核心文件
- `backend/app/routers/chat.py` — BUG-02 (session_id 默认值 line 64, 213)、CLEAN-03 (内联提示词 line 288-296)
- `backend/app/agent/graph.py` — CLEAN-01 残留 (route_triage_react line 27)
- `backend/app/agent/prompts.py` — CLEAN-03 统一目标 (BASE_SYSTEM_PROMPT, build_system_prompt)

### 测试文件
- `backend/tests/test_conflict_guard.py` — BUG-03 (英文药名) + BUG-04 (update_state 断言)
- `backend/tests/test_memory_service.py` — BUG-05 (TTL call_args 路径)
- `backend/app/agent/prompts.py` — BUG-06 (转义引号语法错误)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `prompts.py` 已有 `build_system_prompt()` 和 `format_memory_context()` — CLEAN-03 的统一目标已经存在，只需让端点实际调用它
- `test_sse_done_event.py` — BUG-01 的验证测试已存在

### Established Patterns
- FastAPI 依赖注入（`app.state` + `get_service()`）— VectorService 已迁移到此模式
- Pydantic `Field(...)` 验证 — 可用于 session_id UUID 格式校验
- `test_conflict_guard.py` 中 BUG-03/04 测试与 conflict guard 逻辑测试合并在同一文件

### Integration Points
- `chat.py` 是 BUG-02 和 CLEAN-03 的主要修改点 — 两个变更集中在同一文件
- `graph.py` 只需删除 `route_triage_react` 函数和对应的 `add_conditional_edges` 调用（如果有的话）
- `prompts.py` 作为 CLEAN-03 的统一目标，需要接收 `/chat` 端点的规则合并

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

*Phase: 05-bug*
*Context gathered: 2026-04-06*
