# Roadmap: TCM-GraphRAG-System v1.0

## Overview

基于 GraphRAG 的中医药可解释性智能诊疗系统已完成 v1.0 里程碑。系统包含 ReAct Agent、Mem0 记忆系统、向量+图谱混合检索、结构化 SSE 事件流、以及专业级前端界面。

## ✅ Milestone v1.0 Complete

所有 6 个阶段已完成，系统可以正常运行。

## Phases

| Phase | Name | Status | Completed |
|-------|------|--------|-----------|
| 1 | Foundation | ✅ Complete | 2026-04-01 |
| 2 | Vector Store | ✅ Complete | 2026-04-02 |
| 3 | Tools + Hybrid Retrieval | ✅ Complete | 2026-04-02 |
| 4 | ReAct Agent + Memory | ✅ Complete | 2026-04-02 |
| 5 | API + SSE Protocol | ✅ Complete | 2026-04-02 |
| 6 | Frontend | ✅ Complete | 2026-04-03 |

## Phase Summary

### Phase 1: Foundation
- ORM 迁移 (Tortoise ORM)
- 包管理 (uv + pyproject.toml)
- 多模型支持 (LLMService)
- 结构化日志

### Phase 2: Vector Store
- Qdrant 向量索引（集成 Neo4j）
- BGE 中文嵌入模型
- TCM 同义词召回测试 (40/50 通过)

### Phase 3: Tools + Hybrid Retrieval
- Agent 工具定义 (search_drug, get_user_info, hybrid_search, detect_conflict)
- RRF 混合检索融合
- 响应模型 Pydantic 定义

### Phase 4: ReAct Agent + Memory
- ReAct Agent 替换固定流水线
- Mem0 用户记忆集成
- 冲突检测状态守卫

### Phase 5: API + SSE Protocol
- SSE 事件类型系统
- tool_call/tool_result 事件流
- conflict_warning 独立事件

### Phase 6: Frontend
- Pinia 状态管理 (authStore, chatStore)
- Element Plus + Tailwind CSS
- SSE 流式组件 (useSSEStream)
- 冲突警告卡片
- Session 管理
- Profile 页面 + Memories 页面

## Next Steps

v1.0 已完成，后续可能的改进方向：
- 性能优化
- 更多 LLM 模型支持
- 移动端适配
- 用户反馈收集

---
*Last updated: 2026-04-03*