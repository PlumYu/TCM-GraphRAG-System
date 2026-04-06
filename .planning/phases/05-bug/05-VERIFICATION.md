---
phase: 05-bug
verified: 2026-04-07T00:00:00Z
status: passed
score: 5/5 must-haves verified
re_verification: false
---

# Phase 05: Bug Fix and Dead Code Cleanup Verification Report

**Phase Goal:** 修复所有已知 bug 并移除死代码，使代码库达到干净、可信赖的基线状态
**Verified:** 2026-04-07
**Status:** PASSED
**Re-verification:** No — initial verification

---

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | SSE 流在任何异常路径都发送终止信号，前端 `isStreaming` 不再卡死 | ✓ VERIFIED | `event_generator` 的 `except` 块 yield `ERROR` 事件；前端 `useSSEStream.ts` 的 `error` handler（L90-93）和 `finally` 块（L154-157）均无条件置 `isStreaming=false`，任何路径均能解锁 |
| 2 | 后端拒绝不带合法 `session_id` 的请求，`session_id=default` 不再出现在数据库中 | ✓ VERIFIED | `chat.py` L65、L162：两个端点均为 `session_id: str = Query(..., min_length=1)`；无默认值；无 `uuid.uuid4()` fallback |
| 3 | 代码库中不存在 Legacy graph 死函数 | ✓ VERIFIED | `graph.py` 中无 `route_triage_react`、`build_tcm_graph`、`route_triage`、`extract_entities`；全局 grep 仅在第三方 `.venv` 包中命中 |
| 4 | VectorService 全局只有一个实例（DI 管理），系统提示词通过 `prompts.py` 共享构建 | ✓ VERIFIED | `main.py` L51 是唯一 `VectorService()` 构造点；所有其他使用点通过 `app.state.vector_service` 或 `Depends(get_vector_service)` 获取；`chat.py` L13 `from app.agent.prompts import build_system_prompt`，L235 调用 `build_system_prompt(include_disclaimer=False)` |
| 5 | `pytest tests/` 中 4 项 deferred-items 测试全部通过（BUG-03 ~ BUG-06） | ✓ VERIFIED | `pytest tests/test_conflict_guard.py tests/test_memory_service.py` 输出：**25 passed in 3.88s** |

**Score:** 5/5 truths verified

---

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `backend/app/agent/prompts.py` | 修复后的 `format_memory_notification`；合并说话风格规范的 `BASE_SYSTEM_PROMPT` | ✓ VERIFIED | L132 含 `memory_summary="、".join(items[:3])`（无反斜杠）；L10-15 含完整五条说话风格规范；`build_system_prompt()` 签名不变 |
| `backend/app/agent/graph.py` | 无 `route_triage_react` 的 ReAct Agent 图定义 | ✓ VERIFIED | 文件共 59 行；无 `route_triage_react` 字符串；`build_react_agent_graph()` 正常定义 |
| `backend/app/routers/chat.py` | `session_id: str = Query(..., min_length=1)`；通过 `build_system_prompt()` 生成系统提示词 | ✓ VERIFIED | L65、L162 为 `Query(..., min_length=1)`；L13 import `build_system_prompt`；L232-236 使用 `build_system_prompt(include_disclaimer=False)` |
| `backend/tests/test_conflict_guard.py` | 使用中文药名；字段级断言 | ✓ VERIFIED | L37 `"人参和黄芪补气效果很好"`；L257-258 字段级检查；L277-278 字段级检查 |
| `backend/tests/test_memory_service.py` | 修正 `call_args` 路径至 `metadata.get("expires_at")` | ✓ VERIFIED | L61-62 `metadata = call_args.kwargs.get("metadata", {})`；L62 `expires_at_str = metadata.get("expires_at")` |

---

### Key Link Verification

| From | To | Via | Status | Details |
|------|-----|-----|--------|---------|
| `tests/test_conflict_guard.py` | `app/agent/nodes.py` | `from app.agent.nodes import conflict_guard_node, update_state_after_tools` | ✓ WIRED | L5-11 完整 import |
| `tests/test_memory_service.py` | `app/services/memory_service.py` | `from app.services.memory_service import MemoryService` | ✓ WIRED | L9 完整 import |
| `app/routers/chat.py` | `app/agent/prompts.py` | `from app.agent.prompts import build_system_prompt` | ✓ WIRED | L13 import；L235 调用 |
| `app/routers/chat.py` | `fastapi.Query` | `session_id: str = Query(..., min_length=1)` 参数验证 | ✓ WIRED | L8 import `Query`；L65、L162 使用 |

---

### Data-Flow Trace (Level 4)

本阶段主要是 bug 修复和死代码清理，不涉及新的数据渲染组件，跳过 Level 4 数据流追踪。

---

### Behavioral Spot-Checks

| Behavior | Evidence | Status |
|----------|----------|--------|
| `prompts.py` 可正常导入 | 模块无语法错误，`format_memory_notification` L132 格式正确 | ✓ PASS |
| `graph.py` 不含 `route_triage_react` | 文件 59 行，grep 无命中 | ✓ PASS |
| 25 个测试全部通过 | `pytest` 输出：25 passed in 3.88s | ✓ PASS |
| `session_id=default` 已消除 | chat.py 两处均为 `Query(..., min_length=1)`，无 `"default"` 字符串 | ✓ PASS |
| VectorService 单例 | `main.py` 唯一构造点 L51；其余通过 DI 获取 | ✓ PASS |

---

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|------------|-------------|--------|----------|
| BUG-01 | 05-01 | `done` SSE 事件在异常路径也必须发送，前端不再卡在 `isStreaming=true` | ✓ SATISFIED | `error` 事件 handler（`useSSEStream.ts` L90-93）和 `finally` 块（L154-157）均置 `isStreaming=false`；后端 `except` 块 yield `ERROR` 事件使流正常终止 |
| BUG-02 | 05-02 | 移除 `session_id=default` 默认值，后端强制要求客户端传入非空参数 | ✓ SATISFIED | `chat.py` L65、L162 均为 `Query(..., min_length=1)` |
| BUG-03 | 05-01 | 修复 conflict_guard 测试使用英文药名导致检测失败 | ✓ SATISFIED | `test_conflict_guard.py` L37、L145 使用中文"人参和黄芪" |
| BUG-04 | 05-01 | 修复 `update_state_after_tools` 断言不匹配 | ✓ SATISFIED | L257-258、L277-278 均改为字段级检查 |
| BUG-05 | 05-01 | 修复 memory_service TTL 测试检查错误的 call_args 路径 | ✓ SATISFIED | `test_memory_service.py` L61-66、L83-90 均从 `metadata` 字典取 `expires_at` |
| BUG-06 | 05-01 | 修复 `prompts.py` 转义引号语法错误 | ✓ SATISFIED | `prompts.py` L132：`"、".join(items[:3])` 无反斜杠 |
| CLEAN-01 | 05-01 | 移除 Legacy graph（`build_tcm_graph`、`route_triage`、`extract_entities`、`route_triage_react` 等） | ✓ SATISFIED | `graph.py` 无死函数；全局 grep 仅命中 `.venv` 第三方包 |
| CLEAN-02 | 05-01 | 消除 VectorService 双重实例化，统一为 DI 管理的单例 | ✓ SATISFIED | `main.py` L51 唯一构造点；其余使用 `app.state.vector_service` 或 `Depends(get_vector_service)` |
| CLEAN-03 | 05-02 | 提取系统提示词到 `prompts.py`，消除 chat.py 中的重复 | ✓ SATISFIED | `prompts.py` `BASE_SYSTEM_PROMPT` 含完整说话风格规范和核心规则；`chat.py` 改用 `build_system_prompt()` |

---

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `backend/app/routers/chat.py` | 247 | `current_round_prompt` 定义后未 append 到 `messages` (ruff F841) | ⚠️ Warning | `/chat` 端点无法将当前轮次的 RAG 上下文发送给 LLM；但此问题为 v1.0 预存问题，不在本阶段修复范围内，SUMMARY 中已显式记录 |

**说明：** 该 anti-pattern 不阻塞本阶段目标（bug 修复和死代码清理），但标记为已知预存问题，建议在后续阶段处理。

---

### Human Verification Required

无需人工验证。所有成功标准均可通过代码检查和测试执行自动验证。

---

## Gaps Summary

本阶段无 gap。所有 5 个可观测目标均已验证，9 个需求 ID 全部覆盖，25 个测试全部通过，代码与 SUMMARY 声明一致。

唯一值得注意的是 `chat.py` 中 `current_round_prompt` 变量定义但未使用（F841），这是 v1.0 预存缺陷，已在 05-02-SUMMARY 中明确记录，不属于本阶段修复范围。

---

_Verified: 2026-04-07_
_Verifier: Claude (gsd-verifier)_
