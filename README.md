# 🌿 本草·循证 (TCM-GraphRAG-System)

> **基于 GraphRAG 的中医药可解释性智能诊疗系统 v1.0**
>
> *Explainable TCM Intelligent Diagnosis System based on GraphRAG*

![Python](https://img.shields.io/badge/Python-3.10%2B-blue) ![FastAPI](https://img.shields.io/badge/Backend-FastAPI-green) ![Vue3](https://img.shields.io/badge/Frontend-Vue3-4FC08D) ![Neo4j](https://img.shields.io/badge/GraphDB-Neo4j-orange) ![LLM](https://img.shields.io/badge/AI-Qwen-purple)

## 📖 项目简介

通用大模型（LLM）在中医药领域存在严重的"幻觉"问题，且缺乏严谨的医学依据。本项目利用权威中成药数据构建 **双核驱动底座（MySQL + Neo4j 知识图谱）**，结合 **LangGraph Agent + 向量检索** 技术，打造一个**可解释、有依据、安全**的中医药智能助手。

### ✨ 核心功能

| 功能 | 描述 |
|------|------|
| 🔍 **循证医学双库检索** | 拒绝 AI 瞎编，每一条建议均从 MySQL + Neo4j 获取依据 |
| ⚠️ **智能风控雷达** | 内置"十八反/十九畏"配伍禁忌检测，系统级红色警告 |
| 🤖 **LangGraph Agent** | ReAct 模式自主调用工具（查药、查禁忌、查体质） |
| 🧠 **用户记忆系统** | AI 记住用户体质、过敏史、偏好，个性化回答 |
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
| MySQL | 5.7+ | 关系数据存储 |
| 通义千问 | - | LLM 提供商 |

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
- Docker (Neo4j 容器)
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

# LLM (二选一)
DASHSCOPE_API_KEY=sk-xxx          # 通义千问
# OPENAI_API_KEY=sk-xxx           # OpenAI 兼容
```

### 3. 启动服务

```bash
# 1. 启动 Neo4j
docker-compose up -d

# 2. 初始化数据（首次运行）
cd backend
pip install -r requirements.txt
python scripts/init_db_data.py       # 中药数据
python scripts/import_risk_data.py   # 配伍禁忌
python scripts/embed_to_qdrant.py    # 向量索引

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
│   │   ├── agent/              # LangGraph Agent 流水线
│   │   │   ├── graph.py        # StateGraph 定义
│   │   │   ├── nodes.py        # 节点实现
│   │   │   └── state.py        # GraphState
│   │   ├── api/                # SSE 事件定义
│   │   ├── core/               # 配置、安全、日志
│   │   ├── db/                 # 数据库连接
│   │   ├── models/             # Tortoise ORM 模型
│   │   ├── routers/            # API 路由
│   │   │   ├── auth.py         # 认证
│   │   │   ├── chat.py         # 对话 + SSE
│   │   │   ├── memory.py       # 记忆管理
│   │   │   └── ...
│   │   ├── services/           # 核心服务
│   │   │   ├── llm.py          # LLM 调用
│   │   │   ├── graph_service.py # Neo4j 操作
│   │   │   ├── hybrid_retrieval.py # 混合检索
│   │   │   ├── vector_service.py   # 向量服务
│   │   │   └── memory_service.py   # 记忆服务
│   │   └── tools/              # Agent 工具
│   │       ├── drug_tools.py
│   │       ├── retrieval_tools.py
│   │       └── user_tools.py
│   ├── scripts/                # 初始化脚本
│   └── tests/                  # 测试
│
├── frontend/                   # Vue 3 前端
│   ├── src/
│   │   ├── api/                # API 封装
│   │   ├── components/         # 组件
│   │   │   ├── MarkdownRenderer.vue
│   │   │   └── ConflictWarningCard.vue
│   │   ├── composables/        # 组合式函数
│   │   │   └── useSSEStream.ts
│   │   ├── layout/             # 布局
│   │   │   └── MainLayout.vue
│   │   ├── router/             # 路由
│   │   ├── stores/             # Pinia 状态
│   │   │   ├── authStore.ts
│   │   │   └── chatStore.ts
│   │   ├── views/              # 页面
│   │   │   ├── Chat.vue        # AI 对话
│   │   │   ├── Profile.vue     # 体质档案
│   │   │   ├── Memories.vue    # 记忆管理
│   │   │   └── ...
│   │   └── main.js
│   └── vitest.config.ts
│
├── docker-compose.yml          # Neo4j 容器
└── CLAUDE.md                   # Claude Code 指引
```

---

## 🔧 核心架构

### LangGraph Agent 流水线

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
│ retrieve_graph  │ ─── Cypher 查询 Neo4j
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   风控雷达       │ ─── 检测配伍禁忌
└────────┬────────┘
         │
         ▼
    LLM 生成回答
```

### SSE 事件流

| 事件 | 含义 |
|------|------|
| `agent_start` | Agent 启动 |
| `tool_call` | 工具调用开始 |
| `tool_result` | 工具调用完成 |
| `content` | LLM 输出文本 |
| `conflict_warning` | 配伍禁忌警告 |
| `done` | 流式结束 |

---

## 📊 数据模型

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