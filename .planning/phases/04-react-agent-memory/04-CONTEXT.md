# Phase 4: ReAct Agent + Memory - Context

**Gathered:** 2026-04-02
**Status:** Ready for planning

<domain>
## Phase Boundary

将固定三分支 LangGraph 流水线替换为 ReAct Agent，自主选择工具调用，通过 State Guard 强制执行配伍禁忌检测，并集成 Mem0 跨会话记忆系统。本阶段不涉及 API 重构（Phase 5）或前端开发（Phase 6）。

工具层已在 Phase 3 完成，本阶段负责 Agent 组装和记忆集成。

</domain>

<decisions>
## Implementation Decisions

### Agent 架构
- **D-01:** 自定义 StateGraph（而非 `create_react_agent`），精细控制节点流转和状态守卫
- **D-02:** 保留 triage_node 作为前置分流节点，闲聊意图直接 END，医疗意图进入 ReAct 循环
- **D-03:** State Guard 强制拦截：药物回答必须经过 `check_drug_conflicts` 工具，AgentState 新增 `conflicts_checked: bool` 字段，未检查时无法到达 END

### 循环防护
- **D-04:** max_steps 可配置（Settings 或请求参数），默认值 5
- **D-05:** 重复工具调用检测粒度：工具名 + 参数（精确匹配），相同调用跳过并返回缓存结果
- **D-06:** 自纠错机制：graph 检索返回空时自动触发 vector 检索（已在 `retrieve_hybrid` 工具内实现）
- **D-07:** 达到 max_steps 时优雅降级返回已收集的部分结果，而非空回答

### Mem0 记忆系统
- **D-08:** Mem0 self-hosted + Qdrant backend（复用 Phase 2 Qdrant 容器，新增 memories collection）
- **D-09:** 记忆注入时机：会话启动时注入 system prompt，后续对话无需重复加载
- **D-10:** 记忆存储内容：体质档案、过敏史、用药偏好、历史咨询记录
- **D-11:** 记忆 TTL 策略：体质类永久保留，症状类临时记忆 30 天过期（MEMO-06）
- **D-12:** 记忆保存时机：对话结束后异步保存（FastAPI BackgroundTask）

### 安全机制
- **D-13:** 医疗免责声明会话启动时注入 system prompt（SAFE-02）
- **D-14:** 禁止诊断和处方（SAFE-03），通过 system prompt 强制约束："不做诊断、不给剂量"
- **D-15:** 冲突严重性分级：CRITICAL（禁忌）/ WARNING（慎用）/ INFO（注意），对应不同 UI 渲染（Phase 6）

### Claude's Discretion
以下细节由 planner/researcher 决定：
- StateGraph 具体节点设计（react_loop、conflict_guard、answer_node 等）
- AgentState TypedDict 字段定义
- Mem0 AsyncMemoryClient API 调用方式（需 PyPI 文档验证）
- max_steps 配置字段命名（AGENT_MAX_STEPS 或请求参数）
- 冲突检测触发条件（回答包含药物名称时强制检测）

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project Context
- `.planning/PROJECT.md` — 项目愿景、约束、核心决策表
- `.planning/REQUIREMENTS.md` — AGNT-01~04, MEMO-01~06, SAFE-01~03 详细需求定义
- `.planning/STATE.md` — 已标记风险：Mem0 AsyncMemoryClient API shape 需 PyPI 验证

### Prior Phase Context
- `.planning/phases/03-tools-hybrid-retrieval/03-CONTEXT.md` — Phase 3 决策（ALL_TOOLS registry, RRF, response models）
- `.planning/phases/02-vector-store/02-CONTEXT.md` — Phase 2 决策（Qdrant, bge-large-zh-v1.5, collections）
- `.planning/phases/01-foundation/01-CONTEXT.md` — Phase 1 决策（Settings, Tortoise ORM, LLMService）

### Existing Code
- `backend/app/agent/graph.py` — 现有 StateGraph 流水线（triage → extract_entities → retrieve_from_neo4j → END）
- `backend/app/agent/state.py` — 现有 GraphState TypedDict
- `backend/app/agent/nodes.py` — 现有节点实现（triage_node, extract_entities, retrieve_from_neo4j）
- `backend/app/tools/__init__.py` — ALL_TOOLS registry，注释已标注 Phase 4 用法
- `backend/app/services/llm.py` — LLMService singleton
- `backend/app/core/config.py` — Settings class，需扩展 Mem0 配置

### Tool Definitions (Phase 3)
- `backend/app/tools/drug_tools.py` — search_drug_by_name, search_drugs_by_symptom, check_drug_conflicts
- `backend/app/tools/user_tools.py` — get_constitution_profile
- `backend/app/tools/retrieval_tools.py` — retrieve_hybrid
- `backend/app/tools/responses.py` — 所有响应模型

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `triage_node`（nodes.py）— 可保留作为前置分流节点
- `ALL_TOOLS`（tools/__init__.py）— 5 个工具已就绪，直接绑定 Agent
- `LLMService`（services/llm.py）— 已有 ChatOpenAI singleton
- `Settings` class — 已有 QDRANT_* 配置，扩展 MEM0_* 字段
- `Qdrant container`（docker-compose.yml）— 复用作为 Mem0 backend

### Established Patterns
- StateGraph + TypedDict（现有 agent/graph.py, state.py）
- Pydantic BaseModel for structured output（nodes.py TriageDecision, TCMEntities）
- 结构化 logging（Phase 1 已建立）
- pytest + fixtures（Phase 1 已建立）

### Integration Points
- `backend/app/agent/` — Agent 重构主战场
- `backend/app/services/memory_service.py` — 新建 Mem0 服务
- `backend/app/core/config.py` — 扩展 Mem0 配置字段
- `backend/app/routers/chat.py` — 记忆注入和保存的入口
- `docker-compose.yml` — Mem0 服务配置（如需要）

### State Guard Implementation Pattern
```python
# AgentState 新增字段
class AgentState(TypedDict):
    ...
    conflicts_checked: bool  # D-03: State Guard
    tool_call_history: list[dict]  # D-05: 重复检测

# State Guard 节点
def conflict_guard(state: AgentState) -> dict:
    # 检查回答是否包含药物名称
    if contains_drug_names(state["answer"]) and not state["conflicts_checked"]:
        return {"answer": "请先调用 check_drug_conflicts 工具检查配伍禁忌"}
    return state
```

</code_context>

<specifics>
## Specific Ideas

- Agent 循环结构：
  ```
  triage_node → [闲聊END | ReAct循环 → conflict_guard → END]
  ```
- 记忆注入示例：
  ```python
  # 会话启动时
  memories = await memory_service.get_user_memories(user_id)
  system_prompt = f"用户体质：{memories.constitution}\n过敏史：{memories.allergies}\n..."
  ```
- 免责声明模板：
  ```
  本系统提供中医药信息参考，不构成医疗诊断或处方建议。
  如有健康问题，请咨询专业中医师。
  ```

</specifics>

<deferred>
## Deferred Ideas

None — 讨论保持在 Phase 范围内。

</deferred>

---
*Phase: 04-react-agent-memory*
*Context gathered: 2026-04-02*