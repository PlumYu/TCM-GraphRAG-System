# TCM-GraphRAG-System
本草·循证 —— 基于 GraphRAG 的中医药可解释性智能诊疗系统

# 🌿 TCM-GraphRAG-System (本草·循证)

> **基于 GraphRAG 的中医药可解释性智能诊疗系统**
>
> *Explainable TCM Intelligent Diagnosis System based on GraphRAG*

![Python](https://img.shields.io/badge/Python-3.10%2B-blue) ![FastAPI](https://img.shields.io/badge/Backend-FastAPI-green) ![Neo4j](https://img.shields.io/badge/GraphDB-Neo4j-orange) ![LLM](https://img.shields.io/badge/AI-DeepSeek%2FGLM-purple)

## 📖 项目背景 (Background)

通用大模型（LLM）在中医药领域存在严重的“幻觉”问题，且缺乏严谨的医学依据。本项目（仓库名: `TCM-GraphRAG-System`）利用 **5000+ 条权威中成药数据**，构建垂直领域的**知识图谱（Knowledge Graph）**，结合 **RAG（检索增强生成）** 技术，打造一个**可解释、有依据、安全**的中医药智能助手。

**核心亮点：**
1.  **循证医学**：拒绝 AI 瞎编，每一条建议都能在图谱中找到数据来源（Excel 原表）。
2.  **GraphRAG 架构**：融合“向量检索”（语义理解）与“图谱检索”（精确逻辑），解决复杂推理问题。
3.  **安全预警**：针对“十八反十九畏”及特殊人群（孕妇等）进行实时风控拦截。

---

## 🛠 技术栈 (Tech Stack)

*   **后端核心**: Python, `FastAPI` (高性能异步框架)
*   **数据库**:
    *   关系型: `MySQL` / `PostgreSQL` (存储用户、历史记录) -> **ORM: SQLAlchemy 2.0**
    *   图数据库: `Neo4j` (存储药物、成分、症状、禁忌及其关系)
    *   向量数据库: `FAISS` / `ChromaDB` (存储说明书的语义向量)
*   **AI & LLM**:
    *   框架: `LangChain` / `LlamaIndex`
    *   模型: DeepSeek / ChatGLM / Qwen (通过 API 调用)
*   **数据处理**: `Pandas` (ETL), `NetworkX`
*   **前端展示**: `Streamlit` (快速原型) 或 `Vue3` (比赛展示)

---

## 🗺️ 开发路线图 (Roadmap)

### Phase 1: 基础设施建设 (Infrastructure) 🚧
- [ ] **环境搭建**: Python 虚拟环境, Git 仓库初始化.
- [ ] **数据库配置**:
    - [ ] 配置 MySQL/PG 连接 (Async Engine).
    - [ ] 配置 Neo4j Docker 容器.
- [ ] **ORM 层开发**:
    - [ ] 封装 SQLAlchemy `database.py`.
    - [ ] 定义基础 User 模型.
- [ ] **项目骨架**: 确立 MVC (Models, Schemas, CRUD, Routers) 目录结构.

### Phase 2: 数据工程 (Data Engineering) 🧬
- [ ] **数据清洗 (ETL)**: 编写 Python 脚本处理 5000 条 Excel 数据 (去重、格式化).
- [ ] **图谱构建**:
    - [ ] 设计图谱 Schema (Drug, Ingredient, Symptom, Contraindication).
    - [ ] 编写脚本将数据批量导入 Neo4j.
- [ ] **向量化**: 将“主治功能”文本转为 Embedding 存入向量库.

### Phase 3: 核心业务后端 (Core Backend) ⚙️
- [ ] **图谱查询接口**: 开发 API，根据药名查询成分、根据症状反查药物.
- [ ] **混合检索逻辑**: 实现 "先查图 -> 再查向量" 的检索策略.
- [ ] **用户业务**: 注册登录 (JWT Token), 历史问答记录保存.

### Phase 4: AI 融合与 GraphRAG (The "Brain") 🧠
- [ ] **Prompt Engineering**: 设计“老中医”风格的系统提示词.
- [ ] **LLM 接入**: 封装 DeepSeek/GPT 接口.
- [ ] **RAG 流程串联**:
    - [ ] 用户提问 -> 意图识别 -> 生成 Cypher 查询 -> 获取图谱上下文 -> 喂给 LLM -> 生成回答.
- [ ] **流式响应**: 实现 Server-Sent Events (SSE) 打字机效果.

### Phase 5: 前端与比赛包装 (Polish) 🎨
- [ ] **Web 界面**: 使用 Streamlit 搭建聊天窗口与图谱可视化区域.
- [ ] **可视化**: 使用 ECharts/Neo4j Bloom 展示药物关联网络.
- [ ] **文档与PPT**: 撰写设计文档、录制演示视频.

---

## 📂 目录结构 (Directory Structure)

```text
TCM-GraphRAG-System/
├── app/
│   ├── api/             # 接口路由 (Endpoints)
│   ├── core/            # 核心配置 (Config, Security)
│   ├── db/              # 数据库 (SQLAlchemy & Neo4j)
│   ├── models/          # SQL 模型 (User, History)
│   ├── schemas/         # Pydantic 模型
│   └── services/        # 业务逻辑 (RAG, Graph)
├── data/                # 存放 Excel 数据集
├── scripts/             # 数据导入脚本 (ETL)
├── docker-compose.yml   # 容器编排
├── main.py              # 启动入口
└── README.md            # 本文档

## 🚀 快速启动 (Quick Start)
(开发中...)
code
Bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 启动数据库
docker-compose up -d

# 3. 运行后端
uvicorn main:app --reload
