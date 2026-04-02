# Phase 1: Foundation - Context

**Gathered:** 2026-04-02
**Status:** Ready for planning

<domain>
## Phase Boundary

后端基础设施重构：ORM 迁移（SQLAlchemy → Tortoise）、LLM 抽象层（多模型切换）、集中配置（Neo4j/LLM 参数统一）、包管理（uv + pyproject.toml）、结构化日志。所有下游 Phase 都依赖此基础设施。

</domain>

<decisions>
## Implementation Decisions

### ORM 迁移策略
- **D-01:** 使用 Aerich 作为 Tortoise ORM 的迁移工具（类似 Alembic，支持版本管理）
- **D-02:** 原地映射现有 MySQL 表，不做结构变更或数据迁移（零数据丢失风险）
- **D-03:** 一次性替换所有 SQLAlchemy 模型（User/Drug/ChatHistory/RiskRule）到 Tortoise，单 commit 切换
- **D-04:** 使用 `await Tortoise.init()` 直接初始化，不使用 `register_tortoise`（避免 lifespan 竞态条件，STATE.md 已标记风险）

### LLM 抽象层设计
- **D-05:** 使用 langchain-openai 的 ChatOpenAI 统一封装所有模型调用（OpenAI 兼容接口：base_url + api_key）
- **D-06:** Provider 切换通过 .env 环境变量控制（LLM_PROVIDER=qwen|glm|deepseek），全局级别，重启服务生效
- **D-07:** 一次性统一所有 LLM 调用，清理现有 dashscope 直接调用（Generation.call）

### 结构化日志方案
- **D-08:** 使用 stdlib logging + extra 字段实现结构化日志（符合用户 CLAUDE.md 规范）
- **D-09:** 双模式输出：开发环境 text（可读），生产环境 JSON（LOG_FORMAT=json|text 控制）
- **D-10:** 全量替换现有 20+ 处 emoji print 语句为 logger 调用

### 配置统一范围
- **D-11:** 单 Settings 类集中所有配置（MySQL/Neo4j/LLM），不拆分多个 Settings 类
- **D-12:** 仅后端范围，前端配置属于 Phase 6

### Claude's Discretion
以下细节由 planner/researcher 决定：
- Aerich 初始化和首次迁移的具体命令流程
- ChatOpenAI 流式/非流式调用的统一封装方式
- logging JsonFormatter 的具体实现
- .env 变量命名规范（建议：NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, LLM_PROVIDER, LLM_API_KEY, LLM_BASE_URL, LLM_MODEL_NAME）

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project Context
- `.planning/PROJECT.md` — 项目愿景、约束、核心决策表
- `.planning/REQUIREMENTS.md` — FOUN-01~05 详细需求定义
- `.planning/STATE.md` — 已标记风险：ORM lifespan 竞态条件、Phase 2 embedding 模型 benchmark

### Codebase Analysis
- `.planning/codebase/STACK.md` — 现有技术栈（SQLAlchemy 2.0.48, langchain-openai 2.29.0, dashscope）
- `.planning/codebase/CONVENTIONS.md` — 命名规范、import 组织、async 模式

### Existing Code (关键文件)
- `backend/app/core/config.py` — 现有 Settings 类结构
- `backend/app/db/session.py` — SQLAlchemy engine/session 设置
- `backend/app/main.py` — lifespan 函数、表结构初始化
- `backend/app/services/llm.py` — dashscope 直接调用（需清理）
- `backend/app/agent/nodes.py` — Neo4j 硬编码连接参数、ChatOpenAI 调用
- `backend/app/services/graph_service.py` — Neo4j 硬编码连接参数
- `backend/app/models/*.py` — SQLAlchemy 模型定义（User, Drug, ChatHistory）

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `Settings` 类（config.py）：已有 pydantic-settings BaseSettings，可扩展 Neo4j/LLM 配置
- 模型文件（models/*.py）：现有 SQLAlchemy Mapped 类型标注可参考字段定义

### Established Patterns
- FastAPI lifespan：`@asynccontextmanager` + `engine.begin()` 模式，需改为 `Tortoise.init()`
- `get_db()` 依赖注入：AsyncSession yield 模式，需改为 Tortoise `get_connection()`
- `.env` 加载：已有 `SettingsConfigDict(env_file=".env")` 模式，扩展即可

### Integration Points
- `main.py` lifespan：初始化入口
- `deps.py`：数据库 session 注入
- 所有 routers/services：使用 `get_db()` 获取 session

### Hardcoded to Remove
- `nodes.py`: NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD 约第 20-25 行
- `graph_service.py`: 同上（重复维护）

</code_context>

<specifics>
## Specific Ideas

无特定 UI/UX 想法 — 本 Phase 纯后端基础设施，无用户可见变化。

</specifics>

<deferred>
## Deferred Ideas

None — 讨论保持在 Phase 范围内。

</deferred>

---
*Phase: 01-foundation*
*Context gathered: 2026-04-02*