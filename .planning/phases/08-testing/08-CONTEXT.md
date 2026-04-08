# Phase 8: 测试补充 - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

为关键路径补充测试覆盖：ReAct Agent 完整流程集成测试、体质评分逻辑单元测试、会话端点测试。三个需求（TEST-01、TEST-02、TEST-03），不含新功能或重构。

</domain>

<decisions>
## Implementation Decisions

### ReAct Agent 集成测试 (TEST-01)
- **D-01:** 扩展现有 `test_react_integration.py`，新增 SSE 事件流端到端测试用例，不新建独立文件。
- **D-02:** mock 粒度为图级集成 — mock LLM 服务 + mock 工具函数，让 LangGraph 图真正编译和执行，测试图的连接和路由逻辑。
- **D-03:** conflict guard 测试覆盖触发检查路径：LLM 回答包含药名 + `conflicts_checked=False` → 验证路由到 conflict_guard → 注入 `check_drug_conflicts` 工具调用。不测试跳过路径（已有测试覆盖）。
- **D-04:** SSE 事件序列验证：验证完整流程产出的事件序列包含 `agent_start → tool_call → tool_result → content → done`。

### 体质评分逻辑测试 (TEST-02)
- **D-05:** 先将体质评分逻辑从 `routers/user.py:28-98` 抽取为独立纯函数（如 `services/constitution.py::calculate_constitution`），再对纯函数做单元测试。路由函数只负责参数校验和数据库保存。
- **D-06:** 完整边界值覆盖策略：
  - 专业模式（60 题）：9 种体质 × 确诊(≥40)/倾向(30-39)/无(<30) 三个区间
  - 平和质判定：分数 ≥60 且无偏颇 → 平和质；分数 ≥60 但有偏颇 → 不判平和
  - 无任何体质达标 → "基本平和"
  - 未回答题目默认分数 1
  - 简易模式（9 题）：8 种偏颇体质 ≥3 触发、平和质(109) ≥4 判定、全部 <3 且 109 <4 → "体质特征不明显"
  - 空答案 → 400 错误

### 会话端点测试 (TEST-03)
- **D-07:** 纯 mock ORM 方式测试 — mock Tortoise ORM 的 `filter/count/delete/save` 方法，不依赖真实数据库。轻量、快速、CI 友好。
- **D-08:** 双用户权限隔离 — 构造 user_A 和 user_B 的 mock，验证 user_A 无法访问/删除/重命名 user_B 的会话（返回 404）。
- **D-09:** 覆盖三个端点：`GET /chat/sessions`（列表）、`PATCH /chat/sessions/{id}`（重命名）、`DELETE /chat/sessions/{id}`（删除）。
- **D-10:** 重命名端点验证标题截断逻辑（>50 字符截断、>15 字符加 "..."）。

### Claude's Discretion
- SSE 事件序列验证的具体 mock 编排方式（如何组合 LangGraph astream_events）
- 体质纯函数的具体签名和返回值类型设计
- ORM mock 的具体 fixture 实现方式
- 测试用例的具体分数值选择（只要覆盖边界即可）

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 测试需求
- `.planning/REQUIREMENTS.md` — TEST-01、TEST-02、TEST-03 需求定义和成功标准
- `.planning/codebase/TESTING.md` — 完整的测试模式、fixture、mock 约定文档

### Agent 集成测试核心文件
- `backend/tests/test_react_integration.py` — 现有 AGNT-01~04 测试，TEST-01 在此文件扩展
- `backend/app/agent/graph.py` — ReAct Agent 图定义（`build_react_agent_graph`）
- `backend/app/agent/nodes.py` — 节点函数（`agent_node`, `triage_node`, `conflict_guard_node`, `should_continue`）
- `backend/app/agent/state.py` — AgentState TypedDict
- `backend/app/api/sse_events.py` — SSEEventType 枚举 + sse_event() 序列化
- `backend/tests/test_sse_stream.py` — 现有 SSE 测试（可参考 mock 模式）

### 体质评分核心文件
- `backend/app/routers/user.py` — 体质评分逻辑（line 28-98），需抽取纯函数
- `backend/app/models/user.py` — User 模型（constitutions JSONField）

### 会话端点核心文件
- `backend/app/routers/chat.py` — `get_chat_sessions`(310)、`rename_session`(381)、`delete_session`(422)
- `backend/app/models/history.py` — ChatHistory 模型定义
- `backend/app/deps.py` — `get_current_user` 依赖

### 共享 fixture
- `backend/tests/conftest.py` — 全局 fixture 和 sys.modules mock
- `backend/tests/fixtures/mock_services.py` — 服务 mock 模板

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `test_react_integration.py` MockMessage 类 — 可复用于新的 SSE 流测试
- `conftest.py` sys.modules mock — 阻断 CUDA 导入，已有模式
- `fixtures/mock_services.py` — `mock_graph_service`, `mock_vector_service` fixture 模板
- `test_sse_stream.py` — SSE 事件解析的 mock 模式可参考

### Established Patterns
- `@pytest.mark.unit` / `@pytest.mark.integration` 标记区分测试类型
- `patch()` 上下文管理器用于服务隔离
- TypedDict 直接构造作为 AgentState 输入
- `.invoke({})` 调用工具函数（非直接函数调用）
- `asyncio_mode = "auto"` 不需要显式 `@pytest.mark.asyncio`（但仍可加）

### Integration Points
- 体质纯函数抽取后，`routers/user.py` 的 `update_user_constitution` 需要调用新函数
- 会话端点测试需要 mock `Depends(get_current_user)` 返回不同用户
- Agent 集成测试需要 mock `app.services.llm.llm_service` 和工具函数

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

*Phase: 08-testing*
*Context gathered: 2026-04-08*
