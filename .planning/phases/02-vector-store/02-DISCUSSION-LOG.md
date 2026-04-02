# Phase 2: Vector Store - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-02
**Phase:** 02-vector-store
**Areas discussed:** Embedding 模型选型, Qdrant 数据架构, 数据导入策略, Benchmark 方案

---

## Embedding 模型选型

| Option | Description | Selected |
|--------|-------------|----------|
| bge-large-zh-v1.5 (本地) | 本地部署，1024 维，中文特化，免费无限调用。需 GPU 获得合理速度。 | ✓ |
| text-embedding-v3 (阿里云) | 阿里云 API，1024 维，最新中文优化。无需 GPU，按调用量付费。 | |
| 两个都跑 benchmark | 先 benchmark 再定。用同一批中医同义词对测试两个模型。 | |

**User's choice:** bge-large-zh-v1.5 (本地)
**Notes:** 用户有 NVIDIA GPU，可 GPU 加速 batch embedding。

---

## Qdrant 数据架构

| Option | Description | Selected |
|--------|-------------|----------|
| 单 collection + metadata 区分 | 所有节点在同一个 collection，用 payload 区分 node_type。 | |
| 多 collection 按类型分 | 每种节点类型一个 collection (drugs/ingredients/symptoms)。 | ✓ |
| Claude 决定 | 让 researcher 根据数据量和查询模式决定。 | |

**User's choice:** 多 collection 按类型分
**Notes:** 3 个 collection: tcm_drugs, tcm_ingredients, tcm_symptoms

---

## 数据导入策略

| Option | Description | Selected |
|--------|-------------|----------|
| 扩展现有脚本 | 在 init_db_data.py 基础上追加 Qdrant 写入。 | |
| 独立导入脚本 (推荐) | 创建独立的 embed_to_qdrant.py，从 Neo4j 读取 → embedding → Qdrant。 | ✓ |

**User's choice:** 独立导入脚本
**Notes:** 职责分离，可单独重跑。upsert by neo4j_id 保证幂等。

---

## Benchmark 方案

### 同义词数据来源

| Option | Description | Selected |
|--------|-------------|----------|
| 手动准备同义词对 | 从中医药典/学术文献中手工收集 50 对。 | |
| Neo4j 提取 + 人工审核 (推荐) | 从 Neo4j 提取节点名，LLM 生成候选同义词，用户审核。 | ✓ |
| Claude 全自动生成 | 全部让 Claude 生成，不审核。 | |

**User's choice:** Neo4j 提取 + 人工审核
**Notes:** 数据存为 tests/fixtures/tcm_synonyms.json

### 测试执行方式

| Option | Description | Selected |
|--------|-------------|----------|
| pytest 回归测试 (推荐) | 放在 tests/ 目录，每次跑测试套件时自动验证。 | ✓ |
| 独立 eval 脚本 | 放 evals/ 目录，手动执行。 | |

**User's choice:** pytest 回归测试
**Notes:** 模型变更时自动检测回归。

## Claude's Discretion

- Qdrant 距离度量选择
- embedding batch size 优化
- 同义词对具体内容
- docker-compose Qdrant 配置细节

## Deferred Ideas

None
