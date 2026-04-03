# TCM-GraphRAG-System v1.0

## What This Is

基于 GraphRAG 的中医药可解释性智能诊疗系统。通过双数据库架构（MySQL + Neo4j 知识图谱）消除 LLM 幻觉，提供有依据的中药推荐，内置"十八反/十九畏"配伍禁忌检测，集成用户记忆系统实现个性化回答。

## Core Value

用户能通过自然对话获得有知识图谱依据的中医药建议，AI 能记住用户体质和历史偏好，自主调用工具（查药、查禁忌、查体质），给出可解释、可溯源的回答。

## Requirements

### Validated

- [x] JWT 用户认证（注册/登录/token 验证） — existing
- [x] 中药知识图谱存储（Drug/Ingredient/Symptom 节点，CONTAINS/TREATS/CONFLICTS_WITH 关系） — existing
- [x] 三分支意图路由（闲聊/追问澄清/专业问药） — existing
- [x] LLM 结构化输出提取中医实体 — existing
- [x] Neo4j Cypher 查询知识图谱 — existing
- [x] 十八反/十九畏配伍禁忌检测 — existing
- [x] SSE 流式回答推送 — Phase 5
- [x] 用户体质测评系统（极速9题/专业60题） — existing
- [x] 体质个性化推荐（基于 constitutions JSON 字段） — existing
- [x] 对话历史持久化（MySQL，session 隔离） — existing
- [x] 中药数据导入脚本（说明书 → MySQL + Neo4j） — existing
- [x] 防幻觉 Prompt（LLM 仅基于图谱检索结果回答） — existing
- [x] ORM 迁移（SQLAlchemy → Tortoise ORM） — Phase 1
- [x] 包管理迁移（requirements.txt → pyproject.toml + uv） — Phase 1
- [x] 多模型支持（LLMService abstraction with Qwen/GLM/DeepSeek） — Phase 1
- [x] Neo4j 配置集中化（Settings class） — Phase 1
- [x] 结构化日志（logging.py with JSON/text modes） — Phase 1
- [x] 向量存储（Qdrant 集成 Neo4j） — Phase 2
- [x] TCM 同义词语义检索（BGE 嵌入） — Phase 2
- [x] Agent 工具定义（search_drug, get_user_info, hybrid_search, detect_conflict） — Phase 3
- [x] 混合检索（向量 + 图谱 RRF 融合） — Phase 3
- [x] ReAct Agent 架构 — Phase 4
- [x] Mem0 用户记忆系统 — Phase 4
- [x] SSE 事件类型系统（agent_start, tool_call, tool_result, content, conflict_warning, done, error） — Phase 5
- [x] Pinia 状态管理（authStore, chatStore） — Phase 6
- [x] Element Plus + Tailwind CSS UI — Phase 6
- [x] SSE 流式组件（useSSEStream composable） — Phase 6
- [x] 冲突警告卡片（ConflictWarningCard with severity styling） — Phase 6
- [x] Session 管理（rename/delete with confirmation） — Phase 6
- [x] Profile 页面（体质档案展示） — Phase 6
- [x] Memories 页面（记忆管理 + 删除） — Phase 6

### Out of Scope

- 移动端 App — 先做好 Web 端
- 实时视频/语音问诊 — 复杂度过高
- 多语言支持 — 中医领域以中文为主
- 自建 LLM 微调 — 使用云端 API 即可

## Context

**当前代码库状态：**
- 后端：FastAPI + Tortoise ORM + LangGraph + Neo4j，ReAct Agent 架构
- 前端：Vue 3 + Vite + Pinia + Element Plus + Tailwind CSS
- 数据库：MySQL（用户/中药/历史）+ Neo4j 5.15.0（知识图谱 + 向量索引）
- LLM：通义千问 Qwen 为主，支持多模型切换
- 记忆系统：Mem0 自托管
- 测试框架：后端 pytest，前端 Vitest

## Constraints

- **包管理**: uv + pyproject.toml
- **后端框架**: FastAPI + LangChain + LangGraph
- **前端框架**: Vue 3 + Pinia
- **ORM**: Tortoise ORM
- **LLM API**: 通义千问为主，支持多模型切换
- **数据库**: MySQL + Neo4j（内置向量索引）

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| ReAct Agent 替换固定流水线 | 灵活应对复杂多步推理场景 | ✓ Complete - Phase 4 |
| Mem0 记忆系统 | API 友好，支持持久化检索 | ✓ Complete - Phase 4 |
| 向量 + 图谱混合检索 | 语义检索补充 Cypher 模糊匹配 | ✓ Complete - Phase 3 |
| Tortoise ORM | 更适合 async FastAPI | ✓ Complete - Phase 1 |
| Pinia 状态管理 | Vue 3 官方推荐，Setup Store 模式 | ✓ Complete - Phase 6 |
| Element Plus + Tailwind | 快速构建专业 UI | ✓ Complete - Phase 6 |
| SSE 事件类型系统 | 前端可追踪工具调用和警告 | ✓ Complete - Phase 5 |
| 冲突警告作为独立事件 | 红色卡片突出显示，不被内容淹没 | ✓ Complete - Phase 5 |

## Evolution

This document evolves at phase transitions and milestone boundaries.

---
*Last updated: 2026-04-03 after v1.0 milestone completion*