# 🌿 TCM-GraphRAG-System (本草·循证)

> **基于 GraphRAG 的中医药可解释性智能诊疗系统**
>
> *Explainable TCM Intelligent Diagnosis System based on GraphRAG*

![Python](https://img.shields.io/badge/Python-3.10%2B-blue) ![FastAPI](https://img.shields.io/badge/Backend-FastAPI-green) ![Vue3](https://img.shields.io/badge/Frontend-Vue3-4FC08D) ![Neo4j](https://img.shields.io/badge/GraphDB-Neo4j-orange) ![LLM](https://img.shields.io/badge/AI-Qwen%2FDeepSeek-purple)

## 📖 项目背景 (Background)

通用大模型（LLM）在中医药领域存在严重的“幻觉”问题，且缺乏严谨的医学依据。本项目（仓库名: `TCM-GraphRAG-System`）利用 **5000+ 条权威中成药数据**，构建垂直领域的**知识图谱（Knowledge Graph）**，结合 **RAG（检索增强生成）** 技术，打造一个**可解释、有依据、安全**的中医药智能助手。

**核心亮点：**
1.  **循证医学**：拒绝 AI 瞎编，每一条建议都能在数据库/图谱中找到来源。
2.  **拟人化交互**：专属 AI 助理“小元”，原生支持 Markdown 高级排版渲染，具备高情商、防幻觉的多轮对话能力。
3.  **GraphRAG 架构 (建设中)**：融合“向量检索”（语义理解）与“图谱检索”（精确逻辑），解决复杂推理问题。
4.  **安全预警**：针对“十八反十九畏”及特殊人群（孕妇等）进行实时风控拦截。

---

## 🛠 技术栈 (Tech Stack)

* **前端展示**: `Vue 3` + `Vite` + 自研定制化 UI 组件 + `markdown-it` (高级渲染引擎)
* **后端核心**: Python, `FastAPI` (高性能异步框架)
* **数据库**:
    * 关系型: `MySQL` (存储用户、药品字典、历史记录) -> **ORM: SQLAlchemy 2.0 Async**
    * 图数据库: `Neo4j` (存储药物、成分、症状、禁忌及其关系) - *[待接入]*
    * 向量数据库: `FAISS` / `ChromaDB` (存储说明书的语义向量) - *[待接入]*
* **AI & LLM**:
    * 模型: 阿里云通义千问 (Qwen-Turbo) / DeepSeek (通过 API 调用)
    * 特性: 原生 Message 数组多轮对话、System Prompt 人设约束

---

## 🗺️ 开发路线图 (Roadmap)

### Phase 1: 基础设施建设 (Infrastructure) 🚧
- [x] **环境搭建**: Python 虚拟环境, Git 仓库初始化, Vue3 脚手架搭建.
- [x] **关系型数据库配置**:
    - [x] 配置 MySQL 连接 (Async Engine).
    - [x] 封装 SQLAlchemy 自动建表与 `Session` 依赖.
- [ ] **图数据库配置**: 配置 Neo4j Docker 容器.
- [x] **项目骨架**: 确立前后端分离的 MVC 目录结构.

### Phase 2: 数据工程 (Data Engineering) 🧬
- [x] **数据导入 (关系型)**: 成功录入 500+ 中药基础数据至 MySQL 字典表.
- [ ] **数据清洗 (ETL)**: 编写 Python 脚本处理 5000 条 Excel 数据.
- [ ] **图谱构建**:
    - [ ] 设计图谱 Schema (Drug, Ingredient, Symptom, Contraindication).
    - [ ] 编写脚本将数据批量导入 Neo4j.
- [ ] **向量化**: 将“主治功能”文本转为 Embedding 存入向量库.

### Phase 3: 核心业务后端 (Core Backend) ⚙️
- [x] **用户业务闭环**: 注册、登录鉴权 (JWT Token), 路由守卫拦截.
- [x] **基础 RAG 检索**: 基于 SQL `LIKE` 与停用词 (Stop Words) 过滤的增强检索.
- [x] **持久化记忆**: 历史问答记录双写保存与动态加载.
- [ ] **图谱查询接口**: 开发 API，根据药名查询成分、根据症状反查药物.
- [ ] **混合检索逻辑**: 实现 "先查图 -> 再查向量" 的检索策略.

### Phase 4: AI 融合与 GraphRAG (The "Brain") 🧠
- [x] **Prompt Engineering**: 成功打造“小元”专业且俏皮的专属人设，彻底根治大模型“瞎推荐”幻觉。
- [x] **LLM 接入**: 封装 Qwen 接口，实现基于原生 Message 数组的无缝多轮对话。
- [ ] **RAG 流程串联**: 用户提问 -> 意图识别 -> 生成 Cypher 查询 -> 获取图谱上下文 -> 生成回答.

### Phase 5: 前端与比赛包装 (Polish) 🎨
- [x] **Web 界面**: 使用 Vue3 搭建现代化左右分栏聊天界面与后台数据管理台。
- [x] **高级渲染**: 封装 `MarkdownRenderer`，支持表格、代码、列表的极客风渲染。
- [ ] **可视化**: 使用 ECharts/Neo4j Bloom 展示药物关联网络.
- [ ] **文档与PPT**: 撰写设计文档、录制演示视频.

---

## 📂 目录结构 (Directory Structure)

```text
TCM-GraphRAG-System/
├── backend/               # FastAPI 后端服务端
│   ├── app/
│   │   ├── api/           # API 路由层 (auth.py, chat.py, drugs.py)
│   │   ├── core/          # 核心安全与配置 (JWT, CORS, config.py)
│   │   ├── db/            # 数据库连接与基类
│   │   ├── models/        # SQLAlchemy 数据模型 (User, Drug, ChatHistory)
│   │   ├── services/      # 外部服务集成 (llm.py)
│   │   └── main.py        # 服务启动入口
│   ├── .env               # 环境变量 (数据库密码, API_KEY)
│   └── requirements.txt
├── frontend/              # Vue 3 前端客户端
│   ├── src/
│   │   ├── components/    # 独立封装组件 (Button, Input, Table, MarkdownRenderer)
│   │   ├── layout/        # 全局布局 (MainLayout 含侧边栏)
│   │   ├── router/        # 路由配置与守卫
│   │   ├── views/         # 页面视图 (Login, Chat, Admin)
│   │   └── style.css      # 全局主题变量与样式
│   └── package.json
└── README.md              # 本文档

```
# 🚀 快速启动 (Quick Start)
#### 后端 (Backend)
``` bash
cd backend
# 激活你的虚拟环境 (如: conda activate tcm-rag)
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```
#### 前端 (Frontend)
```bash
cd frontend
npm install
npm run dev
```
