# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

**本草·循证 (TCM-GraphRAG-System)** — 基于 GraphRAG 的中医药可解释性智能诊疗系统 v1.0。

通过双数据库架构（MySQL + Neo4j 知识图谱）消除 LLM 幻觉，提供有依据的中药推荐，内置"十八反/十九畏"配伍禁忌检测，集成用户记忆系统实现个性化回答。

## 常用命令

### 启动服务

```bash
# 启动 Neo4j（项目根目录）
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
python scripts/init_db_data.py       # 中药说明书数据 -> MySQL + Neo4j
python scripts/import_risk_data.py   # 配伍禁忌规则 -> Neo4j + MySQL
python scripts/embed_to_qdrant.py    # 向量索引构建
```

### 测试 & 调试

- 前端测试: `cd frontend && npm run test` (Vitest)
- 后端测试: `cd backend && pytest`
- FastAPI Swagger UI: `http://localhost:8000/docs`
- Neo4j 浏览器: `http://localhost:7474` (neo4j / tcm_password_123)

## 核心架构

### LangGraph Agent 流水线

```
用户提问 -> POST /api/chat/stream (SSE)
         -> LangGraph StateGraph 工作流：
            1. triage_node    — 意图分流（闲聊 / 追问 / 专业问药）
            2. extract_entities — LLM 结构化提取中医实体
            3. retrieve_from_neo4j — Cypher 模糊匹配查询知识图谱
         -> 风控雷达：detect_conflicts() 检测配伍禁忌
         -> Qwen LLM 流式生成回答（严格基于图谱检索结果）
         -> SSE 事件推送前端
```

### 技术栈

| 层级 | 技术 |
|------|------|
| **后端框架** | FastAPI 0.128.0 |
| **ORM** | Tortoise ORM 0.25.x |
| **LLM 框架** | LangChain 1.2.x + LangGraph 1.1.x |
| **图数据库** | Neo4j 5.15.0 (Docker) |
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
├── layout/        # 布局 (MainLayout.vue)
├── router/        # 路由配置
├── stores/        # Pinia 状态管理
│   ├── authStore.ts   # 认证 + 体质 + localStorage 持久化
│   └── chatStore.ts   # 会话 + 消息 + SSE 状态
└── views/         # 页面
    ├── Chat.vue       # AI 对话（核心）
    ├── Profile.vue    # 体质档案
    ├── Memories.vue   # 记忆管理
    └── ...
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

### 关键设计决策

- **GraphState** (`agent/state.py`): TypedDict 工作流状态
- **三分支路由** (`agent/graph.py`): triage 决定闲聊/追问/专业问药
- **风控注入**: 检测到 CONFLICTS_WITH 关系时，红色警告强制注入
- **SSE 状态管理**: 每条新消息清空 activeToolCalls/activeConflictWarnings
- **Pinia Setup Store**: Composition API 风格，localStorage 持久化

## 环境配置

后端需要 `backend/.env` 文件：

```env
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=root
DB_NAME=tcm_rag
SECRET_KEY=<JWT 密钥>
LLM_API_KEY=sk-<通义千问 API Key>
LLM_PROVIDER=qwen
```

Neo4j 连接配置在 `app/core/config.py` 中（默认 `neo4j://localhost:7687`）。

## 注意事项

- 后端依赖管理用 `uv` + `pyproject.toml`
- 前端状态管理用 Pinia（已替换原来的组件内 ref）
- 前端测试用 Vitest，运行 `npm run test`
- Tortoise ORM 使用 `await Tortoise.init()` 初始化，避免 `register_tortoise` 的竞态条件

<!-- GSD:workflow-start source:GSD defaults -->
## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:
- `/gsd:quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd:debug` for investigation and bug fixing
- `/gsd:execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->