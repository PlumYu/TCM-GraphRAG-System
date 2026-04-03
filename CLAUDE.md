# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

**本草·循证 (TCM-GraphRAG-System)** — 基于 GraphRAG 的中医药可解释性智能诊疗系统 v1.0。

通过三核驱动架构（MySQL + Neo4j 知识图谱 + Qdrant 向量库）消除 LLM 幻觉，提供有依据的中药推荐，内置"十八反/十九畏"配伍禁忌检测，集成 Mem0 用户记忆系统实现个性化回答。

## 常用命令

### 启动服务

```bash
# 启动 Neo4j + Qdrant（项目根目录）
docker-compose up -d

# 启动后端（backend 目录下）
cd backend
uv sync  # 或 pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000

# 启动前端（frontend 目录下）
cd frontend
npm install
npm run dev          # 开发服务器 http://localhost:5173
npm run build        # 生产构建
npm run test         # 运行测试
```

### 数据库初始化（首次或数据重建时执行）

```bash
cd backend
python scripts/init_db_data.py       # 中药数据 -> MySQL + Neo4j
python scripts/import_risk_data.py   # 配伍禁忌 -> Neo4j
python scripts/embed_to_qdrant.py    # 向量索引 -> Qdrant
```

### 测试 & 调试

- 前端测试: `cd frontend && npm run test` (Vitest)
- 后端测试: `cd backend && pytest`
- FastAPI Swagger UI: `http://localhost:8000/docs`
- Neo4j 浏览器: `http://localhost:7474` (neo4j / tcm_password_123)
- Qdrant Dashboard: `http://localhost:6333/dashboard`

## 核心架构

### 三库协同

| 数据库 | 存储内容 | 用途 |
|--------|----------|------|
| MySQL | 用户、中药字典、聊天历史 | 结构化业务数据 |
| Neo4j | Drug/Ingredient/Symptom 节点 + 关系 | 知识图谱结构化查询 |
| Qdrant | 中药/症状向量索引 | 语义相似度检索 |

### 混合检索流程

```
用户提问 -> Qdrant 向量检索 (语义匹配)
         -> Neo4j Cypher 查询 (结构化查询)
         -> RRF 融合排序
         -> 返回最终结果
```

### ReAct Agent 流水线

```
用户提问 -> triage_node (意图分流)
         -> extract_entities (实体提取)
         -> hybrid_retrieve (混合检索)
         -> detect_conflicts (配伍禁忌检测)
         -> LLM 生成回答
         -> SSE 事件推送前端
```

### 技术栈

| 层级 | 技术 |
|------|------|
| **后端框架** | FastAPI 0.128.0 |
| **ORM** | Tortoise ORM 0.25.x |
| **LLM 框架** | LangChain 1.2.x + LangGraph 1.1.x |
| **图数据库** | Neo4j 5.15.0 (Docker) |
| **向量数据库** | Qdrant (Docker) |
| **嵌入模型** | BAAI/bge-large-zh-v1.5 |
| **记忆系统** | Mem0 |
| **关系数据库** | MySQL 5.7+ |
| **前端框架** | Vue 3 + Vite |
| **状态管理** | Pinia 3.0.4 |
| **UI 组件库** | Element Plus 2.13.6 |
| **CSS 框架** | Tailwind CSS 4.2.2 |

### 前端架构

```
frontend/src/
├── api/           # API 封装 (chat.js, memory.js, user.js)
├── components/    # 组件 (MarkdownRenderer, ConflictWarningCard)
├── composables/   # 组合式函数 (useSSEStream.ts)
├── stores/        # Pinia 状态管理
│   ├── authStore.ts   # 认证 + 体质 + localStorage 持久化
│   └── chatStore.ts   # 会话 + 消息 + SSE 状态
└── views/         # 页面 (Chat, Profile, Memories, ...)
```

### SSE 事件类型

| 事件 | 含义 | 前端处理 |
|------|------|----------|
| `agent_start` | Agent 启动 | 记录 session_id |
| `tool_call` | 工具调用开始 | 显示 pending 状态 |
| `tool_result` | 工具调用完成 | 更新为 done |
| `content` | LLM 输出文本 | 逐字追加 |
| `conflict_warning` | 配伍禁忌警告 | 显示红色卡片 |
| `done` | 流式结束 | 关闭 loading |

## 环境配置

后端需要 `backend/.env` 文件：

```env
# 数据库
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=root
DB_NAME=tcm_rag

# Neo4j
NEO4J_URI=neo4j://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=tcm_password_123

# Qdrant
QDRANT_HOST=localhost
QDRANT_PORT=6333

# Embedding
EMBEDDING_MODEL=BAAI/bge-large-zh-v1.5
EMBEDDING_DEVICE=cuda

# LLM
LLM_PROVIDER=qwen
LLM_API_KEY=sk-xxx
SECRET_KEY=<JWT 密钥>
```

## 注意事项

- 后端依赖管理用 `uv` + `pyproject.toml`
- 前端状态管理用 Pinia（已替换原来的组件内 ref）
- 向量索引使用 Qdrant，嵌入模型使用 BGE 中文模型
- Tortoise ORM 使用 `await Tortoise.init()` 初始化
- Mem0 用于持久化用户记忆（体质、过敏、偏好）

<!-- GSD:workflow-start source:GSD defaults -->
## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:
- `/gsd:quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd:debug` for investigation and bug fixing
- `/gsd:execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->