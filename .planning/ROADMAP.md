# Roadmap: TCM-GraphRAG-System

## Milestones

- ✅ **v2.0 Production Quality** — Phases 1-4 (shipped 2026-04-06)
- ✅ **v2.1 技术债清理与生产加固** — Phases 5-10 (completed 2026-04-09)

## Phases

<details>
<summary>✅ v2.0 Production Quality (Phases 1-4) — SHIPPED 2026-04-06</summary>

- [x] Phase 1: Stability & Architecture Hardening (5/5 plans) — completed 2026-04-04
- [x] Phase 2: Retrieval Quality & Observability (5/5 plans) — completed 2026-04-05
- [x] Phase 3: Knowledge Management Pipeline (5/5 plans) — completed 2026-04-05
- [x] Phase 4: Multi-Model LLM & Multimodal (6/6 plans) — completed 2026-04-06

Full details: [milestones/v2.0-ROADMAP.md](milestones/v2.0-ROADMAP.md)

</details>

### ✅ v2.1 技术债清理与生产加固 (Completed 2026-04-09)

**Milestone Goal:** 清理 v2.0 积累的技术债、修复已知 bug、加固安全性、提升测试覆盖率，为 v3.0 功能迭代和生产上线扫清障碍。

- [x] **Phase 5: Bug 修复与死代码清理** - 修复 6 个已知 bug，移除 Legacy graph 等死代码，建立稳定基线
- [x] **Phase 6: 安全加固与依赖升级** - CORS/密码/端口/JWT 安全修复，MySQL 5.7 → 8.4 升级
- [x] **Phase 7: 性能优化** - Neo4j 异步驱动、N+1 查询修复、嵌入模型加载优化
- [x] **Phase 8: 测试补充** - Agent 集成测试、体质评分测试、会话端点测试 (completed 2026-04-08)
- [x] **Phase 9: chat.py 集成修复与非流式端点清理** - AgentState 字段补全、非流式端点移除、ORM 默认值清理
- [x] **Phase 10: 预存测试修复** - 修复英文药名导致的测试失败 (completed 2026-04-08)

## Phase Details

### Phase 5: Bug 修复与死代码清理
**Goal**: 修复所有已知 bug 并移除死代码，使代码库达到干净、可信赖的基线状态
**Depends on**: Nothing (v2.1 first phase)
**Requirements**: BUG-01, BUG-02, BUG-03, BUG-04, BUG-05, BUG-06, CLEAN-01, CLEAN-02, CLEAN-03
**Success Criteria** (what must be TRUE):
  1. SSE 流在任何异常路径都发送 `done` 事件，前端 `isStreaming` 不再卡死
  2. 后端拒绝不带 UUID 的 `session_id`，`session_id=default` 不再出现在数据库中
  3. 代码库中不存在 `build_tcm_graph`、`route_triage`、`extract_entities` 等 Legacy graph 函数
  4. VectorService 全局只有一个实例（DI 管理），系统提示词通过 `prompts.py` 共享构建
  5. `pytest tests/` 中原有的 4 项 deferred-items 测试全部通过（BUG-03 ~ BUG-06）
**Plans:** 2 plans

Plans:
- [x] 05-01-PLAN.md — 语法修复、死代码清理、测试修复（BUG-06, BUG-03~05, CLEAN-01 残留）
- [x] 05-02-PLAN.md — session_id 必传参数、提示词统一（BUG-02, CLEAN-03）

### Phase 6: 安全加固与依赖升级
**Goal**: 消除安全隐患并将关键依赖升级到受支持版本
**Depends on**: Phase 5
**Requirements**: SEC-01, SEC-02, SEC-03, SEC-04, SEC-05, DEP-01
**Success Criteria** (what must be TRUE):
  1. CORS `allow_origins` 从环境变量读取白名单，生产环境不再允许 `*`
  2. 注册接口拒绝少于 8 位的密码并返回明确错误信息
  3. Docker Compose 中数据库端口绑定 `127.0.0.1`，外部网络无法直连数据库
  4. JWT 编解码使用 PyJWT 库，`python-jose` 已从 `pyproject.toml` 移除；config.py 不含硬编码默认密码
  5. MySQL 容器运行 8.4 版本，现有数据正常读写
**Plans:** 2 plans

Plans:
- [x] 06-01-PLAN.md — CORS 白名单、JWT 库迁移 (python-jose -> PyJWT)、硬编码密码移除（SEC-01, SEC-04, SEC-05）
- [x] 06-02-PLAN.md — 密码强度校验、Docker 端口绑定、MySQL 8.4 升级（SEC-02, SEC-03, DEP-01）

### Phase 7: 性能优化
**Goal**: 消除已知性能瓶颈，异步化阻塞调用，减少不必要的资源消耗
**Depends on**: Phase 6
**Requirements**: PERF-01, PERF-02, PERF-03
**Success Criteria** (what must be TRUE):
  1. Neo4j 所有查询通过 `AsyncGraphDatabase` 异步驱动执行，不再阻塞事件循环
  2. `get_chat_sessions` 接口只执行一条 SQL（窗口函数或子查询），不产生 N+1 查询
  3. 生产环境启动时 SentenceTransformer 不显示进度条（`show_progress_bar=False`）
**Plans:** 2 plans

Plans:
- [x] 07-01-PLAN.md — Neo4j AsyncGraphDatabase 异步迁移 + 全部下游调用方适配 + 测试迁移（PERF-01）
- [x] 07-02-PLAN.md — N+1 会话查询优化 (group_by) + 嵌入进度条配置化（PERF-02, PERF-03）

### Phase 8: 测试补充
**Goal**: 补充关键路径的测试覆盖，确保清理和优化后的代码行为可验证
**Depends on**: Phase 7
**Requirements**: TEST-01, TEST-02, TEST-03
**Success Criteria** (what must be TRUE):
  1. ReAct Agent 集成测试覆盖完整流程：mock 工具调用 → conflict guard 触发 → SSE 事件序列验证
  2. 体质评分测试覆盖 60 题专业模式和 9 题简版，9 种体质类型均有断言
  3. 会话端点测试覆盖列表/重命名/删除操作，且验证用户间权限隔离
**Plans:** 2/2 plans complete

Plans:
- [x] 08-01-PLAN.md — 体质评分纯函数抽取 + 边界值单元测试（TEST-02）
- [x] 08-02-PLAN.md — ReAct Agent 集成测试扩展 + 会话端点测试（TEST-01, TEST-03）

### Phase 9: chat.py 集成修复与非流式端点清理
**Goal**: 修复 chat.py 中审计发现的预存集成问题，移除已废弃的非流式端点，清理 ORM 默认值残留
**Depends on**: Phase 8
**Requirements**: GAP-01, GAP-02, GAP-03, GAP-04
**Gap Closure**: Closes INT-01, INT-02, INT-03 from v2.1 audit
**Success Criteria** (what must be TRUE):
  1. `initial_state` 包含 `user_id`/`metrics`/`model_tier`，与 AgentState 定义完全一致
  2. 非流式端点 `POST /api/chat` 已移除，`call_qwen_multi_turn` 导入不存在
  3. `ChatHistory.session_id` 字段无 `default="default"` 默认值
  4. `test_session_endpoints.py` 无 pre-import patch hack
  5. `ruff check` 无 F841 未使用变量警告
**Plans:** 2 plans

Plans:
- [x] 09-01-PLAN.md — initial_state 补齐 + 非流式端点移除 + 测试 hack 清理 + F841 修复（GAP-01, GAP-02, GAP-04）
- [x] 09-02-PLAN.md — ORM 默认值移除 + Aerich 迁移配置（GAP-03）

### Phase 10: 预存测试修复
**Goal**: 修复审计发现的 2 个预存测试失败，确保所有测试通过
**Depends on**: Phase 9
**Requirements**: GAP-05
**Gap Closure**: Closes tech debt from v2.1 audit
**Success Criteria** (what must be TRUE):
  1. `test_multi_entity_query_resolves_via_react` 使用中文药名并通过
  2. `test_state_guard_blocks_without_conflict_check` 使用中文药名并通过
  3. `pytest tests/` 全部通过（无预存失败）
**Plans:** 1/1 (complete)

Plans:
- [x] 10-01-PLAN.md — 修复英文药名 + async mock 模式（GAP-05）

## Progress

**Execution Order:**
Phases execute in numeric order: 5 → 6 → 7 → 8 → 9 → 10

| Phase | Milestone | Plans Complete | Status | Completed |
|-------|-----------|----------------|--------|-----------|
| 1. Stability & Architecture Hardening | v2.0 | 5/5 | Complete | 2026-04-04 |
| 2. Retrieval Quality & Observability | v2.0 | 5/5 | Complete | 2026-04-05 |
| 3. Knowledge Management Pipeline | v2.0 | 5/5 | Complete | 2026-04-05 |
| 4. Multi-Model LLM & Multimodal | v2.0 | 6/6 | Complete | 2026-04-06 |
| 5. Bug 修复与死代码清理 | v2.1 | 2/2 | Complete | 2026-04-06 |
| 6. 安全加固与依赖升级 | v2.1 | 2/2 | Complete | 2026-04-07 |
| 7. 性能优化 | v2.1 | 2/2 | Complete | 2026-04-08 |
| 8. 测试补充 | v2.1 | 2/2 | Complete | 2026-04-08 |
| 9. chat.py 集成修复与非流式端点清理 | v2.1 | 2/2 | Complete | 2026-04-08 |
| 10. 预存测试修复 | v2.1 | 1/1 | Complete | 2026-04-08 |
