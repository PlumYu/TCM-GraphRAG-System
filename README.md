# 本草·循证 (TCM-GraphRAG-System)

> **基于 GraphRAG 的中医药可解释性智能诊疗系统 v1.0**

![Python](https://img.shields.io/badge/Python-3.11%2B-blue) ![FastAPI](https://img.shields.io/badge/Backend-FastAPI-green) ![Vue3](https://img.shields.io/badge/Frontend-Vue3-4FC08D) ![Neo4j](https://img.shields.io/badge/GraphDB-Neo4j-orange) ![Qdrant](https://img.shields.io/badge/VectorDB-Qdrant-red) ![LLM](https://img.shields.io/badge/AI-Qwen-purple)

## 项目简介

通用大模型在中医药领域存在严重的"幻觉"问题，且缺乏严谨的医学依据。本项目利用权威中成药数据构建 **三核驱动底座（MySQL + Neo4j 知识图谱 + Qdrant 向量库）**，结合 **LangGraph ReAct Agent + 混合检索** 技术，打造一个可解释、有依据、安全的中医药智能助手。

### 核心功能

| 功能 | 描述 |
|------|------|
| **向量+图谱混合检索** | Qdrant 语义检索 + Neo4j 结构查询，RRF 融合排序 |
| **智能风控雷达** | 内置"十八反/十九畏"配伍禁忌检测，实时安全警告 |
| **ReAct Agent** | 自主调用工具链（查药、查禁忌、查体质、混合检索），多步推理 |
| **用户记忆系统** | Mem0 持久化记忆，记住用户体质、过敏史、偏好 |
| **SSE 流式输出** | 实时显示推理过程、工具调用状态、配伍禁忌警告 |
| **会话管理** | 多会话支持，会话重命名、删除，历史消息加载 |
| **体质测评** | 极速版（9题）/ 专业版（60题）中医体质辨识 |
| **知识图谱可视化** | ECharts 力导向图展示药物-成分-症状关系 |

---

## 技术栈

### 后端

| 技术 | 版本 | 用途 |
|------|------|------|
| FastAPI | >= 0.119 | 异步 Web 框架 |
| Tortoise ORM | >= 0.25.4 | 异步 ORM（MySQL） |
| LangChain | >= 1.2.13 | LLM 编排框架 |
| LangGraph | >= 1.1.3 | ReAct Agent 工作流 |
| Neo4j | 5.15.0 | 知识图谱存储 |
| Qdrant | v1.17.1 | 向量数据库（语义检索） |
| MySQL | 5.7+ | 关系数据存储 |
| Mem0 | >= 0.1.0 | 用户记忆系统 |
| 通义千问 | qwen-plus | LLM 提供商（支持切换 GLM/DeepSeek） |
| BGE | bge-large-zh-v1.5 | 中文嵌入模型（1024 维） |

### 前端

| 技术 | 版本 | 用途 |
|------|------|------|
| Vue 3 | >= 3.5 | 前端框架（Composition API） |
| Vite | 7.x（Rolldown） | 构建工具 |
| Pinia | >= 3.0.4 | 状态管理 |
| Element Plus | >= 2.13.6 | UI 组件库 |
| Tailwind CSS | >= 4.2.2 | 原子化 CSS 框架 |
| ECharts | >= 6.0.0 | 知识图谱可视化 |
| Vitest | >= 4.1 | 单元测试框架 |

---

## 快速启动

### 1. 环境要求

- Docker（运行 MySQL + Neo4j + Qdrant 容器）
- Python 3.11+
- Node.js 18+
- CUDA（可选，GPU 加速嵌入模型）

### 2. 配置环境变量

在 `backend/` 目录创建 `.env` 文件：

```env
# MySQL
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=root
DB_NAME=tcm_rag

# 安全
SECRET_KEY=your-secret-key

# Neo4j
NEO4J_URI=neo4j://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=tcm_password_123

# Qdrant
QDRANT_HOST=localhost
QDRANT_PORT=6333

# 嵌入模型
EMBEDDING_MODEL=BAAI/bge-large-zh-v1.5
EMBEDDING_DEVICE=cuda

# LLM（支持 qwen / glm / deepseek）
LLM_PROVIDER=qwen
LLM_API_KEY=sk-xxx
```

### 3. 启动服务

```bash
# 1. 启动数据库容器（MySQL + Neo4j + Qdrant）
docker-compose up -d

# 2. 安装后端依赖并初始化数据（首次运行）
cd backend
uv sync
python scripts/init_db_data.py       # 中药数据 -> MySQL + Neo4j
python scripts/import_risk_data.py   # 配伍禁忌规则 -> Neo4j
python scripts/embed_to_qdrant.py    # 向量索引 -> Qdrant

# 3. 启动后端
python -m uvicorn app.main:app --reload --port 8000

# 4. 启动前端（新终端）
cd frontend
npm install
npm run dev
```

访问 http://localhost:5173 开始使用。

---

## 项目结构

```
TCM-GraphRAG-System/
├── backend/                        # FastAPI 后端
│   ├── app/
│   │   ├── main.py                 # 应用入口（Lifespan 管理）
│   │   ├── agent/                  # LangGraph Agent 流水线
│   │   │   ├── graph.py            # StateGraph 定义（Legacy + ReAct）
│   │   │   ├── nodes.py            # 节点实现（triage/agent/conflict_guard）
│   │   │   ├── state.py            # GraphState / AgentState 定义
│   │   │   └── prompts.py          # 系统提示词模板
│   │   ├── api/                    # SSE 事件系统
│   │   │   ├── sse_events.py       # 事件类型枚举 + 序列化
│   │   │   └── sse_models.py       # 事件 Pydantic 模型
│   │   ├── core/                   # 基础设施
│   │   │   ├── config.py           # 配置项（Settings + Tortoise ORM）
│   │   │   ├── security.py         # JWT 认证 + bcrypt 密码
│   │   │   └── logging.py          # 结构化日志配置
│   │   ├── models/                 # Tortoise ORM 数据模型
│   │   │   ├── user.py             # User（含 constitutions JSON 字段）
│   │   │   ├── drug.py             # Drug（中药字典）
│   │   │   ├── history.py          # ChatHistory（聊天记录）
│   │   │   └── mixins.py           # TimestampMixin / SoftDeleteMixin
│   │   ├── routers/                # API 路由
│   │   │   ├── auth.py             # POST /api/auth/login, /register
│   │   │   ├── chat.py             # POST /api/chat/stream (SSE)
│   │   │   ├── drugs.py            # GET /api/drugs/search
│   │   │   ├── graph.py            # GET /api/graph/visualize
│   │   │   ├── user.py             # POST /api/user/constitution-test
│   │   │   └── memory.py           # GET/POST/DELETE /api/memories
│   │   ├── services/               # 业务逻辑层
│   │   │   ├── llm.py              # LLM 多供应商封装（Qwen/GLM/DeepSeek）
│   │   │   ├── graph_service.py    # Neo4j 图谱查询服务
│   │   │   ├── vector_service.py   # Qdrant 向量检索服务
│   │   │   ├── hybrid_retrieval.py # 混合检索（向量+图谱+RRF）
│   │   │   ├── memory_service.py   # Mem0 用户记忆服务
│   │   │   └── rrf.py              # RRF 融合排序算法
│   │   ├── tools/                  # Agent 工具集
│   │   │   ├── drug_tools.py       # search_drug_by_name / search_drugs_by_symptom / check_drug_conflicts
│   │   │   ├── retrieval_tools.py  # retrieve_hybrid（混合检索工具）
│   │   │   ├── user_tools.py       # get_constitution_profile（体质查询）
│   │   │   └── responses.py        # 工具响应 Pydantic 模型
│   │   ├── schemas/                # 请求/响应 Pydantic 模型
│   │   └── deps.py                 # FastAPI 依赖注入（get_current_user）
│   ├── scripts/                    # 初始化脚本
│   │   ├── init_db_data.py         # CSV -> MySQL + Neo4j
│   │   ├── import_risk_data.py     # 配伍禁忌规则 -> Neo4j
│   │   ├── embed_to_qdrant.py      # Neo4j -> Qdrant 向量索引
│   │   └── inspect_data.py         # 数据检查工具
│   ├── tests/                      # pytest 测试套件
│   └── pyproject.toml              # 依赖配置（uv 管理）
│
├── frontend/                       # Vue 3 前端
│   ├── src/
│   │   ├── main.js                 # 应用入口
│   │   ├── App.vue                 # 根组件
│   │   ├── api/                    # API 封装层
│   │   │   ├── chat.js             # 对话 API
│   │   │   ├── user.js             # 用户/认证 API
│   │   │   ├── memory.js           # 记忆 API
│   │   │   └── graph.js            # 知识图谱 API
│   │   ├── composables/            # 组合式函数
│   │   │   └── useSSEStream.ts     # SSE 事件流解析
│   │   ├── stores/                 # Pinia 状态管理
│   │   │   ├── authStore.ts        # 认证状态 + 体质 + localStorage 持久化
│   │   │   └── chatStore.ts        # 会话/消息/SSE 状态
│   │   ├── components/             # 通用组件
│   │   │   ├── MarkdownRenderer.vue    # Markdown 渲染（highlight.js）
│   │   │   ├── ConflictWarningCard.vue # 配伍禁忌警告卡片
│   │   │   ├── Button.vue          # 按钮组件
│   │   │   └── Input.vue           # 输入框组件
│   │   ├── views/                  # 页面视图
│   │   │   ├── Chat.vue            # AI 对话（SSE 流式 + 工具展示）
│   │   │   ├── Home.vue            # 首页仪表盘
│   │   │   ├── Login.vue           # 登录
│   │   │   ├── Register.vue        # 注册
│   │   │   ├── ConstitutionTest.vue# 体质测评（极速/专业）
│   │   │   ├── Profile.vue         # 体质档案
│   │   │   ├── Memories.vue        # 记忆管理
│   │   │   └── Graph.vue           # 知识图谱可视化
│   │   ├── layout/                 # 布局组件
│   │   │   └── MainLayout.vue      # 侧边栏 + 内容区
│   │   ├── router/                 # Vue Router 路由配置
│   │   └── utils/                  # 工具函数
│   │       ├── request.js          # Axios 实例（拦截器 + JWT）
│   │       ├── message.js          # 自定义 Toast 通知
│   │       └── tcmQuestions.js     # 体质测评题库
│   ├── package.json
│   └── vite.config.js              # Vite 配置（/api 代理到后端）
│
└── docker-compose.yml              # MySQL + Neo4j + Qdrant 容器编排
```

---

## 核心架构

### 三库协同

```
┌─────────────────┐   ┌──────────────────┐   ┌─────────────────┐
│     MySQL       │   │      Neo4j       │   │     Qdrant      │
│   关系数据库     │   │    知识图谱       │   │   向量数据库     │
├─────────────────┤   ├──────────────────┤   ├─────────────────┤
│ users           │   │ (:Drug)          │   │ tcm_drugs       │
│ drugs           │   │ (:Symptom)       │   │ tcm_ingredients │
│ chat_history    │   │ (:Ingredient)    │   │ tcm_symptoms    │
│                 │   │ -[:TREATS]->     │   │                 │
│                 │   │ -[:CONTAINS]->   │   │ BGE-zh 1024维   │
│                 │   │ -[:CONFLICTS]->  │   │ 语义相似度检索   │
└─────────────────┘   └──────────────────┘   └─────────────────┘
```

### 混合检索流程

```
用户提问："补气的药有哪些？"
         │
         ├──> Qdrant 向量检索（语义相似度匹配）
         │    "补气" -> 人参(0.92), 黄芪(0.89), 白术(0.85)
         │
         ├──> Neo4j 图谱查询（结构化关系）
         │    MATCH (d:Drug)-[:TREATS]->(s:Symptom)
         │    WHERE s.name CONTAINS "气虚"
         │
         └──> RRF 融合排序 (k=60)
              score(d) = Σ 1/(k + rank_i)
              -> 最终结果列表（标注来源: vector/graph/both）
```

### ReAct Agent 流水线

```
用户提问
    │
    ▼
┌─────────────┐
│   triage    │ ── 意图识别（闲聊 / 需追问 / 医药问题）
└──────┬──────┘
       │
       ▼
┌─────────────┐     ┌──────────────────────────────┐
│    agent    │ ──> │ 工具调用（最多 5 轮迭代）      │
│  (LLM+Tools)│     │ • search_drug_by_name         │
└──────┬──────┘     │ • search_drugs_by_symptom     │
       │            │ • retrieve_hybrid              │
       │            │ • get_constitution_profile     │
       │            │ • check_drug_conflicts         │
       │            └──────────────────────────────┘
       │
       ▼
┌──────────────────┐
│ conflict_guard   │ ── 强制配伍禁忌检查（推荐药物时自动触发）
└──────┬───────────┘
       │
       ▼
   LLM 生成回答 ──> SSE 流式推送 ──> 前端实时展示
```

### SSE 事件协议

| 事件类型 | 含义 | 前端处理 |
|----------|------|----------|
| `agent_start` | Agent 启动 | 记录 session_id |
| `tool_call` | 工具调用开始 | 显示 pending 状态 |
| `tool_result` | 工具调用完成 | 更新为 done，展示结果 |
| `content` | LLM 输出文本 | 逐字追加到消息气泡 |
| `conflict_warning` | 配伍禁忌警告 | 渲染红/黄/蓝警告卡片 |
| `done` | 流式结束 | 关闭 loading 状态 |
| `error` | 错误信息 | 显示错误提示 |

---

## 数据模型

### Neo4j 知识图谱

```cypher
(:Drug)-[:TREATS]->(:Symptom)           // 药物治疗症状
(:Drug)-[:CONFLICTS_WITH]->(:Drug)      // 配伍禁忌（十八反/十九畏）
(:Drug)-[:CONTAINS]->(:Ingredient)      // 药物包含成分
```

### 配伍禁忌规则

- **十八反**（CRITICAL）：甘草反大戟/芫花/甘遂/海藻 等
- **十九畏**（WARNING）：人参畏五灵脂、丁香畏郁金 等

---

## API 接口

### 认证

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/auth/register` | 用户注册 |
| POST | `/api/auth/login` | 用户登录，返回 JWT |

### 对话

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/chat/stream` | SSE 流式对话（ReAct Agent） |
| POST | `/api/chat` | 非流式对话（Legacy） |
| GET | `/api/chat/history` | 获取会话历史消息 |
| GET | `/api/chat/sessions` | 获取用户所有会话列表 |
| PATCH | `/api/chat/sessions/:id` | 重命名会话 |
| DELETE | `/api/chat/sessions/:id` | 删除会话 |

### 用户

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/user/profile` | 获取用户档案 |
| POST | `/api/user/constitution-test` | 提交体质测评 |

### 中药查询

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/drugs/search?keyword=` | 关键词搜索中药 |
| GET | `/api/drugs/:id` | 获取中药详情 |

### 知识图谱

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/graph/visualize?keyword=` | 获取图谱可视化数据 |

### 记忆管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/memories` | 获取用户所有记忆 |
| POST | `/api/memories` | 添加记忆 |
| DELETE | `/api/memories/:id` | 删除记忆 |

---

## 测试

```bash
# 后端测试
cd backend && pytest

# 前端测试
cd frontend && npm run test
```

---

## 调试工具

| 工具 | 地址 |
|------|------|
| FastAPI Swagger UI | http://localhost:8000/docs |
| Neo4j 浏览器 | http://localhost:7474 |
| Qdrant Dashboard | http://localhost:6333/dashboard |

---

## License

MIT License
