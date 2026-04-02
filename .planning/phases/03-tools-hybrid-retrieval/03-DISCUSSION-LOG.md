# Phase 3: Tools + Hybrid Retrieval - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-02
**Phase:** 03-tools-hybrid-retrieval
**Areas discussed:** Tool 返回结构

---

## Tool 返回结构

### 工具函数返回类型

| Option | Description | Selected |
|--------|-------------|----------|
| Pydantic 模型 | 每个工具定义专属模型，字段明确，自动校验，文档友好 | ✓ |
| 普通 dict | 灵活但不类型安全，容易字段漂移 | |
| 统一泛型包装 | ToolResult[T] 包装类，所有工具返回同一结构 | |

**User's choice:** Pydantic 模型（推荐）

### neo4j_id 溯源字段

| Option | Description | Selected |
|--------|-------------|----------|
| 包含 neo4j_id | 返回结果中包含图谱节点 ID，便于溯源和后续查询 | ✓ |
| 不需要 neo4j_id | 只返回业务字段，不暴露内部节点 ID | |

**User's choice:** 包含 neo4j_id（推荐）

### 空结果处理

| Option | Description | Selected |
|--------|-------------|----------|
| 返回空集合/空模型 | 未找到时返回 [] 而非 None，Agent 无需处理 null | ✓ |
| 返回 None | 未找到时返回 None，Agent 需要检查是否为 None | |

**User's choice:** 返回空集合/空模型（推荐）

### 混合检索来源标注

| Option | Description | Selected |
|--------|-------------|----------|
| 标注来源和分数 | 结果标注来源（vector/graph/both）和原始分数，RRF 透明化 | ✓ |
| 不标注来源 | 只返回融合后的排序结果，不暴露来源信息 | |

**User's choice:** 标注来源和分数（推荐）

---

## Claude's Discretion

以下细节由 planner/researcher 决定：
- RRF 融合参数（k 值、各召回源数量）
- Tool 注册模式（LangChain @tool 装饰器 vs 手动 Tool 类）
- tools/ 目录组织方式
- 错误处理策略的具体实现

## Deferred Ideas

None — 讨论保持在 Phase 范围内。