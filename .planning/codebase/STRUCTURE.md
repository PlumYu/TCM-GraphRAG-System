# STRUCTURE.md — Directory Layout & Key Locations

## Top-Level Structure

```
TCM-GraphRAG-System/
├── backend/                    # FastAPI 后端服务
│   ├── app/                    # 主应用包
│   │   ├── agent/              # LangGraph 工作流（意图分流 + 实体提取 + 图谱检索）
│   │   ├── core/               # 配置（Pydantic Settings）和安全（JWT/bcrypt）
│   │   ├── db/                 # SQLAlchemy async engine/session 工厂
│   │   ├── models/             # ORM 模型（User, Drug, ChatHistory）
│   │   ├── routers/            # API 路由（auth, chat, drugs, graph, user）
│   │   ├── schemas/            # Pydantic 请求/响应 schema
│   │   ├── services/           # 业务逻辑（LLM 调用, Neo4j 图谱服务）
│   │   ├── deps.py             # 依赖注入（get_current_user）
│   │   └── main.py             # FastAPI 入口 + lifespan 管理
│   ├── scripts/                # 数据初始化脚本
│   │   ├── init_db_data.py     # 中药说明书数据注入 MySQL + Neo4j
│   │   ├── import_risk_data.py # 配伍禁忌规则注入
│   │   └── inspect_data.py     # 数据检查工具
│   ├── sync_mysql_to_neo4j.py  # MySQL -> Neo4j 数据同步
│   ├── requirements.txt        # Python 依赖
│   └── .env                    # 环境变量（不提交）
│
├── frontend/                   # Vue 3 前端
│   ├── src/
│   │   ├── api/                # Axios 请求封装（chat.js, graph.js, user.js）
│   │   ├── components/         # 通用组件（Button, Input, MarkdownRenderer）
│   │   ├── views/              # 页面视图（Chat, Graph, ConstitutionTest, Login...）
│   │   ├── layout/             # 布局组件（MainLayout.vue）
│   │   ├── router/             # Vue Router 配置
│   │   ├── utils/              # 工具函数（request.js, message.js, tcmQuestions.js）
│   │   ├── App.vue             # 根组件
│   │   └── main.js             # Vue 应用入口
│   ├── public/                 # 静态资源
│   ├── vite.config.js          # Vite 配置（含 /api 代理）
│   └── package.json            # Node.js 依赖
│
├── docker-compose.yml          # Neo4j 5.15.0 容器编排
├── neo4j_data/                 # Neo4j 持久化数据卷（gitignored）
├── CLAUDE.md                   # Claude Code 项目指引
└── README.md                   # 项目文档
```

## Key Entry Points

| 入口 | 文件 | 说明 |
|------|------|------|
| 后端启动 | `backend/app/main.py` | FastAPI app 实例，lifespan 自动建表 |
| Agent 工作流 | `backend/app/agent/graph.py` | `build_tcm_graph()` 构建 StateGraph |
| 前端启动 | `frontend/src/main.js` | Vue 3 app 挂载 |
| 数据初始化 | `backend/scripts/init_db_data.py` | 首次部署必须执行 |

## Naming Conventions

### Backend (Python)
- **路由文件**: `routers/<resource>.py`，每个文件一个 `APIRouter()`
- **模型文件**: `models/<entity>.py`，SQLAlchemy 声明式模型
- **服务文件**: `services/<domain>.py`，业务逻辑封装
- **Agent 节点**: `agent/nodes.py` 中定义函数式节点，`agent/graph.py` 中编排

### Frontend (JavaScript)
- **页面视图**: `views/<Name>.vue`，PascalCase
- **通用组件**: `components/<Name>.vue`，PascalCase
- **API 封装**: `api/<resource>.js`，camelCase
- **工具函数**: `utils/<name>.js`，camelCase

## Configuration Locations

| 配置项 | 文件 | 加载方式 |
|--------|------|----------|
| MySQL 连接 | `backend/.env` | Pydantic `Settings` via `config.py` |
| Neo4j 连接 | `backend/app/agent/nodes.py` + `services/graph_service.py` | 硬编码 + `os.getenv` |
| JWT 密钥 | `backend/.env` → `SECRET_KEY` | Pydantic `Settings` |
| LLM API Key | `backend/.env` → `DASHSCOPE_API_KEY` | `os.getenv` in `nodes.py` |
| 前端代理 | `frontend/vite.config.js` | `/api` → `http://127.0.0.1:8000` |
| Neo4j Docker | `docker-compose.yml` | 端口 7474/7687，密码 `tcm_password_123` |

## Data Files & Scripts

| 脚本 | 输入 | 输出目标 |
|------|------|----------|
| `scripts/init_db_data.py` | 内嵌/外部中药数据 | MySQL `drugs` 表 + Neo4j `Drug`/`Ingredient`/`Symptom` 节点 |
| `scripts/import_risk_data.py` | 十八反/十九畏规则 | Neo4j `CONFLICTS_WITH` 关系 + MySQL |
| `sync_mysql_to_neo4j.py` | MySQL `drugs` 表 | Neo4j 节点和关系同步 |
