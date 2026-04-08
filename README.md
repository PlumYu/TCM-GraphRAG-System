# 🌿 TCM-GraphRAG-System (本草·循证)

> **基于 GraphRAG 的中医药可解释性智能诊疗系统**
>
> *Explainable TCM Intelligent Diagnosis System based on GraphRAG*

![Python](https://img.shields.io/badge/Python-3.10%2B-blue) ![FastAPI](https://img.shields.io/badge/Backend-FastAPI-green) ![Vue3](https://img.shields.io/badge/Frontend-Vue3-4FC08D) ![Neo4j](https://img.shields.io/badge/GraphDB-Neo4j-orange) ![LLM](https://img.shields.io/badge/AI-Qwen-purple) ![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)

## 📖 项目背景 (Background)

通用大模型（LLM）在中医药领域存在严重的“幻觉”问题，且缺乏严谨的医学依据。本项目利用权威中成药数据构建垂直领域的**双核驱动底座（MySQL + Neo4j 知识图谱）**，结合 **RAG（检索增强生成）** 技术，打造一个**可解释、有依据、安全**的中医药智能助手。

### ✨ 核心功能亮点
1. **循证医学双库检索**：拒绝 AI 瞎编，每一条建议均从 MySQL 获取精准说明，从 Neo4j 获取严谨关联。
2. **⚠️ 智能风控雷达**：内置“十八反/十九畏”检测引擎，若用户提问涉及配伍禁忌，系统将强制注入系统级红色警告。
3. **⚡ SSE 流式输出**：全面支持 Server-Sent Events，AI 助理“小元”的回答逐字渲染，彻底消除等待焦虑。
4. **拟人化多轮交互**：专属人设约束，原生支持 Markdown 高级排版（表格、代码、列表），具备高情商且防幻觉。

---

## 🛠 技术栈 (Tech Stack)

* **前端展示**: `Vue 3` + `Vite` + 原生 Fetch 流式解析 + `markdown-it` (高级渲染引擎)
* **后端核心**: Python, `FastAPI` (高性能异步框架) + SSE (`StreamingResponse`)
* **数据库架构**:
    * 关系型底座: `MySQL` (存储用户、中药字典、多会话历史记录) -> **ORM: SQLAlchemy 2.0 Async**
    * 图数据库底座: `Neo4j` (基于 Docker 容器化，存储药物与配伍禁忌复杂网络)
* **AI & LLM**: 阿里云通义千问 (Qwen) API 接入

---

## 🚀 快速启动手册 (Quick Start)

### 方式一：Docker 一键部署（推荐）

只需 3 步即可运行完整系统，无需手动安装 MySQL、Python、Node.js。

#### 前置要求：配置 Docker 镜像加速（国内网络必做）

国内直接拉取 Docker Hub 镜像可能超时，需先配置镜像加速器：

1. 打开 **Docker Desktop** → **Settings** → **Docker Engine**
2. 在 JSON 配置中添加 `registry-mirrors` 字段：

```json
{
  "registry-mirrors": [
    "https://docker.m.daocloud.io",
    "https://mirror.ccs.tencentyun.com",
    "https://hub-mirror.c.163.com"
  ]
}
```

3. 点击 **Apply & Restart**，等待 Docker 重启完成后再进行后续步骤。

#### Step 1: 准备环境变量
```bash
cp .env.example .env
# 编辑 .env，将 DASHSCOPE_API_KEY 替换为你的阿里云通义千问 API Key
```

#### Step 2: 一键启动
```bash
docker-compose up -d --build
```

首次启动时，后端容器会自动执行以下初始化操作（约需 2-3 分钟）：
1. 等待 MySQL 和 Neo4j 就绪
2. 创建数据库表结构
3. 导入中药说明书数据
4. 解析注意事项字段
5. 注入十八反/十九畏配伍禁忌
6. 同步 MySQL 数据到 Neo4j 图谱
7. 导入中医证候数据

#### Step 3: 访问系统
| 服务 | 地址 | 说明 |
|------|------|------|
| 前端界面 | http://localhost | Vue 3 应用 |
| 后端 API | http://localhost:8000/docs | FastAPI Swagger 文档 |
| Neo4j 图谱 | http://localhost:7474 | 账号 neo4j / tcm_password_123 |

#### 常用命令
```bash
# 查看所有服务状态
docker-compose ps

# 查看后端日志（含初始化进度）
docker-compose logs -f backend

# 停止所有服务
docker-compose down

# 停止并清除所有数据（重新初始化）
docker-compose down -v
```

---

### 方式二：本地开发模式

本项目采用 **Docker (Neo4j)** + **本地原生服务 (MySQL/Python/Node)** 的混合部署模式。请严格按照以下步骤初始化环境。

### Step 1: 环境与配置准备
1. 确保已安装 **Docker**, **Python 3.10+**, **Node.js 16+**。
2. 确保本地 MySQL 正在运行，并新建一个名为 `tcm_rag` 的空数据库。
3. 在 `backend` 目录下创建 `.env` 文件，写入以下配置：

```env
# 数据库配置 (本地 MySQL)
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=root
DB_NAME=tcm_rag

# 安全与 AI 接口
SECRET_KEY=tcm_rag_secret_key_AHUCM_20_CS1_PlumYu
DASHSCOPE_API_KEY=sk-123456789abcdef123456789abcdef1234567890（换为自己的Key）
```

### Step 2: 启动图谱数据库 (Docker)
在项目根目录下（包含 docker-compose.yml 的位置），拉起 Neo4j 容器：

```Bash
docker-compose up -d
```
启动后，可访问 http://localhost:7474 (账号: neo4j, 密码: tcm_password_123) 查看图谱可视化界面。

### Step 3: 数据初始化 (⚠️ 核心必做)
必须按顺序执行以下两个脚本，将原始数据与风控规则注入双库，否则 AI 无法进行检索与拦截。

```Bash
cd backend
```

#### 1. 注入中药基础说明书数据至 MySQL 和 Neo4j
```python
python scripts/init_db_data.py
```

#### 2. 注入“十八反十九畏”等配伍禁忌风险关系至 Neo4j & MySQL

```python
python scripts/import_risk_data.py
python sync_mysql_to_neo4j.py
```
### Step 4: 启动正式服务
🐍 启动后端 (Backend)
```Bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```
🌐 启动前端 (Frontend)
```Bash
cd frontend
npm install
npm run dev
```
启动成功后，浏览器访问 http://localhost:5173 即可体验。

📂 目录结构 (Directory Structure)
```Plaintext
TCM-GraphRAG-System/
├── docker-compose.yml     # 🐳 Docker 全服务编排（MySQL/Neo4j/Backend/Frontend）
├── .env.example           # 环境变量模板
├── backend/               # FastAPI 后端服务端
│   ├── Dockerfile         # 后端容器构建文件
│   ├── docker-entrypoint.sh # 容器启动入口（自动初始化）
│   ├── app/
│   │   ├── api/           # API 路由层 (chat.py, data.py)
│   │   ├── core/          # 核心安全与配置
│   │   ├── db/            # MySQL & Neo4j 连接配置
│   │   ├── models/        # 数据模型
│   │   └── services/      # 核心服务 (llm.py, graph_service.py)
│   ├── scripts/           # ⚠️ 初始化脚本存放目录
│   └── .env               # 环境变量配置
├── frontend/              # Vue 3 前端客户端
│   ├── Dockerfile         # 前端容器构建文件（多阶段构建）
│   ├── nginx.conf         # Nginx 反向代理配置
│   ├── src/
│   │   ├── api/           # 请求封装层 (chat.js, user.js)
│   │   ├── components/    # 独立封装组件
│   │   └── views/         # 页面视图 (ChatView, DataView)
│   └── package.json
└── README.md
```

项目截图：
<img width="2559" height="1245" alt="image" src="https://github.com/user-attachments/assets/9a3bb449-b9ab-417e-a75a-b5cb3281399f" />
<img width="2559" height="1243" alt="253cd46e95a2b9553d4181efd73c00ba" src="https://github.com/user-attachments/assets/f511aac5-a897-427a-9194-df3891e664d8" />
<img width="2559" height="1248" alt="image" src="https://github.com/user-attachments/assets/b9cea24b-1a30-4b4e-8a1b-444f9adb6985" />
