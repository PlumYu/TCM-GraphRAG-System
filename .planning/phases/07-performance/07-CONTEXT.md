# Phase 7: 性能优化 - Context

**Gathered:** 2026-04-07
**Status:** Ready for planning

<domain>
## Phase Boundary

消除已知性能瓶颈：Neo4j 同步驱动迁移为异步驱动、N+1 会话查询优化为单条 SQL、生产环境关闭嵌入模型进度条。三个需求（PERF-01、PERF-02、PERF-03），不含新功能。

</domain>

<decisions>
## Implementation Decisions

### Neo4j 异步驱动迁移 (PERF-01)
- **D-01:** 原地迁移 `TCMGraphService` — `GraphDatabase.driver` 改为 `AsyncGraphDatabase.driver`，7 个方法全部加 `async`，`with self.driver.session()` 改为 `async with self.driver.session()`。不新建类。
- **D-02:** 对齐 DI 模式 — 与 Phase 5 VectorService 一致，放到 `app.state` 中，通过 `get_service()` 获取，移除模块级单例。
- **D-03:** tenacity retry 装饰器保持不变 — tenacity 原生支持异步函数，不需要换库或改装饰器逻辑。
- **D-04:** 在 FastAPI lifespan shutdown 中调用 `await driver.close()`，确保异步连接池干净释放。

### N+1 会话查询优化 (PERF-02)
- **D-05:** 使用 Tortoise ORM `.group_by()` + `annotate()` 改写 `get_chat_sessions`，一条查询完成 session 分组和标题/时间提取，替代当前「查所有消息 + Python 去重」。
- **D-06:** 标题逻辑优先使用 `session_title` 字段（ChatHistory 模型已有此字段），无自定义标题时 fallback 到第一条消息截断 15 字符。

### 嵌入模型进度条 (PERF-03)
- **D-07:** 添加 `SHOW_EMBEDDING_PROGRESS` 环境变量到 config.py Settings 类，默认值 `False`。`vector_service.py` 中 `embed_texts()` 的 `show_progress_bar` 参数从硬编码改为读取此配置。开发环境可在 `.env` 中设为 `True`。

### Claude's Discretion
- Neo4j 异步迁移中下游调用方（tools/*.py、routers/graph.py）的具体 await 适配方式
- Tortoise ORM annotate 的具体写法（Max/Min/Subquery 选择）
- config.py 中 SHOW_EMBEDDING_PROGRESS 字段的命名和类型定义

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 性能需求
- `.planning/REQUIREMENTS.md` — PERF-01、PERF-02、PERF-03 需求定义和成功标准
- `.planning/codebase/CONCERNS.md` — Performance 章节：Neo4j 同步阻塞、N+1 查询、show_progress_bar 问题详述

### Neo4j 异步化核心文件
- `backend/app/services/graph_service.py` — 完整文件需改写：`GraphDatabase` → `AsyncGraphDatabase`，7 个方法同步→异步
- `backend/app/tools/drug_tools.py` — 下游调用方，需 await graph_service 方法
- `backend/app/tools/retrieval_tools.py` — 下游调用方，需 await graph_service 方法
- `backend/app/routers/graph.py` — 下游调用方，调用 `get_visual_graph`
- `backend/app/main.py` — lifespan 中初始化和关闭 AsyncGraphDatabase driver

### N+1 查询核心文件
- `backend/app/routers/chat.py` — `get_chat_sessions` 函数 (line 307-327)，需改写为 ORM group_by
- `backend/app/models/history.py` — ChatHistory 模型定义，确认 session_title 字段

### 进度条核心文件
- `backend/app/services/vector_service.py` — `embed_texts()` 中 `show_progress_bar=True` (line 124)
- `backend/app/core/config.py` — 添加 `SHOW_EMBEDDING_PROGRESS` 字段

### DI 模式参考
- `backend/app/deps.py` — 现有 DI 辅助函数模式

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `app.state` + `get_service()` DI 模式 — Phase 5 已为 VectorService 建立，Neo4j 服务直接复用
- tenacity `_neo4j_retry` 装饰器 — 已配置好重试策略，异步兼容无需修改
- `pydantic-settings` Settings 类 — 新增配置字段只需加属性，自动从 `.env` 读取

### Established Patterns
- 服务初始化在 `main.py` lifespan 中完成（Tortoise ORM、VectorService）
- 配置字段命名风格：`UPPER_SNAKE_CASE`（如 `CORS_ORIGINS`、`ACCESS_TOKEN_EXPIRE_HOURS`）
- 可选配置有默认值（如 `QDRANT_HOST: str = "localhost"`），必填配置无默认值

### Integration Points
- `graph_service.py` 被 `drug_tools.py`（3 个工具函数）、`retrieval_tools.py`、`routers/graph.py` 调用
- `chat.py` 的 `get_chat_sessions` 是独立端点，修改不影响其他端点
- `vector_service.py` 的 `embed_texts` 被 `hybrid_retrieval.py` 和数据导入脚本调用

</code_context>

<specifics>
## Specific Ideas

No specific requirements — open to standard approaches

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 07-performance*
*Context gathered: 2026-04-07*
