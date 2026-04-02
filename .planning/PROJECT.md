# TCM-GraphRAG-System v2

## What This Is

基于 GraphRAG 的中医药可解释性智能诊疗系统的全面架构重构。将现有的固定 LangGraph 流水线升级为 ReAct Agent 架构，集成 Mem0 持久化记忆、向量+图谱混合检索、Function Call 工具调用和多模型支持，前后端全面重做，目标是做成一个完整的对外产品。

## Core Value

用户能通过自然对话获得有知识图谱依据的中医药建议，AI 能记住用户体质和历史偏好，自主调用工具（查药、查禁忌、查体质），给出可解释、可溯源的回答。

## Requirements

### Validated

<!-- 现有代码库已实现的能力 -->

- ✓ JWT 用户认证（注册/登录/token 验证） — existing
- ✓ 中药知识图谱存储（Drug/Ingredient/Symptom 节点，CONTAINS/TREATS/CONFLICTS_WITH 关系） — existing
- ✓ 三分支意图路由（闲聊/追问澄清/专业问药） — existing
- ✓ LLM 结构化输出提取中医实体 — existing
- ✓ Neo4j Cypher 查询知识图谱 — existing
- ✓ 十八反/十九畏配伍禁忌检测 — existing
- ✓ SSE 流式回答推送 — existing
- ✓ 用户体质测评系统（极速9题/专业60题） — existing
- ✓ 体质个性化推荐（基于 constitutions JSON 字段） — existing
- ✓ 对话历史持久化（MySQL，session 隔离） — existing
- ✓ 中药数据导入脚本（说明书 → MySQL + Neo4j） — existing
- ✓ 防幻觉 Prompt（LLM 仅基于图谱检索结果回答） — existing

### Active

<!-- 本次重构目标 -->

- [ ] ReAct Agent 架构（替换固定 LangGraph 流水线）
- [ ] Function Call 工具调用（查药、查禁忌、查体质、查症状等工具）
- [ ] Mem0 持久化记忆系统（用户体质、历史偏好、对话上下文）
- [ ] 向量 + 图谱混合检索（向量库 + Neo4j 联合召回）
- [ ] 前端全新 UI 设计（专业产品级界面）
- [ ] 前端状态管理（Pinia）
- [ ] 用户管理系统完善

### Validated in Phase 1

<!-- Phase 1 - Foundation 完成的迁移 -->

- [x] ORM 迁移（SQLAlchemy → Tortoise ORM） — Phase 1
- [x] 包管理迁移（requirements.txt → pyproject.toml + uv） — Phase 1
- [x] 多模型支持（LLMService abstraction with Qwen/GLM/DeepSeek） — Phase 1
- [x] Neo4j 配置集中化（Settings class） — Phase 1
- [x] 结构化日志（logging.py with JSON/text modes） — Phase 1
- [x] 测试框架（pytest + fixtures） — Phase 1

### Validated in Phase 5

<!-- Phase 5 - API + SSE Protocol 完成的能力 -->

- [x] SSE 事件类型系统（SSEEventType enum: agent_start, tool_call, tool_result, content, conflict_warning, done, error） — Phase 5
- [x] 终端事件保证（try/except/else 模式确保 done/error 必定发出） — Phase 5
- [x] 工具调用事件流（tool_call → tool_result 序列） — Phase 5
- [x] 冲突警告结构化事件（conflict_warning with severity, pairs, reasons） — Phase 5
- [x] astream(version="v2") 流式集成 — Phase 5
- [x] Pydantic 事件模型（Swagger UI 文档支持） — Phase 5

### Out of Scope

- 移动端 App — 先做好 Web 端
- 实时视频/语音问诊 — 复杂度过高，不在本次范围
- 多语言支持 — 中医领域以中文为主
- 自建 LLM 微调 — 使用云端 API 调用即可

## Context

**现有代码库状态：**
- 后端：FastAPI + Tortoise ORM + LangGraph + Neo4j，已有完整的 Agent 流水线
- 前端：Vue 3 + Vite，无状态管理库，组件内管理状态
- 数据库：MySQL（用户/中药/历史/风控）+ Neo4j 5.15.0（知识图谱）
- LLM：通义千问 Qwen 为主，支持 GLM/DeepSeek 切换（LLMService abstraction）
- 已有中药数据导入脚本和配伍禁忌规则数据
- 测试框架：pytest + pytest-asyncio
- 包管理：uv + pyproject.toml

**已知问题（已解决）：**
- ~~Neo4j 连接参数在 `nodes.py` 和 `graph_service.py` 中各硬编码一份~~ → 已集中到 Settings
- ~~无持久化记忆，每次对话都要重新问~~ → Phase 2 目标
- ~~日志用 print 而非结构化 logging~~ → 已替换为结构化 logging
- ~~缺少测试框架~~ → 已添加 pytest scaffold

## Constraints

- **包管理**: uv + pyproject.toml — 用户习惯
- **后端框架**: FastAPI + LangChain + LangGraph — 保持不变
- **前端框架**: Vue 3 — 保持不变
- **记忆系统**: Mem0 — 已确定
- **ORM**: Tortoise ORM — 替换 SQLAlchemy
- **LLM API**: 通义千问为主，需支持多模型切换
- **数据库**: MySQL + Neo4j 保留，新增向量库

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| 使用 ReAct 范式替换固定流水线 | 现有三分支路由不够灵活，无法应对复杂多步推理场景 | — Pending |
| 选择 Mem0 做记忆系统 | API 友好，支持持久化和检索，生态成熟 | — Pending |
| 新增向量库做混合检索 | 纯 Cypher 模糊匹配召回不稳定，向量语义检索补充 | — Pending |
| Tortoise ORM 替换 SQLAlchemy | 用户偏好，更适合 async FastAPI 场景 | ✓ Complete - Phase 1 |
| 前端全面重做 UI | 现有 UI 不够产品级，需要专业界面 | — Pending |
| uv 管理依赖 | 用户习惯，速度快 | ✓ Complete - Phase 1 |
| 支持多模型切换 | 不绑定单一供应商，灵活选择 | ✓ Complete - Phase 1 |
| Neo4j 配置集中到 Settings | 消除硬编码凭证，统一配置管理 | ✓ Complete - Phase 1 |
| 结构化日志 with JSON/text modes | 生产环境调试和审计需求 | ✓ Complete - Phase 1 |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd:transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd:complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-04-02 after Phase 1 (Foundation) completion*
