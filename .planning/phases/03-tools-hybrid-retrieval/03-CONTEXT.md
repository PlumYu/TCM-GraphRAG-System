# Phase 3: Tools + Hybrid Retrieval - Context

**Gathered:** 2026-04-02
**Status:** Ready for planning

<domain>
## Phase Boundary

定义 Agent 工具为稳定、可测试、独立的函数，并实现向量+图谱混合检索（RRF 融合排序）。本阶段不涉及 Agent 组装（Phase 4）、API 重构（Phase 5）或前端开发（Phase 6）。

工具层完成后，Agent 可以在 Phase 4 中调用这些工具实现 ReAct 推理循环。

</domain>

<decisions>
## Implementation Decisions

### Tool 返回结构
- **D-01:** 每个工具定义专属 Pydantic 模型（如 `DrugDetailResponse`, `ConflictCheckResponse`, `HybridSearchResponse`），字段明确，自动校验，文档友好
- **D-02:** 返回结构包含 `neo4j_id` 字段用于溯源，便于后续查询和结果追踪
- **D-03:** 未找到数据时返回空集合/空模型而非 None，Agent 无需处理 null 检查
- **D-04:** 混合检索结果标注来源（`vector`/`graph`/`both`）和原始分数，支持 RRF 排序透明化

### Claude's Discretion
以下细节由 planner/researcher 决定：
- RRF 融合参数（k 值、各召回源数量）
- Tool 注册模式（LangChain @tool 装饰器 vs 手动 Tool 类）
- tools/ 目录组织方式
- 错误处理策略的具体实现

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project Context
- `.planning/PROJECT.md` — 项目愿景、约束、核心决策表
- `.planning/REQUIREMENTS.md` — RETR-03, RETR-04, TOOL-01~06 详细需求定义

### Prior Phase Context
- `.planning/phases/02-vector-store/02-CONTEXT.md` — Phase 2 决策（VectorService, Qdrant, bge-large-zh-v1.5）
- `.planning/phases/01-foundation/01-CONTEXT.md` — Phase 1 决策（Settings, Tortoise ORM, LLMService）

### Existing Code
- `backend/app/services/graph_service.py` — 现有 Neo4j 查询方法（find_drugs_by_symptom, get_drug_details），可作为工具基础
- `backend/app/services/vector_service.py` — VectorService.search() 方法，混合检索的向量召回源
- `backend/app/core/config.py` — Settings class，工具可能需要的配置

### Requirements
- `TOOL-01`: `search_drug_by_name` — 按名称查询中药详情
- `TOOL-02`: `search_drugs_by_symptom` — 按症状查询推荐中药（含体质兼容过滤）
- `TOOL-03`: `check_drug_conflicts` — 检测配伍禁忌（返回冲突对 + 严重性 + 原因）
- `TOOL-04`: `get_constitution_profile` — 获取用户体质档案
- `TOOL-05`: `retrieve_hybrid` — 混合检索（向量 + 图谱）
- `TOOL-06`: 工具注册表（registry），统一收集所有 @tool 函数

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `TCMGraphService.find_drugs_by_symptom()` — 可包装为 TOOL-02
- `TCMGraphService.get_drug_details()` — 可包装为 TOOL-01
- `VectorService.search()` — 混合检索的向量召回源
- Settings class — 已有 NEO4J_*, QDRANT_* 配置

### Established Patterns
- Pydantic 模型用于请求/响应（Phase 1 已建立）
- 结构化 logging with extra={}（Phase 1 已建立）
- pytest + fixtures（Phase 1 已建立）

### Integration Points
- `backend/app/tools/` — 新建目录存放工具定义
- `backend/app/models/` — 新增工具响应模型
- `backend/app/services/hybrid_retrieval.py` — 新建混合检索服务

</code_context>

<specifics>
## Specific Ideas

- Pydantic 响应模型示例：
  ```python
  class DrugDetailResponse(BaseModel):
      neo4j_id: int
      name: str
      ingredients: list[str]
      symptoms: list[str]
      source: Literal["graph"] = "graph"
  ```
- 混合检索响应示例：
  ```python
  class HybridSearchResult(BaseModel):
      neo4j_id: int
      name: str
      source: Literal["vector", "graph", "both"]
      vector_score: float | None
      graph_score: float | None
      rrf_score: float
  ```
- 空结果处理：`search_drugs_by_symptom("不存在的症状")` 返回 `DrugsListResponse(drugs=[])`

</specifics>

<deferred>
## Deferred Ideas

None — 讨论保持在 Phase 范围内。

</deferred>

---
*Phase: 03-tools-hybrid-retrieval*
*Context gathered: 2026-04-02*