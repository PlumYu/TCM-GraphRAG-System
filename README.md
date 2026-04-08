# 本草·循证 (TCM-GraphRAG-System)

> **基于 GraphRAG 的中医药可解释性智能诊疗系统 v2.0**

![Python](https://img.shields.io/badge/Python-3.11%2B-blue) ![FastAPI](https://img.shields.io/badge/Backend-FastAPI-green) ![Vue3](https://img.shields.io/badge/Frontend-Vue3-4FC08D) ![Neo4j](https://img.shields.io/badge/GraphDB-Neo4j-orange) ![Qdrant](https://img.shields.io/badge/VectorDB-Qdrant-red) ![Redis](https://img.shields.io/badge/Cache-Redis-DC382D) ![LLM](https://img.shields.io/badge/AI-MultiProvider-purple)

## 项目简介

通用大模型在中医药领域存在严重的"幻觉"问题，且缺乏严谨的医学依据。本项目利用权威中成药数据构建 **四核驱动底座（MySQL + Neo4j 知识图谱 + Qdrant 向量库 + Redis 缓存）**，结合 **LangGraph ReAct Agent + RRF 混合检索 + Cross-encoder 重排序** 技术，打造一个可解释、有依据、安全的中医药智能助手。

### 核心功能

| 功能 | 描述 |
|------|------|
| **向量+图谱混合检索** | Qdrant 语义检索 + Neo4j 结构查询，RRF 融合 + Cross-encoder 重排序 |
| **智能风控雷达** | 内置"十八反/十九畏"配伍禁忌检测，实时安全警告 |
| **ReAct Agent** | 自主调用 9 个工具（查药、查禁忌、查体质、混合检索、推理路径、方剂推荐、识药、舌诊），多步推理 |
| **多供应商 LLM 路由** | ModelPool 分层路由（LIGHT/HEAVY），健康检测 + 跨层降级（Qwen/GLM/DeepSeek/Ollama） |
| **用户记忆系统** | Mem0 持久化记忆，记住用户体质、过敏史、偏好（带 TTL 管理） |
| **SSE 流式输出** | 11 种语义事件，实时显示推理过程、工具调用、配伍警告、来源引用 |
| **多模态输入** | 中药材图像识别（VLM）、舌诊分析、语音问诊（Web Speech API + ASR） |
| **推理路径可视化** | 症状→证型→治法→药材 推理链路 + 经典方剂推荐（体质过滤） |
| **知识库管理** | 多格式文档上传（PDF/Word/TXT/MD）、中医术语感知分块、中药 CRUD 三库同步 |
| **会话管理** | 多会话支持，会话重命名、删除，历史消息加载 |
| **体质测评** | 极速版（9题）/ 专业版（60题）中医体质辨识 |
| **知识图谱可视化** | ECharts 力导向图展示药物-成分-症状关系 |
| **Redis 缓存** | 热点检索结果缓存，知识库更新自动失效 |

---

## 技术栈

### 后端

| 技术 | 版本 | 用途 |
|------|------|------|
| FastAPI | >= 0.119 | 异步 Web 框架 |
| Tortoise ORM | >= 0.25.4 | 异步 ORM（MySQL） |
| LangChain | >= 1.2.13 | LLM 编排框架 |
| LangGraph | >= 1.1.3 | ReAct Agent 工作流 |
| Neo4j | 5.15.0 | 知识图谱存储（异步驱动） |
| Qdrant | v1.17.1 | 向量数据库（语义检索） |
| MySQL | 8.4 | 关系数据存储 |
| Redis | latest | 检索结果缓存 |
| Mem0 | >= 0.1.0 | 用户记忆系统 |
| ModelPool | 自研 | 多供应商 LLM 分层路由（Qwen/GLM/DeepSeek/Ollama） |
| BGE | bge-large-zh-v1.5 | 中文嵌入模型（1024 维） |
| BGE Reranker | bge-reranker-v2-m3 | Cross-encoder 重排序 |

### 前端

| 技术 | 版本 | 用途 |
|------|------|------|
| Vue 3 | >= 3.5 | 前端框架（Composition API） |
| Vite | 7.x（Rolldown） | 构建工具 |
| Pinia | >= 3.0.4 | 状态管理（3 个 store） |
| Element Plus | >= 2.13.6 | UI 组件库 |
| Tailwind CSS | >= 4.2.2 | 原子化 CSS 框架 |
| ECharts | >= 6.0.0 | 知识图谱可视化 |
| Vitest | >= 4.1 | 单元测试框架 |

---

## 快速启动

### 1. 环境要求

- Docker（运行 MySQL + Neo4j + Qdrant + Redis 容器）
- Python 3.11+
- Node.js 18+
- CUDA（可选，GPU 加速嵌入模型和重排序）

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
NEO4J_PASSWORD=your-neo4j-password

# Qdrant
QDRANT_HOST=localhost
QDRANT_PORT=6333

# Redis
REDIS_URL=redis://localhost:6379/0

# 嵌入模型
EMBEDDING_MODEL=BAAI/bge-large-zh-v1.5
EMBEDDING_DEVICE=cuda

# 重排序模型（可选）
RERANKER_MODEL=BAAI/bge-reranker-base

# LLM（支持 qwen / glm / deepseek）
LLM_PROVIDER=qwen
LLM_API_KEY=sk-xxx

# VLM - 视觉语言模型（可选，用于识药/舌诊）
# VLM_PROVIDER=qwen
# VLM_API_KEY=sk-xxx
# VLM_MODEL_NAME=qwen-vl-plus

# Ollama 本地模型（可选）
# OLLAMA_ENABLED=false
# OLLAMA_BASE_URL=http://localhost:11434
```

### 3. 启动服务

```bash
# 1. 启动数据库容器（MySQL + Neo4j + Qdrant + Redis）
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
│   │   ├── main.py                 # 应用入口（Lifespan: ORM + 服务注册）
│   │   ├── agent/                  # LangGraph Agent 流水线
│   │   │   ├── graph.py            # StateGraph 定义（Legacy + ReAct）
│   │   │   ├── nodes.py            # 节点实现（triage/agent/conflict_guard）
│   │   │   ├── state.py            # AgentState（11 字段）+ MetricsAccumulator
│   │   │   └── prompts.py          # 系统提示词模板
│   │   ├── api/                    # SSE 事件系统
│   │   │   ├── sse_events.py       # 事件类型枚举（11 种）+ 序列化
│   │   │   ├── sse_models.py       # 事件 Pydantic 模型
│   │   │   └── event_mapper.py     # LangGraph 事件 → SSE 事件映射
│   │   ├── core/                   # 基础设施
│   │   │   ├── config.py           # 配置项（40+ 字段）
│   │   │   ├── security.py         # JWT 认证 + bcrypt 密码
│   │   │   └── logging.py          # 结构化日志配置
│   │   ├── models/                 # Tortoise ORM 数据模型
│   │   │   ├── user.py             # User（含 constitutions JSON 字段）
│   │   │   ├── drug.py             # Drug（中药字典）
│   │   │   ├── history.py          # ChatHistory（聊天记录）
│   │   │   ├── document.py         # Document（知识库文档）
│   │   │   └── mixins.py           # TimestampMixin / SoftDeleteMixin
│   │   ├── routers/                # API 路由（9 个）
│   │   │   ├── auth.py             # POST /api/auth/login, /register
│   │   │   ├── chat.py             # POST /api/chat/stream (SSE)
│   │   │   ├── drugs.py            # GET /api/drugs/search
│   │   │   ├── graph.py            # GET /api/graph/visualize
│   │   │   ├── user.py             # POST /api/user/constitution-test
│   │   │   ├── memory.py           # GET/POST/DELETE /api/memories
│   │   │   ├── documents.py        # /api/documents（知识库文档管理）
│   │   │   ├── admin.py            # /api/admin（后台管理）
│   │   │   └── multimodal.py       # /api/multimodal（图像识别/舌诊）
│   │   ├── services/               # 业务逻辑层（14 个服务）
│   │   │   ├── llm.py              # LLM 调用抽象层
│   │   │   ├── model_pool.py       # 多供应商分层路由（LIGHT/HEAVY）
│   │   │   ├── graph_service.py    # Neo4j 异步图谱查询服务
│   │   │   ├── vector_service.py   # Qdrant 向量检索服务
│   │   │   ├── hybrid_retrieval.py # 混合检索（向量+图谱+RRF+重排序）
│   │   │   ├── reranker_service.py # Cross-encoder 重排序
│   │   │   ├── cache_service.py    # Redis 缓存层
│   │   │   ├── memory_service.py   # Mem0 用户记忆服务
│   │   │   ├── vlm_service.py      # 视觉语言模型（识药/舌诊）
│   │   │   ├── asr_service.py      # 语音识别服务
│   │   │   ├── document_service.py # 文档解析/分块/向量化
│   │   │   ├── drug_management_service.py # 中药 CRUD 三库同步
│   │   │   ├── constitution.py     # 体质辨识算法（纯函数）
│   │   │   └── rrf.py              # RRF 融合排序算法
│   │   ├── tools/                  # Agent 工具集（9 个）
│   │   │   ├── __init__.py         # ALL_TOOLS 列表
│   │   │   ├── registry.py         # 服务注册表（DI）
│   │   │   ├── drug_tools.py       # search_drug_by_name / search_drugs_by_symptom / check_drug_conflicts
│   │   │   ├── retrieval_tools.py  # retrieve_hybrid / get_reasoning_path / find_formulas
│   │   │   ├── user_tools.py       # get_constitution_profile
│   │   │   ├── image_tools.py      # identify_herb_image / analyze_tongue_image
│   │   │   └── responses.py        # 16 个工具响应 Pydantic 模型
│   │   ├── schemas/                # 请求/响应 Pydantic 模型
│   │   └── deps.py                 # FastAPI 依赖注入（get_current_user）
│   ├── evals/                      # RAG 评估管线
│   ├── scripts/                    # 初始化脚本
│   ├── tests/                      # pytest 测试套件（296 tests）
│   └── pyproject.toml              # 依赖配置（uv 管理）
│
├── frontend/                       # Vue 3 前端
│   ├── src/
│   │   ├── main.js                 # 应用入口
│   │   ├── App.vue                 # 根组件
│   │   ├── api/                    # API 封装层（6 个模块）
│   │   │   ├── chat.js             # 对话 API
│   │   │   ├── user.js             # 用户/认证 API
│   │   │   ├── memory.js           # 记忆 API
│   │   │   ├── graph.js            # 知识图谱 API
│   │   │   ├── documents.js        # 文档管理 API
│   │   │   └── admin.js            # 后台管理 API
│   │   ├── composables/            # 组合式函数（3 个）
│   │   │   ├── useSSEStream.ts     # SSE 事件流解析
│   │   │   ├── useImageUpload.ts   # 图片上传/预览/Base64
│   │   │   └── useVoiceInput.ts    # 语音录入/转写
│   │   ├── stores/                 # Pinia 状态管理（3 个 store）
│   │   │   ├── authStore.ts        # 认证状态 + 体质 + localStorage 持久化
│   │   │   ├── chatStore.ts        # 会话/消息/SSE 状态
│   │   │   └── documentStore.ts    # 文档管理状态
│   │   ├── components/             # 通用组件（10 个）
│   │   │   ├── MarkdownRenderer.vue        # Markdown 渲染
│   │   │   ├── ConflictWarningCard.vue     # 配伍禁忌警告卡片
│   │   │   ├── SourceCitationCard.vue      # 来源引用卡片
│   │   │   ├── HerbIdentificationCard.vue  # 中药识别结果卡片
│   │   │   ├── TongueDiagnosisCard.vue     # 舌诊结果卡片
│   │   │   ├── ImageUploadButton.vue       # 图片上传按钮
│   │   │   ├── ImagePreview.vue            # 图片预览
│   │   │   ├── VoiceRecordButton.vue       # 语音录入按钮
│   │   │   ├── Button.vue                  # 通用按钮
│   │   │   └── Input.vue                   # 通用输入框
│   │   ├── views/                  # 页面视图（10 个）
│   │   │   ├── Chat.vue            # AI 对话（SSE 流式 + 工具展示）
│   │   │   ├── Home.vue            # 首页仪表盘
│   │   │   ├── Login.vue / Register.vue    # 认证
│   │   │   ├── ConstitutionTest.vue        # 体质测评
│   │   │   ├── Profile.vue / Memories.vue  # 个人中心
│   │   │   ├── Graph.vue           # 知识图谱可视化
│   │   │   ├── Documents.vue       # 知识库文档管理
│   │   │   └── Admin.vue           # 后台管理
│   │   ├── layout/                 # MainLayout（侧边栏 + 内容区）
│   │   ├── router/                 # Vue Router（JWT 路由守卫，12 条路由）
│   │   └── utils/                  # 工具函数
│   ├── package.json
│   └── vite.config.js
│
└── docker-compose.yml              # MySQL + Neo4j + Qdrant + Redis 容器编排
```

---

## 核心架构

### 四库协同

```
┌─────────────────┐   ┌──────────────────┐   ┌─────────────────┐   ┌─────────────┐
│     MySQL 8.4   │   │    Neo4j 5.15    │   │   Qdrant 1.17   │   │    Redis    │
│   关系数据库     │   │   知识图谱(异步)  │   │   向量数据库     │   │    缓存     │
├─────────────────┤   ├──────────────────┤   ├─────────────────┤   ├─────────────┤
│ users           │   │ (:Drug)          │   │ tcm_drugs       │   │ 检索结果    │
│ drugs           │   │ (:Symptom)       │   │ tcm_ingredients │   │ 自动失效    │
│ chat_history    │   │ (:Ingredient)    │   │ tcm_symptoms    │   │             │
│ documents       │   │ -[:TREATS]->     │   │ documents       │   │             │
│                 │   │ -[:CONTAINS]->   │   │                 │   │             │
│                 │   │ -[:CONFLICTS]->  │   │ BGE-zh 1024维   │   │             │
└─────────────────┘   └──────────────────┘   └─────────────────┘   └─────────────┘
```

### 混合检索流程

```
用户提问："补气的药有哪些？"
         │
         ├──> Redis 缓存查询（命中则直接返回）
         │
         ├──> Qdrant 向量检索（语义相似度匹配）
         │    "补气" -> 人参(0.92), 黄芪(0.89), 白术(0.85)
         │
         ├──> Neo4j 图谱查询（异步 Cypher 结构化关系）
         │    MATCH (d:Drug)-[:TREATS]->(s:Symptom)
         │    WHERE s.name CONTAINS "气虚"
         │
         ├──> RRF 融合排序 (k=60)
         │    score(d) = Σ 1/(k + rank_i)
         │
         ├──> Cross-encoder 重排序（可选，提升精度）
         │
         └──> 缓存结果到 Redis -> 返回 HybridSearchResponse
```

### ReAct Agent 流水线

```
用户提问
    │
    ▼
┌─────────────┐
│   triage    │ ── 意图识别（闲聊 / 医药问题）+ model_tier 选择
└──────┬──────┘
       │
       ▼
┌─────────────┐     ┌────────────────────────────────────────┐
│    agent    │ ──> │ 9 个工具（最多 5 轮迭代）                │
│  (LLM+Tools)│     │ • search_drug_by_name     药名查询      │
└──────┬──────┘     │ • search_drugs_by_symptom 症状查药      │
       │            │ • check_drug_conflicts    配伍检查      │
       │            │ • retrieve_hybrid         混合检索      │
       │            │ • get_reasoning_path      推理路径      │
       │            │ • find_formulas           方剂推荐      │
       │            │ • get_constitution_profile 体质查询     │
       │            │ • identify_herb_image     中药识别      │
       │            │ • analyze_tongue_image    舌诊分析      │
       │            └────────────────────────────────────────┘
       │
       ▼
┌──────────────────┐
│ conflict_guard   │ ── 强制配伍禁忌检查（推荐药物时自动触发）
└──────┬───────────┘
       │
       ▼
   LLM 生成回答 ──> SSE 流式推送（11 种事件）──> 前端实时展示
```

### SSE 事件协议

| 事件类型 | 含义 | 前端处理 |
|----------|------|----------|
| `agent_start` | Agent 启动 | 记录 session_id |
| `tool_call` | 工具调用开始 | 显示 pending 状态 |
| `tool_result` | 工具调用完成 | 更新为 done，展示结果 |
| `content` | LLM 输出文本 | 逐字追加到消息气泡 |
| `conflict_warning` | 配伍禁忌警告 | 渲染红/黄/蓝警告卡片 |
| `sources` | 检索来源引用 | 显示引用来源卡片 |
| `image_processing` | 图像处理中 | 显示 loading 状态 |
| `image_result` | 识药结果 | 显示中药识别卡片 |
| `tongue_result` | 舌诊结果 | 显示舌诊分析卡片 |
| `done` | 流式结束 | 关闭 loading 状态 |
| `error` | 错误信息 | 显示错误提示 |

### 依赖注入架构

```
main.py lifespan
    │
    ├── register_services({
    │       "graph_service": TCMGraphService(),
    │       "vector_service": VectorService(),
    │       "hybrid_retrieval": HybridRetrievalService(),
    │       ...
    │   })
    │
    └── 工具层通过 get_service("graph_service") 延迟获取
        ── 测试时可独立注入 mock 服务
```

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

### 文档管理

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/documents/upload` | 上传文档（PDF/Word/TXT/MD） |
| GET | `/api/documents` | 获取文档列表 |
| DELETE | `/api/documents/:id` | 删除文档 |

### 多模态

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/multimodal/identify-herb` | 中药材图像识别 |
| POST | `/api/multimodal/tongue-diagnosis` | 舌诊分析 |

### 后台管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/admin/drugs` | 中药管理列表 |
| POST | `/api/admin/drugs` | 新增中药（三库同步） |
| PUT | `/api/admin/drugs/:id` | 更新中药 |
| DELETE | `/api/admin/drugs/:id` | 删除中药 |

---

## 测试

```bash
# 后端测试（296 tests）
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
