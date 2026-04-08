# TCM-GraphRAG-System (本草·循证)

## What This Is

基于 GraphRAG 的中医药可解释性智能诊疗系统。四库驱动架构（MySQL + Neo4j 知识图谱 + Qdrant 向量库 + Redis 缓存），通过 LangGraph ReAct Agent + Cross-encoder 重排序 + RRF 混合检索消除 LLM 幻觉，提供有循证依据的中药推荐。内置配伍禁忌检测、Mem0 用户记忆系统、多模型 LLM 池（分层路由 + 故障转移）、多模态输入（药材图像识别 + 舌诊分析 + 语音问诊）和知识库管理（文档上传 + 中药 CRUD）。面向中医从业者、医学生/研究者和普通健康用户三类群体。

## Core Value

用户提出中医药相关问题时，系统必须基于知识图谱和向量检索返回有据可查的回答，而非纯 LLM 生成内容 — 可解释性和准确性是一切功能的基础。

## Requirements

### Validated

<!-- v1.0 基线能力 -->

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

<!-- v2.0 新增能力 -->

- ✓ Agent 回答包含结构化源引用（药典条目、图谱节点） — v2.0 Phase 01
- ✓ LLM/数据库调用指数退避重试 + 结构化错误日志 — v2.0 Phase 01
- ✓ RRF neo4j_id=-1 bug 修复，图谱结果不再丢弃 — v2.0 Phase 01
- ✓ 全服务依赖注入（lifespan 管理），测试可隔离 — v2.0 Phase 01
- ✓ Redis 缓存热点查询，知识库更新自动失效 — v2.0 Phase 01
- ✓ Cross-encoder 重排序提升检索精度 — v2.0 Phase 02
- ✓ 检索可观测性（上下文精度、召回率、延迟、token） — v2.0 Phase 02
- ✓ RAG 评估管线（faithfulness、context precision、answer relevancy） — v2.0 Phase 02
- ✓ 推理路径可视化（症状→证型→治法→药材） — v2.0 Phase 02
- ✓ 经典方剂推荐（体质过滤） — v2.0 Phase 02
- ✓ 多格式文档上传（PDF/Word/TXT/MD）自动解析入库 — v2.0 Phase 03
- ✓ 文档处理异步任务队列 + SSE 进度推送 — v2.0 Phase 03
- ✓ 中医术语感知分块（jieba + 416 TCM 词典） — v2.0 Phase 03
- ✓ 中药 CRUD 管理（三库同步） — v2.0 Phase 03
- ✓ 文档列表浏览/搜索/删除 — v2.0 Phase 03
- ✓ 多模型 LLM 池（Qwen/GLM/DeepSeek + Ollama 本地模型） — v2.0 Phase 04
- ✓ 分层路由（light/heavy）+ 健康监测 + 跨层故障转移 — v2.0 Phase 04
- ✓ 中药材图像识别（VLM + 图谱属性查询） — v2.0 Phase 04
- ✓ 舌诊辅助分析（舌象特征 + 证型映射） — v2.0 Phase 04
- ✓ 语音问诊（Web Speech API + ASR fallback） — v2.0 Phase 04

<!-- v2.1 Phase 05 修复 -->

- ✓ SSE `done` 事件异常路径保障（前端双重重置） — v2.1 Phase 05
- ✓ `session_id=default` 消除，改为必传非空参数 — v2.1 Phase 05
- ✓ Legacy graph 死代码清理（route_triage_react 移除） — v2.1 Phase 05
- ✓ BGE 模型 VectorService 单例化（DI 管理） — v2.1 Phase 05
- ✓ 系统提示词统一到 prompts.py — v2.1 Phase 05
- ✓ 修复 deferred-items 中 6 项测试失败（BUG-03~06） — v2.1 Phase 05

<!-- v2.1 Phase 06 安全加固 -->

- ✓ CORS 白名单配置化（环境变量 CORS_ORIGINS） — v2.1 Phase 06
- ✓ 密码强度校验（前后端同步 8 位最低） — v2.1 Phase 06
- ✓ 数据库端口绑定 127.0.0.1 — v2.1 Phase 06
- ✓ python-jose → PyJWT 迁移 — v2.1 Phase 06
- ✓ MySQL 5.7 → 8.4 升级 — v2.1 Phase 06
- ✓ NEO4J_PASSWORD 硬编码默认值移除 — v2.1 Phase 06

<!-- v2.1 Phase 07 性能优化 -->

- ✓ Neo4j 同步驱动 → 异步驱动 — v2.1 Phase 07
- ✓ N+1 会话查询修复 — v2.1 Phase 07

<!-- v2.1 Phase 08 测试补充 -->

- ✓ 补充 ReAct Agent 集成测试（conflict guard 触发路径 + SSE 事件序列验证） — v2.1 Phase 08
- ✓ 补充体质评分逻辑测试（9 类体质边界值 + 纯函数提取） — v2.1 Phase 08
- ✓ 补充会话端点测试（list/rename/delete + 权限隔离） — v2.1 Phase 08

### Active

<!-- 无活跃需求 — v2.1 里程碑所有阶段已完成 -->

## Current Milestone: v2.1 技术债清理与生产加固

**Goal:** 清理 v2.0 积累的技术债、修复已知 bug、加固安全性、提升测试覆盖率，为 v3.0 功能迭代和生产上线扫清障碍。

**Target features:**
- Bug 修复（done 事件、session_id、deferred-items 测试）
- 死代码清理（Legacy graph、双重 VectorService、提示词重复）
- 安全加固（CORS、密码强度、端口绑定、JWT 库替换）
- 依赖升级（MySQL 8.4）
- 性能修复（BGE 双重加载、异步 Neo4j、N+1 查询）
- 测试补充（Agent 集成、体质评分、会话端点）

### Out of Scope

- 实时视频问诊 — 复杂度高，不属于 RAG 系统核心
- 电子处方/开药功能 — 涉及医疗资质合规问题
- 移动端 App — Web 优先，移动端后续考虑
- 微服务拆分 — 当前规模不需要，引入复杂度过高
- 付费/商业化功能 — 项目定位未确定
- 脉诊硬件集成 — 无标准化协议，硬件成本高
- EHR/EMR 集成 — 企业级医疗集成是独立产品类别
- 用户端模型微调 — 计算成本高，数据质量难控制

## Context

**当前状态：** v2.1 全部 8 个阶段已完成。Phase 08 测试补充：体质评分逻辑提取为纯函数 + 28 项边界值测试，ReAct Agent 集成测试扩展（conflict guard 触发路径 + SSE 事件序列），会话端点测试（list/rename/delete + 权限隔离 + 标题截断边界）。v2.1 里程碑目标（技术债清理与生产加固）全部达成。

**代码规模：** 13,002 LOC Python + 6,693 LOC TypeScript/Vue

**技术栈：**
- 后端：FastAPI + LangGraph + Tortoise ORM
- 前端：Vue 3 + Pinia + Element Plus + Tailwind CSS
- 数据库：MySQL 5.7 + Neo4j 5.15 + Qdrant 1.17 + Redis
- 嵌入模型：BGE-large-zh-v1.5 (1024 维)
- 重排序：bge-reranker-v2-m3 (Cross-encoder)
- LLM：多供应商模型池（Qwen/GLM/DeepSeek + Ollama 本地模型）
- VLM：可配置视觉语言模型（药材识别 + 舌诊）

**已有代码库映射：** `.planning/codebase/` 下有完整的架构、技术栈、约定、集成、结构、测试、关注点分析文档。

**关键依赖：** CUDA GPU（嵌入模型 + 重排序推理），Docker（数据库容器），Redis（缓存）

## Constraints

- **Tech stack**: Python 3.11+ / FastAPI / LangGraph / Vue 3 — 延续技术栈
- **Dependencies**: 四库架构（MySQL + Neo4j + Qdrant + Redis）保持不变
- **GPU**: 嵌入模型 + 重排序需要 CUDA GPU（~6-7 GB VRAM）
- **Compatibility**: 不破坏已有 API 接口和数据格式
- **Quality**: 每个阶段必须有对应测试

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| 稳定性和新功能并行推进 | 用户希望持续迭代 | ✓ Good — 4 阶段 3 天完成 |
| 文档处理引入异步任务队列 | PDF/Word 解析是耗时操作 | ✓ Good — Redis PubSub + SSE 进度 |
| 多模态从图像识别开始 | 拍照识药最直接 | ✓ Good — VLM 药材+舌诊 |
| LLM 支持本地模型 + 云端模型 | 降低成本、减少延迟 | ✓ Good — Ollama 本地 + 云端分层 |
| ModelPool 用 dataclass 不用 Pydantic | 内部配置无需验证开销 | ✓ Good — 轻量高效 |
| LLMService 移除单例改构造注入 | 对齐 DI 模式 | ✓ Good — 可测试 |
| Cross-encoder 设为可选（None 降级） | 不强制 GPU 依赖 | ✓ Good — 灵活部署 |
| 中医术语词典 jieba 自定义 | 保证分块不切断药名 | ✓ Good — 416 TCM 术语 |
| 三库删除顺序 Qdrant→Neo4j→MySQL | 防孤立向量 | ✓ Good — 数据一致性 |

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
*Last updated: 2026-04-08 after v2.1 Phase 8 completion — milestone complete*
