# Phase 5: Bug 修复与死代码清理 - Research

**Researched:** 2026-04-06
**Domain:** Bug fixes, dead code removal, test fixes, prompt consolidation
**Confidence:** HIGH

## Summary

Phase 5 涉及 9 个需求，其中 BUG-01 / CLEAN-01 / CLEAN-02 已在 v2.0 期间实际解决（CONTEXT.md D-01），仅需清理残留死函数。实际工作集中在 4 个方向：

1. **BUG-02** (session_id 验证) — 移除 `session_id="default"` 默认值，强制 UUID 校验。但研究发现前端 `createSession()` 生成的格式是 `sess_` + 随机字符串（非 UUID），这与 D-03 决定的"验证 UUID 格式"存在冲突，需要 planner 决定验证策略。
2. **BUG-03~06** (测试修复) — 6 个测试失败，根因已定位：英文药名 vs 中文药名列表、`update_state_after_tools` 返回值变更、`expires_at` 传递路径错误、`prompts.py` 转义引号语法错误。
3. **CLEAN-01 残留** — `route_triage_react` 死函数（graph.py line 27-29），从未被调用。
4. **CLEAN-03** (提示词统一) — `/chat` 端点有独立的 5 条规则系统提示词（line 289-296），需合并到 `prompts.py` 的 `build_system_prompt()` 中。

**Primary recommendation:** 先修 BUG-06（prompts.py 语法错误阻止模块导入），再修测试（BUG-03~05），然后处理 BUG-02 和 CLEAN-03，最后清理 CLEAN-01 残留。

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** BUG-01 (SSE done 事件)、CLEAN-01 (Legacy graph)、CLEAN-02 (VectorService 双重实例化) 标记为「已在 v2.0 完成」，不再动代码。仅清理残留的 `route_triage_react` 死函数（`graph.py` 中一行 `return "agent"` 的无用函数）。
- **D-02:** 不为这三项补写回归测试，BUG-01 已有 `test_sse_done_event.py` 覆盖。
- **D-03:** 后端两个端点 (`/chat/stream`, `/chat`) 移除 `session_id: str = "default"` 默认值，改为必传参数并验证 UUID 格式。非 UUID 格式返回 422。
- **D-04:** 只修后端。前端已有 UUID 生成逻辑（chatStore.ts），假设前端行为正确。如果后续发现前端遗漏，单独修复。
- **D-05:** 先跑 `pytest tests/` 看实际失败，根据实际错误信息修复，不预设问题所在。
- **D-06:** BUG-06 (prompts.py 转义引号) 没有 test_prompts.py，修复后只做语法验证（import 不报错），不单独创建测试文件。
- **D-07:** 所有端点统一使用 `prompts.py` 的 `build_system_prompt()` 共享函数。`/chat` 端点的内联提示词删除，改为调用共享函数。`/chat/stream` 也通过 agent state 注入相同提示词。
- **D-08:** 人设以 `prompts.py` 现有的 `BASE_SYSTEM_PROMPT`（「16岁中医世家小师妹」）为基准。`/chat` 端点简略版的规则合并进 `prompts.py`。

### Claude's Discretion
- CLEAN-01 残留清理的具体方式（直接删除 `route_triage_react` 及其 graph 中的引用边）
- BUG-03~06 修复的具体技术细节（根据实际测试输出决定）
- prompts.py 规则合并的具体措辞（保留完整性，不改变业务语义）

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| BUG-01 | `done` SSE 事件在异常路径也必须发送 | 已在 v2.0 修复 — `done_sent` flag pattern 已实现（chat.py L102-206），`test_sse_done_event.py` 覆盖 |
| BUG-02 | 移除 `session_id=default` 默认值，强制 UUID | chat.py L64 和 L213 需修改；**注意前端冲突**见 Open Questions |
| BUG-03 | 修复 conflict_guard 测试使用英文药名 | 2 个测试失败 — 测试用 "Ren shen" 但 DRUG_LIST 全中文，见 Pitfall 1 |
| BUG-04 | 修复 update_state_after_tools 断言不匹配 | 2 个测试失败 — `update_state_after_tools` 现在总返回 `tool_call_history` 键，见 Pitfall 2 |
| BUG-05 | 修复 memory_service TTL 测试检查错误的 call_args 路径 | 2 个测试失败 — 测试查 `kwargs.get("expires_at")` 但实际在 `kwargs["metadata"]["expires_at"]`，见 Pitfall 3 |
| BUG-06 | 修复 prompts.py 转义引号语法错误 | 已确认 — L125 `\"` 转义导致 SyntaxError，阻止整个模块导入 |
| CLEAN-01 | 移除 Legacy graph 死代码 | 主体已清理。仅残留 `route_triage_react` (graph.py L27-29)，未被调用 |
| CLEAN-02 | 消除 VectorService 双重实例化 | 已在 v2.0 修复 — 仅 `main.py` lifespan 实例化一次，scripts/evals/tests 各自独立实例化（正确行为） |
| CLEAN-03 | 提取系统提示词到 prompts.py 共享构建 | chat.py L289-296 有独立的 5 条规则人设提示词，需合并到 `prompts.py` `build_system_prompt()` |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- 后端依赖管理使用 `uv` + `pyproject.toml`
- 格式化：`ruff format`；Lint：`ruff check`；类型检查：`ty` 或 `mypy`
- 函数长度控制在 40 行以内
- 显式抛出具体类型的错误，不用裸 `Exception`
- 不要静默忽略错误（`except: pass` 是禁区）
- 错误信息包含足够调试上下文
- Commit message 格式：`type(scope): 简洁描述`
- 保持 diff 最小：修改只涉及当前任务相关的代码
- 根因修复：修 Bug 时找根因，不打补丁

## Architecture Patterns

### 修改文件拓扑

```
backend/app/
├── agent/
│   ├── graph.py          # CLEAN-01: 删除 route_triage_react (L27-29)
│   └── prompts.py        # BUG-06: 修复 L125 转义引号
│                          # CLEAN-03: 合并 /chat 端点的规则
├── routers/
│   └── chat.py           # BUG-02: L64, L213 移除默认值 + UUID 校验
│                          # CLEAN-03: L289-296 替换为 build_system_prompt()
└── tests/
    ├── test_conflict_guard.py  # BUG-03: 改英文药名为中文
    │                            # BUG-04: 更新断言以匹配新返回值
    └── test_memory_service.py  # BUG-05: 修正 call_args 路径检查
```

### 依赖关系与执行顺序

```
BUG-06 (prompts.py 语法修复)
  ↓
CLEAN-03 (提示词合并到 prompts.py)  ← 依赖 prompts.py 可导入
  ↓
BUG-02 (session_id 校验)            ← 独立
BUG-03~05 (测试修复)                ← 独立
CLEAN-01 残留清理                    ← 独立
```

### Anti-Patterns to Avoid
- **不要修改 DRUG_LIST**：BUG-03 是测试问题（英文药名），不是生产代码问题。修测试，不改 DRUG_LIST。
- **不要在 chat.py 新增 import 校验逻辑**：BUG-02 的 UUID 校验应使用 FastAPI 的 Query 参数验证或 Pydantic，不手写 `uuid.UUID()` 解析。
- **不要创建新的 test_prompts.py**：D-06 明确不为 BUG-06 创建新测试文件。

## Actual Bug Analysis

### BUG-03: 英文药名导致 conflict_guard 检测失败

**根因：** 测试数据使用英文药名（"Ren shen", "Huang qi"），但 `_extract_drug_names_from_message` 和 `_contains_drug_names` 基于 `DRUG_LIST`（全中文）做子串匹配。

**影响的测试（2 个）：**
- `test_conflict_guard_blocks_drug_answer_without_check` — MockMessage content 包含 "Ren shen and Huang qi"，检测不到药名，`conflict_guard_node` 返回 `{}`，断言 `"messages" in result` 失败。
- `test_state_guard_integration` — 同理，`should_continue` 返回 `"end"` 而非 `"conflict_guard"`。

**修复方案：** 将测试中的英文药名改为中文（"人参"、"黄芪"），使测试数据与生产环境一致。

### BUG-04: update_state_after_tools 断言不匹配

**根因：** `update_state_after_tools` 现在总是执行 `updates["tool_call_history"] = new_history`（graph.py L314），即使 `new_history` 为空列表也会写入。旧测试期望非 `check_drug_conflicts` 工具返回 `{}`，但实际返回 `{"tool_call_history": []}`.

**影响的测试（2 个）：**
- `test_update_state_marks_conflicts_checked` — 期望 `result == {"conflicts_checked": True}`，实际还包含 `"tool_call_history": [...]`。
- `test_update_state_no_change_for_other_tools` — 期望 `result == {}`，实际为 `{"tool_call_history": []}`.

**修复方案：** 更新测试断言，检查关键字段而非严格相等：
- `assert result["conflicts_checked"] is True` 和 `assert "tool_call_history" in result`
- `assert result.get("conflicts_checked") is None` 或 `assert "conflicts_checked" not in result`

### BUG-05: memory_service TTL 测试检查错误的 call_args 路径

**根因：** `add_memory` 方法将 `expires_at` 放在 `metadata` 字典内（`full_metadata["expires_at"] = expires_at.isoformat()`），然后通过 `asyncio.to_thread(self.memory.add, content, user_id=user_id, metadata=full_metadata)` 调用。

测试检查 `call_args.kwargs.get("expires_at")`（顶层 kwargs），但 `expires_at` 在 `call_args.kwargs["metadata"]["expires_at"]` 中，且是 ISO 格式字符串而非 datetime 对象。

**影响的测试（2 个）：**
- `test_add_memory_constitution_forever` — `call_args.kwargs.get("expires_at")` 返回 None。
- `test_add_memory_symptom_30_days` — 同上。

**修复方案：** 更新测试的 call_args 检查路径：
```python
metadata = call_args.kwargs["metadata"]
expires_at_str = metadata.get("expires_at")
assert expires_at_str is not None
expires_at = datetime.fromisoformat(expires_at_str)
```

### BUG-06: prompts.py 转义引号语法错误

**根因：** `prompts.py` L125 中 `\"` 是非法 Python 语法（在非原始字符串中反斜杠+引号的位置不正确）：
```python
memory_summary=\"、\".join(items[:3])  # 错误
```
应为：
```python
memory_summary="、".join(items[:3])  # 正确
```

**影响：** 整个 `app.agent.prompts` 模块无法导入，导致所有依赖该模块的功能链断裂。

**修复方案：** 移除多余的反斜杠转义。

### BUG-02: session_id="default" 默认值

**根因：** chat.py 两个端点的 `session_id` 参数有默认值 `"default"`：
- L64: `session_id: str = "default"` (chat_stream)
- L213: `session_id: str = "default"` (chat_with_tcm)

**D-03 决定：** 移除默认值，改为必传参数，验证 UUID 格式。

**前端冲突（重要发现）：** `frontend/src/stores/chatStore.ts` L141:
```typescript
const newId = 'sess_' + Math.random().toString(36).substr(2, 9)
```
前端生成的 session_id 格式是 `sess_xxxxxxxxx`，**不是 UUID 格式**。如果后端强制 UUID 验证，前端所有请求都会被拒绝。

**推荐方案（需 planner 决策）：**
- **方案 A**：后端验证改为"非空且长度 >= 8"而非严格 UUID，保持与前端兼容。
- **方案 B**：按 D-03 严格 UUID 校验，但同时修改前端 `createSession()` 用 `crypto.randomUUID()` 生成标准 UUID。D-04 说只修后端，但如果不改前端则整个系统不可用。
- **方案 C**：后端只做"移除默认值 + 必传参数"，不做格式校验。核心目标是消除 `session_id=default` 写入数据库的问题，格式校验留给后续。

### CLEAN-03: 系统提示词统一

**当前状态：**
- `prompts.py` 的 `BASE_SYSTEM_PROMPT` 定义了「16岁中医世家小师妹」人设 + 5 条核心规则
- `chat.py` L289-296 的 `/chat` 端点有独立的「小元」人设 + 6 条说话风格规范
- 两个人设有差异：prompts.py 侧重安全约束，chat.py 侧重说话风格

**合并策略：**
- 以 `BASE_SYSTEM_PROMPT` 为基础
- 将 chat.py 中不重复的规则（活泼语气、边界清晰、简洁明了、呼叫响应机制）合并进去
- `build_system_prompt()` 已接受 `memories` 和 `include_disclaimer` 参数，可能需要扩展参数以支持 `/chat` 端点的知识图谱上下文注入

## Common Pitfalls

### Pitfall 1: 测试数据与生产数据语言不匹配
**What goes wrong:** 测试用英文数据，但生产代码的字典/列表全是中文。测试通过但无法验证真实行为。
**Why it happens:** 测试编写时可能先写了英文占位，后来没有更新。
**How to avoid:** 所有涉及中药名的测试数据统一使用中文。
**Warning signs:** 测试中出现 "Ren shen"、"Huang qi"、"Fu zi" 等拼音。

### Pitfall 2: 断言过于严格（strict equality on dict）
**What goes wrong:** `assert result == {}` 在函数签名变更后立即失败，即使业务逻辑正确。
**Why it happens:** 使用 `==` 对比整个字典而非检查特定字段。
**How to avoid:** 对关键字段做断言（`assert "key" in result` 或 `assert result["key"] == value`），而非全量比较。
**Warning signs:** 测试中大量 `== {}` 或 `== {"key": "value"}` 的严格相等。

### Pitfall 3: Mock 的 call_args 路径与实际调用不匹配
**What goes wrong:** 测试检查 `kwargs.get("expires_at")` 但实际参数在嵌套字典中。
**Why it happens:** 代码重构后 API 签名变了，但测试未同步更新。
**How to avoid:** 修改测试前先打印 `call_args` 确认实际结构。
**Warning signs:** `assert xxx is not None` 的断言失败。

### Pitfall 4: BUG-02 前后端不一致
**What goes wrong:** 后端加了严格 UUID 校验，前端生成的 session_id 不是 UUID，导致所有请求 422。
**Why it happens:** D-04 假设前端行为正确，但实际前端不生成 UUID。
**How to avoid:** planner 必须在 BUG-02 的 task 中明确验证策略，不要盲目按 D-03 字面实现。
**Warning signs:** 后端修改后前端功能测试全部失败。

### Pitfall 5: CLEAN-03 合并时丢失 /chat 端点特有的上下文注入
**What goes wrong:** `/chat` 端点的系统提示词不仅包含人设，还嵌入了知识图谱检索结果、体质信息和核心溯源指令（L308-323）。简单替换为 `build_system_prompt()` 会丢失这些动态部分。
**Why it happens:** 只关注了人设规则合并，忽略了动态上下文。
**How to avoid:** `build_system_prompt()` 只替换人设部分（L289-296），保留 `current_round_prompt`（L308-323）中的知识图谱和体质注入。
**Warning signs:** `/chat` 端点回答不再引用知识图谱数据。

## Code Examples

### BUG-06 修复

```python
# 修复前 (L125):
memory_summary=\"、\".join(items[:3])

# 修复后:
memory_summary="、".join(items[:3])
```

### BUG-02 — session_id 参数改造（推荐方案 C）

```python
# 修复前:
@router.post("/chat/stream")
async def chat_stream(
    request: Request,
    question: str,
    session_id: str = "default",  # 有默认值
    ...
):

# 修复后（移除默认值 + 非空校验，不做 UUID 格式校验）:
from fastapi import Query

@router.post("/chat/stream")
async def chat_stream(
    request: Request,
    question: str,
    session_id: str = Query(..., min_length=1),  # 必传，非空
    ...
):
```

### BUG-03 测试修复 — 改为中文药名

```python
# 修复前:
state: AgentState = {
    "messages": [
        MockMessage(content="Ren shen and Huang qi are good for qi deficiency")
    ],
    ...
}

# 修复后:
state: AgentState = {
    "messages": [
        MockMessage(content="人参和黄芪补气效果很好")
    ],
    ...
}
```

### BUG-04 测试修复 — 断言改为字段检查

```python
# 修复前:
result = update_state_after_tools(state)
assert result == {"conflicts_checked": True}

# 修复后:
result = update_state_after_tools(state)
assert result["conflicts_checked"] is True
assert "tool_call_history" in result
```

### BUG-05 测试修复 — 修正 call_args 路径

```python
# 修复前:
call_args = memory_service.memory.add.call_args
expires_at = call_args.kwargs.get("expires_at")
assert expires_at is not None

# 修复后:
call_args = memory_service.memory.add.call_args
metadata = call_args.kwargs.get("metadata", {})
expires_at_str = metadata.get("expires_at")
assert expires_at_str is not None
expires_at = datetime.fromisoformat(expires_at_str)
```

### CLEAN-03 提示词合并

```python
# prompts.py — 扩展 BASE_SYSTEM_PROMPT
BASE_SYSTEM_PROMPT = """你是"小元"，一位16岁的中医世家小师妹，精通中医药知识，性格活泼可爱，说话亲切自然。

你的职责是帮助用户了解中医药知识，提供用药建议和健康养生指导。

【说话风格规范】
1. 适度活泼：语气亲切自然，句末可以偶尔使用"啦、呢、呀、哦"等自然语气词，绝不要过度卖萌或加戏。
2. 专业严谨：当用户询问具体的疾病、症状或中药时，必须严格基于参考资料给出清晰、有条理的解答。
3. 边界清晰：如果参考资料里没找到用户问的药，请直接告知"抱歉呀，小元的系统里暂时还没有收录这个药的资料"。
4. 简洁明了：拒绝长篇大论的废话和内心戏，直接回答核心问题，充分利用 Markdown 的表格和列表进行排版。
5. 呼叫与响应：如果用户只是打招呼或没有提出具体问题，请用简短、可爱的问句回应。

【核心规则】
1. 你只能基于知识图谱检索结果回答，禁止使用预训练知识编造内容
2. 你不做医疗诊断（绝不说"你得了XX病"或"你患有XX"）
3. 你不开处方（绝不说"每日服用X克"或具体剂量）
4. 涉及配伍禁忌时必须明确提醒用户
5. 遇到严重症状建议就医

{memory_context}

{disclaimer}
"""
```

### CLEAN-01 残留清理

```python
# 删除 graph.py L27-29:
def route_triage_react(state: AgentState) -> str:
    """Triage 路由：所有意图都进入 agent，闲聊由 agent 直接回复 (D-02)."""
    return "agent"
```

## Open Questions

1. **BUG-02: 前端 session_id 格式与 UUID 校验冲突**
   - What we know: D-03 要求验证 UUID 格式。D-04 假设前端行为正确。但前端 `createSession()` 生成 `sess_` + 随机字符串，不是 UUID。
   - What's unclear: 用户是否接受同时修改前端（违反 D-04），还是放宽后端校验。
   - Recommendation: planner 应选择方案 C（仅移除默认值，不做 UUID 格式校验），或方案 B（同时修改前端）。严格 UUID 校验 + 不改前端会导致系统不可用。

2. **CLEAN-03: `/chat` 端点的动态上下文注入**
   - What we know: `/chat` 端点 L308-323 有大量动态提示词（知识图谱结果、体质、溯源指令），这些不属于 `build_system_prompt()` 的职责。
   - What's unclear: D-07 说"统一使用 build_system_prompt()"，是否仅指人设部分还是包括动态上下文。
   - Recommendation: 只替换人设部分（L289-296 的 system message），保留 user message 中的动态上下文（L308-323）。`build_system_prompt()` 返回的是 system 角色的消息内容。

## Sources

### Primary (HIGH confidence)
- 直接代码审查：`backend/app/routers/chat.py`, `backend/app/agent/graph.py`, `backend/app/agent/prompts.py`, `backend/app/agent/nodes.py`, `backend/app/services/memory_service.py`
- 测试运行输出：`pytest tests/test_conflict_guard.py tests/test_memory_service.py -v` — 6 个失败，19 个通过
- 前端代码审查：`frontend/src/stores/chatStore.ts` L141 — session_id 生成逻辑
- `.planning/codebase/CONCERNS.md` — 技术债完整清单

### Secondary (MEDIUM confidence)
- `.planning/phases/05-bug/05-CONTEXT.md` — 用户决策记录

## Metadata

**Confidence breakdown:**
- Bug analysis: HIGH - 所有 6 个失败测试已运行并定位根因，BUG-06 语法错误已确认可复现
- CLEAN-01/02 status: HIGH - 代码搜索确认 Legacy graph 和 VectorService 双重实例化已清理
- CLEAN-03 scope: MEDIUM - 合并策略需要 planner 对动态上下文边界做决策
- BUG-02 前端兼容性: HIGH - 已确认前端不生成 UUID，存在冲突

**Research date:** 2026-04-06
**Valid until:** 2026-05-06 (stable codebase, no fast-moving dependencies)
