# 🌿 本草·循证 (TCM-GraphRAG-System)

> **基于 GraphRAG 的中医药可解释性智能诊疗系统 v1.0**
>
> *Explainable TCM Intelligent Diagnosis System based on GraphRAG*

![Python](https://img.shields.io/badge/Python-3.10%2B-blue) ![FastAPI](https://img.shields.io/badge/Backend-FastAPI-green) ![Vue3](https://img.shields.io/badge/Frontend-Vue3-4FC08D) ![Neo4j](https://img.shields.io/badge/GraphDB-Neo4j-orange) ![Qdrant](https://img.shields.io/badge/VectorDB-Qdrant-red) ![LLM](https://img.shields.io/badge/AI-Qwen-purple)

## 📖 项目简介

通用大模型（LLM）在中医药领域存在严重的"幻觉"问题，且缺乏严谨的医学依据。本项目利用权威中成药数据构建 **三核驱动底座（MySQL + Neo4j 知识图谱 + Qdrant 向量库）**，结合 **LangGraph Agent + 混合检索** 技术，打造一个**可解释、有依据、安全**的中医药智能助手。

### ✨ 核心功能

| 功能 | 描述 |
|------|------|
| 🔍 **向量+图谱混合检索** | Qdrant 语义检索 + Neo4j 结构查询，RRF 融合排序 |
| ⚠️ **智能风控雷达** | 内置"十八反/十九畏"配伍禁忌检测，系统级红色警告 |
| 🤖 **ReAct Agent** | 自主调用工具（查药、查禁忌、查体质），多步推理 |
| 🧠 **用户记忆系统** | Mem0 持久化记忆，AI 记住用户体质、过敏史、偏好 |
| ⚡ **SSE 流式输出** | 实时显示 AI 推理过程、工具调用、禁忌警告 |
| 💬 **会话管理** | 多会话支持，内联重命名、删除确认 |

---

## 🛠 技术栈

### 后端
| 技术 | 版本 | 用途 |
|------|------|------|
| FastAPI | 0.128.0 | 异步 Web 框架 |
| Tortoise ORM | 0.25.x | 异步 ORM |
| LangChain | 1.2.x | LLM 编排框架 |
| LangGraph | 1.1.x | Agent 工作流 |
| Neo4j | 5.15.0 | 知识图谱存储 |
| Qdrant | - | 向量数据库（语义检索） |
| MySQL | 5.7+ | 关系数据存储 |
| Mem0 | - | 用户记忆系统 |
| 通义千问 | - | LLM 提供商 |
| BGE | bge-large-zh-v1.5 | 中文嵌入模型 |

### 前端
| 技术 | 版本 | 用途 |
|------|------|------|
| Vue 3 | 5.5.24 | 前端框架 |
| Vite | 7.2.5 | 构建工具 |
| Pinia | 3.0.4 | 状态管理 |
| Element Plus | 2.13.6 | UI 组件库 |
| Tailwind CSS | 4.2.2 | CSS 框架 |

---

## 🚀 快速启动

### 1. 环境准备

确保已安装：
- Docker (Neo4j + Qdrant 容器)
- Python 3.10+
- Node.js 16+
- MySQL 5.7+

### 2. 配置文件

在 `backend/` 目录创建 `.env`：

```env
# 数据库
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

# Qdrant 向量数据库
QDRANT_HOST=localhost
QDRANT_PORT=6333

# 嵌入模型
EMBEDDING_MODEL=BAAI/bge-large-zh-v1.5
EMBEDDING_DEVICE=cuda

# LLM
LLM_PROVIDER=qwen
LLM_API_KEY=sk-xxx
```

### 3. 启动服务

```bash
# 1. 启动 Neo4j 和 Qdrant
docker-compose up -d

# 2. 初始化数据（首次运行）
cd backend
pip install -r requirements.txt
python scripts/init_db_data.py       # 中药数据 -> MySQL + Neo4j
python scripts/import_risk_data.py   # 配伍禁忌 -> Neo4j
python scripts/embed_to_qdrant.py    # 向量索引 -> Qdrant

# 3. 启动后端
python -m uvicorn app.main:app --reload --port 8000

# 4. 启动前端
cd frontend
npm install
npm run dev
```

访问 http://localhost:5173 开始使用。

---

## 📁 项目结构

```
TCM-GraphRAG-System/
├── backend/                    # FastAPI 后端
│   ├── app/
│   │   ├── agent/              # LangGraph Agent
│   │   │   ├── graph.py        # StateGraph 定义
│   │   │   ├── nodes.py        # 节点实现
│   │   │   └── state.py        # GraphState
│   │   ├── core/               # 配置、安全、日志
│   │   ├── models/             # Tortoise ORM 模型
│   │   ├── routers/            # API 路由
│   │   │   ├── auth.py         # 认证
│   │   │   ├── chat.py         # 对话 + SSE
│   │   │   └── memory.py       # 记忆管理
│   │   ├── services/           # 核心服务
│   │   │   ├── llm.py          # LLM 调用
│   │   │   ├── graph_service.py    # Neo4j 操作
│   │   │   ├── vector_service.py   # Qdrant 向量检索
│   │   │   ├── hybrid_retrieval.py # RRF 混合检索
│   │   │   └── memory_service.py   # Mem0 记忆
│   │   └── tools/              # Agent 工具
│   │       ├── drug_tools.py       # 查药工具
│   │       ├── retrieval_tools.py  # 检索工具
│   │       └── user_tools.py       # 用户信息工具
│   ├── scripts/                # 初始化脚本
│   └── tests/                  # 测试
│
├── frontend/                   # Vue 3 前端
│   ├── src/
│   │   ├── stores/             # Pinia 状态
│   │   │   ├── authStore.ts    # 认证 + 体质
│   │   │   └── chatStore.ts    # 会话 + 消息 + SSE
│   │   ├── composables/        # 组合式函数
│   │   │   └── useSSEStream.ts # SSE 事件解析
│   │   ├── components/
│   │   │   └── ConflictWarningCard.vue # 配伍警告卡片
│   │   └── views/
│   │       ├── Chat.vue        # AI 对话
│   │       ├── Profile.vue     # 体质档案
│   │       └── Memories.vue    # 记忆管理
│
└── docker-compose.yml          # Neo4j + Qdrant 容器
```

---

## 🔧 核心架构

### 混合检索架构

```
用户提问："补气的药有哪些？"
         │
         ▼
┌─────────────────────────────────────────────────────┐
│                   混合检索层                          │
├─────────────────────┬───────────────────────────────┤
│   Qdrant 向量检索    │      Neo4j 图谱查询            │
│   (语义相似度匹配)    │      (结构化关系查询)          │
│                     │                               │
│  "补气" → 人参(0.92) │  MATCH (d:Drug)-[:TREATS]    │
│  "补气" → 黄芪(0.89) │  WHERE s.name CONTAINS "气虚" │
│  "补气" → 白术(0.85) │  RETURN d                     │
└──────────┬──────────┴──────────────┬────────────────┘
           │                         │
           ▼                         ▼
┌─────────────────────────────────────────────────────┐
│              RRF (Reciprocal Rank Fusion)            │
│              融合排序 → 最终结果列表                   │
└─────────────────────────────────────────────────────┘
```

### ReAct Agent 流水线

```
用户提问
    │
    ▼
┌─────────────────┐
│  triage_node    │ ─── 意图分流（闲聊/追问/专业问药）
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ extract_entities│ ─── LLM 结构化提取中医实体
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ hybrid_retrieve │ ─── Qdrant + Neo4j 混合检索
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ detect_conflict │ ─── 配伍禁忌检测（十八反/十九畏）
└────────┬────────┘
         │
         ▼
    LLM 生成回答
```

### SSE 事件流

| 事件 | 含义 |
|------|------|
| `agent_start` | Agent 启动 |
| `tool_call` | 工具调用开始（如：search_drug） |
| `tool_result` | 工具调用完成，返回结果 |
| `content` | LLM 输出文本（逐字推送） |
| `conflict_warning` | 配伍禁忌警告（severity: CRITICAL/WARNING） |
| `done` | 流式结束 |
| `error` | 错误信息 |

---

## 📊 数据模型

### 三库协同

| 数据库 | 存储内容 | 用途 |
|--------|----------|------|
| MySQL | 用户、中药字典、聊天历史、风控规则 | 结构化业务数据 |
| Neo4j | Drug/Ingredient/Symptom 节点，关系 | 知识图谱结构化查询 |
| Qdrant | 中药/症状向量索引 | 语义相似度检索 |

### Neo4j 知识图谱

```cypher
(:Drug)-[:TREATS]->(:Symptom)      # 药物治疗症状
(:Drug)-[:CONFLICTS_WITH]->(:Drug) # 配伍禁忌
(:Drug)-[:CONTAINS]->(:Ingredient) # 药物成分
```

### 配伍禁忌规则

- **十八反** (CRITICAL): 甘草反大戟/芫花/甘遂/海藻 等
- **十九畏** (WARNING): 人参畏五灵脂、丁香畏郁金 等

---

## 🧪 测试

```bash
# 后端测试
cd backend && pytest

# 前端测试
cd frontend && npm run test
```

---

## 📄 License

MIT License