# TCM-GraphRAG-System (本草·循证)

## What This Is

基于 GraphRAG 的中医药可解释性智能诊疗系统。三核驱动架构（MySQL + Neo4j 知识图谱 + Qdrant 向量库），通过 LangGraph ReAct Agent + RRF 混合检索消除 LLM 幻觉，提供有循证依据的中药推荐。内置配伍禁忌检测和 Mem0 用户记忆系统。面向中医从业者、医学生/研究者和普通健康用户三类群体。

## Core Value

用户提出中医药相关问题时，系统必须基于知识图谱和向量检索返回有据可查的回答，而非纯 LLM 生成内容 — 可解释性和准确性是一切功能的基础。

## Requirements

### Validated

<!-- 已有 v1.0 实现的能力 -->

- ✓ 用户注册/登录（JWT 认证） — v1.0
- ✓ 流式对话（SSE 推送） — v1.0
- ✓ ReAct Agent 多轮推理（最多 5 轮工具调用） — v1.0
- ✓ 中药按名称/症状搜索 — v1.0
- ✓ 混合检索（向量 + 图谱 + RRF 融合） — v1.0
- ✓ 十八反/十九畏配伍禁忌检测 — v1.0
- ✓ Mem0 用户记忆系统 — v1.0
- ✓ 中医体质测评 — v1.0
- ✓ 知识图谱可视化（ECharts） — v1.0
- ✓ 会话历史管理（按 session 分组） — v1.0
- ✓ Markdown 渲染 + 代码高亮 — v1.0

### Active

<!-- 当前里程碑：v2.0 目标 -->

**稳定性与质量提升：**
- [ ] 检索质量优化（减少不相关结果、提高召回率）
- [ ] 响应速度优化（Agent 推理和检索耗时）
- [ ] 前端交互体验优化（UI 流畅度、易用性）
- [ ] 错误处理与边界情况加固

**知识库管理：**
- [ ] 多格式文档上传（PDF/Word/TXT/MD）自动解析入库
- [ ] 在线知识条目编辑（增/改/删中药信息）
- [ ] 多数据源对接与管理（外部药典 API、论文库等）
- [ ] 文档处理异步任务队列

**多模态能力：**
- [x] 中药材图像识别（拍照识药） — Validated in Phase 04
- [x] 语音问诊（语音转文字后检索） — Validated in Phase 04
- [x] 舌诊/脉诊辅助分析 — Validated in Phase 04

**LLM 策略扩展：**
- [x] 多模型池支持（Qwen/GLM/DeepSeek + Claude/GPT） — Validated in Phase 04
- [x] 本地模型支持（Ollama 等） — Validated in Phase 04
- [x] 智能模型路由（按任务类型选模型） — Validated in Phase 04

**架构升级：**
- [ ] 异步任务队列（Celery/RQ 等，处理文档解析、嵌入等耗时任务）
- [ ] 缓存层（热点查询缓存，减少重复检索）

### Out of Scope

- 实时视频问诊 — 复杂度高，不属于 RAG 系统核心
- 电子处方/开药功能 — 涉及医疗资质合规问题
- 移动端 App — Web 优先，移动端后续考虑
- 微服务拆分 — 当前规模不需要，引入复杂度过高
- 付费/商业化功能 — 项目定位未确定

## Context

**当前状态：** Phase 04 完成 — 多模型 LLM 池（分层路由 + 健康监测 + 故障转移）、VLM 图像识别（药材 + 舌诊）、语音输入（Web Speech API + ASR fallback）全部就绪。22 个新单元测试通过。

**技术栈：**
- 后端：FastAPI + LangGraph + Tortoise ORM
- 前端：Vue 3 + Pinia + Element Plus + Tailwind CSS
- 数据库：MySQL 5.7 + Neo4j 5.15 + Qdrant 1.17
- 嵌入模型：BGE-large-zh-v1.5 (1024 维)
- LLM：Qwen/GLM/DeepSeek (通过 OpenAI 兼容接口)

**已有代码库映射：** `.planning/codebase/` 下有完整的架构、技术栈、约定、集成、结构、测试、关注点分析文档。

**关键依赖：** CUDA GPU（嵌入模型推理），Docker（三个数据库容器）

## Constraints

- **Tech stack**: Python 3.11+ / FastAPI / LangGraph / Vue 3 — 延续 v1.0 技术栈，不做大切换
- **Dependencies**: 三库架构（MySQL + Neo4j + Qdrant）保持不变 — 已有数据和索引
- **GPU**: 嵌入模型需要 CUDA GPU — 多模态模型可能增加 GPU 需求
- **Compatibility**: 不破坏 v1.0 已有 API 接口和数据格式 — 新功能增量添加
- **Quality**: 每个阶段必须有对应测试 — 不再跳过测试直接上功能

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| 稳定性和新功能并行推进 | 用户希望持续迭代，不想等稳定完才加功能 | — Pending |
| 文档处理引入异步任务队列 | PDF/Word 解析和向量化是耗时操作，不能阻塞请求 | — Pending |
| 多模态从图像识别开始 | 拍照识药是最直接的应用场景 | — Pending |
| LLM 支持本地模型 + 云端模型 | 降低成本、减少延迟、增加灵活性 | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd:transition`):
1. Requirements invalidated? -> Move to Out of Scope with reason
2. Requirements validated? -> Move to Validated with phase reference
3. New requirements emerged? -> Add to Active
4. Decisions to log? -> Add to Key Decisions
5. "What This Is" still accurate? -> Update if drifted

**After each milestone** (via `/gsd:complete-milestone`):
1. Full review of all sections
2. Core Value check -- still the right priority?
3. Audit Out of Scope -- reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-04-05 after Phase 02 completion*
