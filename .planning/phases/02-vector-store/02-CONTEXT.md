# Phase 2: Vector Store - Context

**Gathered:** 2026-04-02
**Status:** Ready for planning

<domain>
## Phase Boundary

在 TCM 知识图谱之上建立经过验证的语义搜索层。部署 Qdrant 向量库，将 Neo4j 的 Drug/Ingredient/Symptom 节点向量化并索引，使用 bge-large-zh-v1.5 本地模型生成 embedding，通过 50 对中医同义词 benchmark 验证召回率。本阶段不涉及混合检索（Phase 3）或 Agent 集成（Phase 4）。

</domain>

<decisions>
## Implementation Decisions

### Embedding 模型
- **D-01:** 使用 bge-large-zh-v1.5 本地部署（sentence-transformers），1024 维向量
- **D-02:** 用户有 NVIDIA GPU，使用 GPU 加速 batch embedding
- **D-03:** 不使用阿里云 text-embedding-v3 API — 选择本地模型避免网络依赖和 API 成本

### Qdrant 数据架构
- **D-04:** 按节点类型分 3 个 collection：tcm_drugs / tcm_ingredients / tcm_symptoms
- **D-05:** Payload schema 统一包含：name, neo4j_id, properties（具体字段按节点类型）
- **D-06:** 向量维度 1024（bge-large-zh-v1.5 输出维度），距离度量由 researcher 决定（cosine 推荐）

### 数据导入策略
- **D-07:** 创建独立的 embed_to_qdrant.py 脚本（不扩展现有 init_db_data.py）
- **D-08:** 数据流：Neo4j 读取节点 → bge-large-zh-v1.5 生成 embedding → Qdrant upsert
- **D-09:** 幂等性：通过 neo4j_id 做 upsert，重复运行不产生重复向量

### Benchmark 方案
- **D-10:** 50 个 TCM 同义词对从 Neo4j 现有节点中提取，LLM 辅助生成候选，用户审核确认
- **D-11:** 同义词数据存储为 tests/fixtures/tcm_synonyms.json
- **D-12:** Benchmark 作为 pytest 回归测试（不是独立 eval 脚本），模型变更时自动检测回归
- **D-13:** 通过阈值：cosine similarity > 0.75，40/50 对通过即为合格

### Claude's Discretion
以下细节由 planner/researcher 决定：
- Qdrant 距离度量选择（cosine vs dot product）
- embedding batch size 优化
- 同义词对的具体内容（从 Neo4j 提取后生成）
- docker-compose Qdrant 配置细节（端口、存储路径）

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project Context
- `.planning/PROJECT.md` — 项目愿景、约束、核心决策表
- `.planning/REQUIREMENTS.md` — RETR-01, RETR-02 详细需求定义
- `.planning/STATE.md` — 已标记风险：Embedding model benchmark 40/50 threshold

### Prior Phase
- `.planning/phases/01-foundation/01-CONTEXT.md` — Phase 1 决策（Settings class, pyproject.toml, Tortoise ORM）
- `backend/app/core/config.py` — Settings class，需扩展 Qdrant 配置字段

### Existing Code
- `docker-compose.yml` — 现有 Neo4j 容器配置，需追加 Qdrant 服务
- `backend/scripts/init_db_data.py` — 现有数据导入脚本（参考数据流，不修改）
- `backend/scripts/import_risk_data.py` — 配伍禁忌数据导入（参考 Neo4j 写入模式）
- `backend/app/services/graph_service.py` — Neo4j 查询模式（Drug/Ingredient/Symptom 节点和关系）

### Codebase Analysis
- `.planning/codebase/STACK.md` — 现有技术栈
- `.planning/codebase/CONVENTIONS.md` — 命名规范、async 模式

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `Settings` 类（config.py）：已有集中配置，扩展 QDRANT_HOST, QDRANT_PORT 字段
- `docker-compose.yml`：已有 Neo4j 服务定义，追加 Qdrant 服务
- `graph_service.py`：Neo4j Cypher 查询模式可复用于读取待 embedding 的节点

### Established Patterns
- pyproject.toml + uv 管理依赖（Phase 1 已建立）
- 结构化 logging（Phase 1 已建立）
- tests/ 目录 + conftest.py（Phase 1 已建立）

### Integration Points
- `docker-compose.yml`：追加 Qdrant 容器
- `backend/app/core/config.py`：追加 Qdrant 配置字段
- `backend/pyproject.toml`：追加 qdrant-client, sentence-transformers 依赖
- `backend/scripts/`：新增 embed_to_qdrant.py

</code_context>

<specifics>
## Specific Ideas

- 同义词对例子：人参/别直参、山药/薯蓣、黄芪/北芪、当归/秦归
- benchmark 数据格式：JSON array of [term1, term2] pairs
- 幂等导入：upsert by neo4j_id，collection 已存在则跳过创建

</specifics>

<deferred>
## Deferred Ideas

None — 讨论保持在 Phase 范围内。

</deferred>

---
*Phase: 02-vector-store*
*Context gathered: 2026-04-02*
