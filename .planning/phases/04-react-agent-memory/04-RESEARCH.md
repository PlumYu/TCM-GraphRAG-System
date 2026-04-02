---
phase: 04-react-agent-memory
researcher: claude
date: 2026-04-02
status: complete
---

# Phase 4 Research: ReAct Agent + Memory

## Executive Summary

Phase 4 将固定三分支流水线替换为 ReAct Agent，需要研究三个核心技术领域：LangGraph 自定义 StateGraph ReAct 模式、Mem0 自托管集成、State Guard 强制执行机制。

**关键技术决策已锁定**（来自 CONTEXT.md）：
- 自定义 StateGraph（而非 create_react_agent）
- Mem0 self-hosted + Qdrant backend
- State Guard 强制拦截（conflicts_checked: bool）
- 会话启动时注入记忆

---

## 1. LangGraph ReAct Pattern

### 1.1 Custom StateGraph Structure

自定义 ReAct 循环需要以下组件：

```python
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode
from typing import Annotated
from langgraph.graph.message import add_messages

class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    iterations: int
    max_iterations: int
    tool_call_history: list[dict]  # D-05: 重复检测
    conflicts_checked: bool  # D-03: State Guard
    is_chat: bool  # 从 triage_node 继承

# 节点定义
def agent_node(state: AgentState) -> dict:
    """LLM decides which tools to call"""
    response = llm.bind_tools(ALL_TOOLS).invoke(state["messages"])
    return {"messages": [response]}

def should_continue(state: AgentState) -> str:
    """Conditional routing: tools, guard, or END"""
    last_message = state["messages"][-1]

    # 无工具调用 → 检查 State Guard
    if not last_message.tool_calls:
        # D-03: 冲突守卫检查
        if contains_drug_names(state) and not state["conflicts_checked"]:
            return "conflict_guard"
        return END

    # D-04: max_steps 检查
    if state["iterations"] >= state["max_iterations"]:
        return END  # 优雅降级

    # D-05: 重复工具调用检测
    for tc in last_message.tool_calls:
        call_sig = {"name": tc["name"], "args": tc["args"]}
        if call_sig in state["tool_call_history"]:
            # 跳过重复调用，使用缓存结果
            continue
        return "tools"

    return END

# 构建 StateGraph
builder = StateGraph(AgentState)
builder.add_node("agent", agent_node)
builder.add_node("tools", ToolNode(ALL_TOOLS))
builder.add_node("conflict_guard", conflict_guard_node)

# 边定义
builder.add_edge(START, "agent")
builder.add_conditional_edges("agent", should_continue, {
    "tools": "tools",
    "conflict_guard": "conflict_guard",
    END: END
})
builder.add_edge("tools", "agent")  # 循环回来
builder.add_edge("conflict_guard", END)
```

### 1.2 Triage Integration (D-02)

保留 triage_node 作为前置分流：

```python
def build_tcm_agent_graph():
    builder = StateGraph(AgentState)

    # 前置分流节点
    builder.add_node("triage", triage_node)

    # ReAct 循环节点
    builder.add_node("agent", agent_node)
    builder.add_node("tools", ToolNode(ALL_TOOLS))
    builder.add_node("conflict_guard", conflict_guard_node)

    # 入口
    builder.add_edge(START, "triage")

    # triage 分流
    builder.add_conditional_edges("triage", route_triage, {
        "chat": END,  # 闲聊直接结束
        "react": "agent"  # 医疗意图进入 ReAct
    })

    # ReAct 循环
    builder.add_conditional_edges("agent", should_continue, {...})
    builder.add_edge("tools", "agent")

    return builder.compile()
```

### 1.3 State Guard Implementation (D-03)

```python
def conflict_guard_node(state: AgentState) -> dict:
    """强制执行配伍禁忌检查"""
    answer = state["messages"][-1].content

    # 检测回答中是否包含药物名称
    drug_names = extract_drug_names(answer)

    if drug_names and not state["conflicts_checked"]:
        # 强制调用 check_drug_conflicts
        return {
            "messages": [ToolMessage(
                content="请先调用 check_drug_conflicts 检查配伍禁忌",
                tool_call_id="guard_enforcement"
            )]
        }

    return state

def contains_drug_names(state: AgentState) -> bool:
    """检查回答中是否包含药物名称"""
    # 可以通过 NER 或关键词匹配实现
    last_message = state["messages"][-1]
    if hasattr(last_message, "content"):
        # 简单实现：检查 ALL_TOOLS 中药物相关关键词
        drug_keywords = ["人参", "黄芪", "当归", "附子", ...]
        return any(kw in last_message.content for kw in drug_keywords)
    return False
```

### 1.4 Loop Protection (D-04, D-05, D-06, D-07)

```python
def should_continue(state: AgentState) -> str:
    """综合循环保护逻辑"""
    last_message = state["messages"][-1]

    # 1. 无工具调用 → 结束或守卫
    if not last_message.tool_calls:
        if contains_drug_names(state) and not state["conflicts_checked"]:
            return "conflict_guard"
        return END

    # 2. max_steps 检查 (D-04)
    if state["iterations"] >= state["max_iterations"]:
        # D-07: 优雅降级 - 返回部分结果
        return END

    # 3. 重复工具调用检测 (D-05)
    new_calls = []
    for tc in last_message.tool_calls:
        call_sig = {"name": tc["name"], "args": str(tc["args"])}
        if call_sig not in state["tool_call_history"]:
            new_calls.append(tc)

    if not new_calls:
        return END  # 所有调用都是重复的

    # 4. D-06: graph→vector fallback 已在 retrieve_hybrid 工具内实现

    return "tools"

def agent_node(state: AgentState) -> dict:
    response = llm.bind_tools(ALL_TOOLS).invoke(state["messages"])

    # 更新迭代计数和历史
    return {
        "messages": [response],
        "iterations": state["iterations"] + 1,
        "tool_call_history": state["tool_call_history"] + [
            {"name": tc["name"], "args": str(tc["args"])}
            for tc in response.tool_calls
        ]
    }
```

---

## 2. Mem0 Self-Hosted Integration

### 2.1 Installation & Configuration

```bash
# 安装 mem0ai
uv add mem0ai

# 或 pip
pip install mem0ai
```

### 2.2 Mem0 with Qdrant Backend (D-08)

```python
from mem0 import Memory
from qdrant_client import QdrantClient

# Qdrant 客户端（复用 Phase 2 基础设施）
qdrant_client = QdrantClient(
    host=settings.QDRANT_HOST,
    port=settings.QDRANT_PORT,
)

# Mem0 配置
config = {
    "vector_store": {
        "provider": "qdrant",
        "config": {
            "collection_name": "tcm_memories",  # 新建 collection
            "host": settings.QDRANT_HOST,
            "port": settings.QDRANT_PORT,
        }
    },
    "llm": {
        "provider": "openai",
        "config": {
            "model": "qwen-plus",
            "api_key": settings.LLM_API_KEY,
            "base_url": settings.LLM_BASE_URL,
        }
    },
    "embedder": {
        "provider": "huggingface",
        "config": {
            "model": "BAAI/bge-large-zh-v1.5"  # 复用 Phase 2 模型
        }
    }
}

# 初始化 Mem0
memory = Memory.from_config(config)
```

### 2.3 Memory Operations (MEMO-01~06)

```python
class MemoryService:
    """Mem0 记忆服务封装"""

    def __init__(self):
        self.memory = Memory.from_config(config)

    async def add_memory(
        self,
        user_id: str,
        content: str,
        metadata: dict | None = None,
        expires_at: datetime | None = None,  # D-11: TTL
    ) -> str:
        """添加记忆 (MEMO-03)"""
        result = self.memory.add(
            content,
            user_id=user_id,
            metadata=metadata,
            expires_at=expires_at,
        )
        return result["id"]

    async def get_user_memories(self, user_id: str) -> dict:
        """获取用户所有记忆 (MEMO-02)"""
        memories = self.memory.get_all(user_id=user_id)

        # 按类型组织
        result = {
            "constitution": None,  # 体质档案
            "allergies": [],  # 过敏史
            "preferences": [],  # 用药偏好
            "history": [],  # 历史咨询
        }

        for m in memories:
            category = m.get("metadata", {}).get("category", "history")
            if category == "constitution":
                result["constitution"] = m["memory"]
            elif category in result:
                result[category].append(m["memory"])

        return result

    async def search_memories(
        self,
        user_id: str,
        query: str,
        limit: int = 5,
    ) -> list[dict]:
        """搜索相关记忆"""
        return self.memory.search(query, user_id=user_id, limit=limit)

    async def delete_memory(self, memory_id: str) -> bool:
        """删除记忆 (MEMO-05)"""
        self.memory.delete(memory_id)
        return True

    async def set_ttl(self, memory_id: str, expires_at: datetime):
        """设置记忆 TTL (MEMO-06)"""
        # 体质类永久保留，症状类 30 天过期
        self.memory.update(memory_id, expires_at=expires_at)
```

### 2.4 Memory Injection (D-09, MEMO-02)

```python
def build_system_prompt_with_memory(
    user_id: str,
    base_prompt: str,
    memory_service: MemoryService,
) -> str:
    """会话启动时注入记忆到 system prompt"""

    memories = await memory_service.get_user_memories(user_id)

    memory_context = ""

    if memories["constitution"]:
        memory_context += f"\n用户体质：{memories['constitution']}"

    if memories["allergies"]:
        memory_context += f"\n过敏史：{', '.join(memories['allergies'])}"

    if memories["preferences"]:
        memory_context += f"\n用药偏好：{', '.join(memories['preferences'])}"

    # D-13: 医疗免责声明
    disclaimer = """
【医疗免责声明】
本系统提供中医药信息参考，不构成医疗诊断或处方建议。
如有健康问题，请咨询专业中医师。
"""

    return f"{base_prompt}\n{memory_context}\n{disclaimer}"
```

### 2.5 Memory Save After Session (MEMO-03)

```python
from fastapi import BackgroundTasks

async def save_conversation_memory(
    user_id: str,
    conversation_summary: str,
    entities: list[str],
    memory_service: MemoryService,
):
    """对话结束后异步保存记忆"""

    # 保存历史咨询
    await memory_service.add_memory(
        user_id=user_id,
        content=conversation_summary,
        metadata={"category": "history", "entities": entities},
        expires_at=datetime.now() + timedelta(days=30),  # D-11: 30天过期
    )

# 在 chat router 中使用
@router.post("/chat/stream")
async def chat_stream(
    request: ChatRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
):
    # ... 对话处理 ...

    # 异步保存记忆
    background_tasks.add_task(
        save_conversation_memory,
        user_id=current_user.id,
        conversation_summary=summary,
        entities=entities,
        memory_service=memory_service,
    )
```

---

## 3. Settings Extension

需要扩展 Settings 类以支持 Mem0 和 Agent 配置：

```python
# backend/app/core/config.py 新增字段

class Settings(BaseSettings):
    # ... 现有字段 ...

    # Mem0 Configuration
    MEM0_COLLECTION: str = "tcm_memories"
    MEM0_EMBEDDING_MODEL: str = "BAAI/bge-large-zh-v1.5"

    # Agent Configuration (D-04)
    AGENT_MAX_STEPS: int = 5
    AGENT_DEFAULT_PROVIDER: str = "qwen"
```

---

## 4. File Structure Changes

```
backend/app/
├── agent/
│   ├── graph.py          # 重构：ReAct StateGraph
│   ├── state.py          # 新增：AgentState TypedDict
│   ├── nodes.py          # 修改：保留 triage_node，新增 agent_node, conflict_guard
│   └── prompts.py        # 新增：system prompt 模板
├── services/
│   ├── memory_service.py # 新增：Mem0 封装
│   └── llm.py            # 复用：LLMService
├── routers/
│   └── chat.py           # 修改：记忆注入和保存
└── core/
    └── config.py         # 修改：新增 MEM0_* 和 AGENT_* 配置
```

---

## 5. Validation Architecture

### 5.1 Test Categories

| Category | What to Test | How to Verify |
|----------|-------------|---------------|
| ReAct Loop | 多实体查询正确调用工具 | Integration test with mock tools |
| State Guard | 未检查冲突时阻止回答 | Unit test: bypass tool → check state |
| Memory Injection | 会话启动时记忆注入 | Unit test: mock MemoryService |
| Loop Protection | max_steps 后优雅降级 | Integration test with forced iterations |
| Memory CRUD | 增删查记忆 | Unit tests for MemoryService |

### 5.2 Acceptance Criteria Mapping

| Requirement | Test Type | Verification Method |
|-------------|-----------|---------------------|
| AGNT-01 | Integration | "人参和附子能一起用吗?" → tool calls logged |
| AGNT-02 | Unit | Bypass check_drug_conflicts → assert guard blocks |
| AGNT-03 | Integration | Empty graph result → vector fallback triggered |
| AGNT-04 | Integration | max_steps reached → partial result returned |
| MEMO-02 | Unit | Mock user with memories → assert injection in prompt |
| MEMO-03 | Unit | BackgroundTask called after chat |
| MEMO-05 | Integration | API DELETE /memories/{id} → memory deleted |
| SAFE-02 | Unit | Session start → disclaimer in system prompt |

---

## 6. Risk Assessment

### 6.1 Blockers

| Blocker | Severity | Mitigation |
|---------|----------|------------|
| Mem0 AsyncMemoryClient API 变更 | Medium | 安装后验证 API，必要时使用同步包装 |
| State Guard 误判药物名称 | Medium | 使用药物实体列表而非简单关键词 |
| 记忆注入增加 token 消耗 | Low | 限制注入内容长度，仅包含关键信息 |

### 6.2 Dependencies

- **mem0ai** - 需要安装和配置
- **Phase 3 ALL_TOOLS** - 已完成
- **Phase 2 Qdrant** - 已完成，可复用

---

## 7. Recommended Plan Structure

### Wave 1: Core Agent
- **Plan 01**: AgentState + ReAct StateGraph
- **Plan 02**: State Guard + conflict_guard_node

### Wave 2: Memory
- **Plan 03**: MemoryService + Settings extension
- **Plan 04**: Memory injection and save in chat router

### Wave 3: Integration & Safety
- **Plan 05**: Triage integration + system prompt template
- **Plan 06**: Tests for ReAct loop, guard, and memory

---

## Sources

- [LangGraph Tool Calling Guide](https://langchain-ai.github.io/langgraph/how-tos/tool-calling/)
- [LangGraph ReAct Tutorial](https://langchain-ai.github.io/langgraph/tutorials/react/)
- [LangGraph Introduction](https://langchain-ai.github.io/langgraph/tutorials/introduction/)
- [DataCamp 2025 Guide](https://www.datacamp.com/tutorial/build-custom-agent-langgraph)
- [LangGraph StateGraph API Reference](https://langchain-ai.github.io/langgraph/reference/graphs/)

---
*Research completed: 2026-04-02*