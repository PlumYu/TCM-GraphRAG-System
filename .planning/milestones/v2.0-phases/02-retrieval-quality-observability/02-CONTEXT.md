# Phase 2: Retrieval Quality & Observability - Context

**Gathered:** 2026-04-04
**Status:** Ready for planning

<domain>
## Phase Boundary

RRF 融合后增加 cross-encoder 重排序提升检索精度，为所有检索操作添加可观测性指标（延迟、token、精度/召回），建立 RAG 评估管线验证系统质量，扩展知识图谱支持「症状→证型→治法→方剂→药材」推理路径和经典方剂推荐。

</domain>

<decisions>
## Implementation Decisions

### Cross-encoder 重排序 (STAB-03)
- **D-01:** 使用 `BAAI/bge-reranker-v2-m3` 模型，与现有 bge-large-zh-v1.5 同系列，中文优化。
- **D-02:** 本地 GPU 部署，与嵌入模型共享 GPU。模型约 1.1GB，总显存占用约 1.7GB（嵌入 621MB + reranker 1.1GB）。
- **D-03:** 重排序插入点在 RRF 融合之后：取 RRF top-20 候选，用 cross-encoder 对 query-passage 对打分，重排后返回 top-5。
- **D-04:** `HybridSearchResult` 需新增 `text`/`content` 字段，携带原始文本片段供 cross-encoder 输入。当前结构只有 neo4j_id/name/分数，缺少文本。
- **D-05:** Reranker 作为可选依赖注入到 `HybridRetrievalService`，缓存命中时跳过 reranking（缓存的是 reranked 后的结果）。

### 知识图谱扩展 (GRPH-01/GRPH-02)
- **D-06:** 完整扩展图谱，新增 4 种节点类型：`SyndromeType`（证型）、`TreatmentMethod`（治法）、`Formula`（方剂）、`Constitution`（体质）。
- **D-07:** 新增关系类型：`INDICATES`（Symptom→SyndromeType）、`APPLIES`（SyndromeType→TreatmentMethod）、`PRESCRIBES`（TreatmentMethod→Formula）、`COMPOSED_OF`（Formula→Drug）、`CONTRAINDICATED_FOR`（Drug→Constitution）。
- **D-08:** 数据来源为预制结构化数据集（JSON/CSV），通过导入脚本加载到 Neo4j。需要准备证型、治法、方剂、体质的数据文件。
- **D-09:** 推理路径使用固定 5 跳链式 Cypher 查询：`Symptom -[:INDICATES]-> SyndromeType -[:APPLIES]-> TreatmentMethod -[:PRESCRIBES]-> Formula -[:COMPOSED_OF]-> Drug`。确定性强，性能可控。
- **D-10:** `graph_service.py` 新增 `get_reasoning_path(symptom)` 和 `find_formulas_by_symptoms(symptoms, constitution)` 方法。
- **D-11:** 体质过滤从占位符变为真实实现：查询 `CONTRAINDICATED_FOR` 关系，排除与用户体质冲突的药物/方剂。

### 检索可观测性 (STAB-05)
- **D-12:** 使用结构化日志采集所有指标，复用现有 `pythonjsonlogger` 基础设施，零额外依赖。
- **D-13:** 延迟分解：用 `time.perf_counter()` 测量每个检索步骤耗时（向量检索、图谱检索、RRF 融合、reranking），通过 `extra={"latency_ms": {...}}` 输出。
- **D-14:** Token 用量：通过 LangChain `AIMessage.usage_metadata` 字段获取，在 `agent_node` 中记录 `input_tokens`、`output_tokens`。无额外依赖。
- **D-15:** 指标存储在日志文件中（JSON 格式），可用 jq/grep 分析或后续导入 ELK。不引入 Prometheus/Grafana。
- **D-16:** 在 `AgentState` 中新增 `metrics: dict` 字段，累积每轮检索的延迟和 token 数据，最终通过 SSE `done` 事件返回给前端。

### RAG 评估管线 (EVAL-01)
- **D-17:** 使用 Ragas 框架评估，支持 faithfulness、context_precision、answer_relevancy 三个核心指标。
- **D-18:** Golden-set 数据集：手工标注 30-50 个问答对，覆盖主要场景（药物查询、症状检索、配伍检查、方剂推荐）。存放在 `evals/golden_set.json`。
- **D-19:** 评估脚本放在 `evals/` 目录下，手动执行 `python -m evals.run`。符合 CLAUDE.md 中"评估脚本和生产代码严格分离"的规定。
- **D-20:** 评估结果输出为 JSON 报告 + 终端表格摘要，存放在 `evals/reports/` 目录。

### Claude's Discretion
- Reranker 模型的精确加载配置（batch_size、max_length、FP16 等）
- 图谱数据集的具体条目数量和内容选择
- Cypher 路径查询的 LIMIT 和性能优化细节
- 日志指标的具体字段命名和分组方式
- Ragas 评估脚本的具体参数配置
- Golden-set 数据集中各场景的比例分配
- 推理路径在前端的展示方式（可以是文字链、可以是图谱可视化）

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Architecture and Patterns
- `.planning/codebase/ARCHITECTURE.md` — 层级架构、数据流、服务单例模式
- `.planning/codebase/CONVENTIONS.md` — 命名、错误处理、日志、模块设计模式
- `.planning/codebase/CONCERNS.md` — 已知 bug、技术债务、安全问题、性能瓶颈

### Phase 1 Decisions (Prerequisites)
- `.planning/phases/01-stability-architecture-hardening/01-CONTEXT.md` — DI 重构（D-01~D-03）、缓存策略（D-04~D-06）、来源引用（D-07~D-09）、重试逻辑（D-10~D-13）

### Research Findings
- `.planning/research/STACK.md` — Redis、缓存栈推荐
- `.planning/research/PITFALLS.md` — 单例 DI 陷阱、RRF bug 影响
- `.planning/research/ARCHITECTURE.md` — 组件边界和构建顺序

### Project Context
- `.planning/PROJECT.md` — 核心价值、约束条件、关键决策
- `.planning/REQUIREMENTS.md` — STAB-03, STAB-05, EVAL-01, GRPH-01, GRPH-02 需求定义

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `backend/app/services/rrf.py` — RRF 纯函数，重排序应在其调用方（`hybrid_retrieval.py`）的 Step 4 之后插入
- `backend/app/services/vector_service.py` — VectorService 已有 FP16 GPU 模型加载模式，reranker 可复用相同模式
- `backend/app/services/graph_service.py` — 4 个现有 Cypher 查询方法，扩展新增推理路径查询
- `backend/app/core/config.py` — Settings 类，需新增 reranker 模型配置字段
- `backend/app/tools/registry.py` — 服务注册表，reranker 服务需注册
- `backend/tests/fixtures/tcm_synonyms.json` — 50 个中药同义词对，可作为评估数据集的基础参考
- `backend/app/api/sse_events.py` — SSEEventType 枚举，已有 SOURCES 事件，可扩展 metrics 事件

### Established Patterns
- 构造函数注入（Phase 1 建立）：`HybridRetrievalService(vector_service, graph_service, cache_service)`，reranker 以相同模式注入
- 结构化日志 `extra={}` 字典（所有服务已遵循），可观测性指标复用此模式
- Tenacity 重试装饰器（Phase 1 建立），reranker 调用可复用
- Pydantic 工具响应模型（`responses.py`），新增方剂/推理路径响应模型
- `evals/` 目录分离原则（CLAUDE.md 规定），评估代码放此目录

### Integration Points
- `backend/app/services/hybrid_retrieval.py` — reranker 注入点，Step 4 排序后插入 reranking
- `backend/app/agent/nodes.py:agent_node` — token 用量记录点，AIMessage.usage_metadata
- `backend/app/agent/state.py` — AgentState 新增 metrics 字段
- `backend/app/main.py:lifespan` — reranker 服务初始化
- `backend/app/deps.py` — 新增 get_reranker_service DI helper
- `backend/app/tools/drug_tools.py:search_drugs_by_symptom` — 体质过滤从占位符改为真实 CONTRAINDICATED_FOR 查询
- `backend/scripts/` — 新增图谱数据导入脚本（证型、治法、方剂、体质）
- `docker-compose.yml` — 无需新增容器

</code_context>

<specifics>
## Specific Ideas

No specific requirements — open to standard approaches.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 02-retrieval-quality-observability*
*Context gathered: 2026-04-04*
