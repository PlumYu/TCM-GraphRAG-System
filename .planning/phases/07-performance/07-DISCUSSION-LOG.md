# Phase 7: 性能优化 - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-07
**Phase:** 07-性能优化
**Areas discussed:** Neo4j 异步迁移策略, N+1 查询优化方式, 进度条关闭方式

---

## Neo4j 异步迁移策略

### Q1: 迁移方式

| Option | Description | Selected |
|--------|-------------|----------|
| 原地迁移 (推荐) | 保留 TCMGraphService 类，把 GraphDatabase.driver 改为 AsyncGraphDatabase.driver，方法加 async，session 改为 async with，对下游调用方透明 | ✓ |
| 新建异步类 + 并存 | 新建 AsyncTCMGraphService 类，保留老类作为 fallback，透明切换 | |

**User's choice:** 原地迁移
**Notes:** 所有下游调用方已在 async 函数中，原地迁移最简洁

### Q2: DI 集成

| Option | Description | Selected |
|--------|-------------|----------|
| 对齐 DI 模式 (推荐) | 跟 Phase 5 VectorService 一样，放到 app.state 里，通过 get_service() 获取，并在 lifespan 中 close() | ✓ |
| 保持模块单例 | 保持现有的模块级单例（tcm_graph = TCMGraphService()），只改异步 | |

**User's choice:** 对齐 DI 模式
**Notes:** 与 Phase 5 建立的 DI 模式保持一致

### Q3: retry 装饰器

| Option | Description | Selected |
|--------|-------------|----------|
| tenacity 不变 (推荐) | 继续用 tenacity，异步函数兼容，不用换库 | ✓ |
| 内置 retry | 改用 neo4j 内置的 retry 机制 | |

**User's choice:** tenacity 不变
**Notes:** tenacity 原生支持异步函数

### Q4: 关闭连接

| Option | Description | Selected |
|--------|-------------|----------|
| lifespan 中 close (推荐) | 在 lifespan shutdown 中调用 await driver.close()，确保连接池干净释放 | ✓ |
| __del__ 关闭 | 在 TCMGraphService.__del__ 中关闭 | |

**User's choice:** lifespan 中 close
**Notes:** 与现有 lifespan 生命周期管理模式一致

---

## N+1 查询优化方式

### Q1: SQL 优化方式

| Option | Description | Selected |
|--------|-------------|----------|
| ORM group_by (推荐) | Tortoise ORM 支持 .group_by() + annotate()，用 Max(created_at) + Min(content) 一条查询完成 | ✓ |
| 原生 SQL 窗口函数 | 直接写 SQL 窗口函数 ROW_NUMBER() OVER(PARTITION BY session_id ORDER BY created_at)，通过 Tortoise raw() 执行 | |

**User's choice:** ORM group_by
**Notes:** 优先使用 ORM 抽象，减少数据库方言耦合

### Q2: 标题逻辑

| Option | Description | Selected |
|--------|-------------|----------|
| 优先 session_title (推荐) | 带用户自定义标题的会话使用自定义标题，其余用第一条消息截断 | ✓ |
| 保持现有截断逻辑 | 始终用第一条 user 消息截断 15 字符，保持现有行为 | |

**User's choice:** 优先 session_title
**Notes:** ChatHistory 模型已有 session_title 字段，应当利用

---

## 进度条关闭方式

### Q1: 控制方式

| Option | Description | Selected |
|--------|-------------|----------|
| 环境变量控制 (推荐) | 添加 SHOW_EMBEDDING_PROGRESS 环境变量（默认 False），开发环境可在 .env 中设为 True | ✓ |
| 直接改 False | 直接改为 show_progress_bar=False，不可配置，简单干脆 | |

**User's choice:** 环境变量控制
**Notes:** 生产环境默认关闭，开发环境可选开启

---

## Claude's Discretion

- Neo4j 异步迁移中下游调用方的具体 await 适配方式
- Tortoise ORM annotate 的具体写法（Max/Min/Subquery 选择）
- config.py 中 SHOW_EMBEDDING_PROGRESS 字段的命名和类型定义

## Deferred Ideas

None — discussion stayed within phase scope
