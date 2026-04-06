# Retrospective

## Milestone: v2.0 — Production Quality

**Shipped:** 2026-04-06
**Phases:** 4 | **Plans:** 21 | **Commits:** 71

### What Was Built

1. 架构加固：依赖注入、tenacity 重试、Redis 缓存、RRF bug 修复、结构化源引用
2. 检索质量：Cross-encoder 重排序、知识图谱扩展（证型/治法/方剂）、推理路径可视化、RAG 评估管线
3. 知识库管理：多格式文档上传解析、中医术语感知分块、异步任务队列、中药 CRUD 三库同步
4. 多模型 LLM：多供应商分层路由、Ollama 本地模型、健康监测 + 故障转移
5. 多模态能力：VLM 药材识别 + 舌诊分析、语音输入、拖拽图片上传
6. 前端多模态 UI：图片/语音输入组件、药材识别卡片、舌诊结果卡片

### What Worked

- **GSD 工作流驱动开发**：自动化的 plan → execute → verify 流水线让 21 个计划在 3 天内全部完成
- **Worktree 并行执行**：独立 worktree 让多个 agent 同时工作互不干扰
- **增量式架构**：每个阶段独立交付可验证价值，不破坏已有功能
- **DI + 注册表模式**：Phase 01 建立的依赖注入基础让后续阶段集成更顺畅

### What Was Inefficient

- **Worktree git 锁冲突**：并行 agent 创建 worktree 时偶发 `.git/config` 锁，需串行化重试
- **Agent 未完成任务**：Phase 04 的 subagent 偶尔只完成部分任务就停止，需手动补充
- **REQUIREMENTS.md 勾选遗漏**：部分需求代码已实现但复选框未及时更新，milestone 时需人工核对
- **Phase 04 Progress 不准确**：ROADMAP.md 显示 1/6 但实际 6/6 完成（STATE.md 更新滞后）

### Patterns Established

- `ModelPool` 多供应商模型池作为 LLM 调用的统一入口
- 分层路由（light/heavy）+ 跨层故障转移
- VLM 工具返回 JSON 字符串（非 Pydantic 模型）以兼容 LangGraph ToolMessage
- 前端 composable 模式封装多模态交互（useImageUpload, useVoiceInput）
- 三库删除顺序：Qdrant → Neo4j → MySQL 防止数据孤立

### Key Lessons

1. **先建基础再加功能**：Phase 01 的 DI 重构和 Phase 02 的重排序让 Phase 03/04 的集成更简单
2. **可选组件默认降级**：Cross-encoder、VLM、ASR 都设计为可选，无 GPU / 无 API key 时优雅降级
3. **Agent 执行需监督**：并行 agent 偶有不完整执行，需 orchestrator 跟踪和补充机制

---

## Cross-Milestone Trends

| Metric | v2.0 |
|--------|------|
| Phases | 4 |
| Plans | 21 |
| Timeline | 3 days |
| Commits | 71 |
| Backend LOC | 13,002 |
| Frontend LOC | 6,693 |
