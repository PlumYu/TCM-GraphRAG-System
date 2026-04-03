# Requirements: TCM-GraphRAG-System v2

**Defined:** 2026-04-01
**Core Value:** 用户能通过自然对话获得有知识图谱依据的中医药建议，AI 能记住用户体质和历史偏好，自主调用工具，给出可解释、可溯源的回答。

## v1 Requirements

Requirements for this milestone. Each maps to roadmap phases.

### Foundation

- [x] **FOUN-01**: 从 SQLAlchemy 迁移到 Tortoise ORM，所有现有模型（User, Drug, ChatHistory, RiskRule）功能不变
- [x] **FOUN-02**: 构建 LLM 抽象层，支持 Qwen/GLM/DeepSeek 通过 OpenAI 兼容接口切换
- [x] **FOUN-03**: Neo4j 连接参数从 nodes.py 和 graph_service.py 硬编码统一到集中配置（pydantic-settings）
- [x] **FOUN-04**: 包管理从 requirements.txt 迁移到 pyproject.toml + uv
- [x] **FOUN-05**: 结构化日志替换现有 print 语句（使用 logging 模块 + extra 字段）

### Retrieval

- [x] **RETR-01**: Qdrant 向量库部署（Docker），TCM 药材/成分/症状节点向量化索引
- [x] **RETR-02**: Embedding 模型验证，中医术语同义词对召回率 cosine > 0.75
- [ ] **RETR-03**: 混合检索实现（向量 + 图谱），使用 RRF 融合排序
- [x] **RETR-04**: 结构化来源引用，标注哪个图谱节点/路径支撑了回答

### Tools

- [x] **TOOL-01**: 定义 `search_drug_by_name` 工具，按名称查询中药详情
- [x] **TOOL-02**: 定义 `search_drugs_by_symptom` 工具，按症状查询推荐中药（含体质兼容过滤）
- [x] **TOOL-03**: 定义 `check_drug_conflicts` 工具，检测配伍禁忌（返回冲突对 + 严重性 + 原因）
- [ ] **TOOL-04**: 定义 `get_constitution_profile` 工具，获取用户体质档案
- [ ] **TOOL-05**: 定义 `retrieve_hybrid` 工具，混合检索（向量 + 图谱）
- [ ] **TOOL-06**: 工具注册表（registry），统一收集所有 @tool 函数

### Agent

- [ ] **AGNT-01**: 使用 LangGraph `create_react_agent` 替换现有固定三分支 StateGraph 流水线
- [ ] **AGNT-02**: 配伍禁忌检测作为强制状态守卫（`conflicts_checked: bool`），阻止未检查的药物回答到达 END
- [ ] **AGNT-03**: Agent 自纠错能力 — 图谱未找到时自动切换到向量检索
- [ ] **AGNT-04**: max_steps 防护 + 重复工具调用检测，防止 ReAct 无限循环

### Memory

- [ ] **MEMO-01**: Mem0 自托管集成（Qdrant 后端），按 user_id 持久化体质、过敏史、偏好
- [ ] **MEMO-02**: 对话开始时加载用户记忆注入 Agent 上下文
- [ ] **MEMO-03**: 对话结束后异步保存新记忆（FastAPI BackgroundTask）
- [ ] **MEMO-04**: 记忆透明化 — 告知用户 "小元记住了你有XX体质"
- [ ] **MEMO-05**: 用户可查看和删除自己的记忆（API + 前端）
- [ ] **MEMO-06**: 记忆 TTL 策略 — 症状类临时记忆 30 天过期，体质类永久保留

### Safety

- [ ] **SAFE-01**: 禁忌冲突严重性分级 — CRITICAL（禁忌）/ WARNING（慎用）/ INFO（注意）
- [ ] **SAFE-02**: 每次会话首条消息包含医疗免责声明
- [ ] **SAFE-03**: 系统严格不做诊断（"你得了XX病"）和处方（"每日服用X克"），仅提供信息参考

### API

- [ ] **APIL-01**: 聊天路由重构，使用 `astream_events(version="v2")` 替换现有流式方案
- [x] **APIL-02**: 结构化 SSE 事件协议（tool_call, tool_result, content, done, error）
- [x] **APIL-03**: 所有代码路径必须发送终端事件（无静默流关闭）
- [ ] **APIL-04**: 冲突警告作为严重性分级的结构化 SSE 事件推送

### Frontend

- [x] **FRNT-01**: Pinia 状态管理（auth store, chat store, tool events store）
- [x] **FRNT-02**: 全新聊天 UI — Element Plus 组件库，专业产品级界面
- [x] **FRNT-03**: 可折叠工具调用面板，展示 Agent 推理过程（"正在查询图谱..."）
- [x] **FRNT-04**: 严重性分级的冲突警告 UI（红色/黄色/蓝色卡片组件）
- [ ] **FRNT-05**: 会话列表管理 — 创建、命名、删除会话
- [x] **FRNT-06**: 体质档案页面 — 展示当前体质、支持重新测评
- [x] **FRNT-07**: 用户记忆管理页面 — 查看、删除 AI 记住的信息

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Advanced Agent

- **AGNT-V2-01**: 多跳推理 — "找到禁忌→寻找替代品" 自动链式推理
- **AGNT-V2-02**: 按请求类型选择模型（triage 用便宜模型，synthesis 用强模型）

### Advanced Retrieval

- **RETR-V2-01**: 置信度评分 — 向量相似度 + 图谱边权重可视化
- **RETR-V2-02**: 知识图谱交互式可视化升级

### Personalization

- **PERS-V2-01**: 四季养生推荐（顺应四时）
- **PERS-V2-02**: 食疗建议与药疗并列推荐

### Platform

- **PLAT-V2-01**: LLM API 故障自动降级（Qwen 不可用 → DeepSeek fallback）
- **PLAT-V2-02**: 完整的 Docker Compose 一键部署方案

## Out of Scope

| Feature | Reason |
|---------|--------|
| 疾病诊断（"你得了XX病"） | 医疗诊断需要执业医师，法律风险，LLM 幻觉后果严重 |
| 处方生成含剂量 | 用药剂量需要临床评估，无法安全替代 |
| 语音/视频问诊 | 项目范围明确排除，复杂度过高 |
| 移动端 App | 先做好 Web 端，响应式设计优先 |
| 多语言支持 | 中医领域以中文为主，翻译引入术语歧义 |
| 自建 LLM 微调 | 成本/复杂度不合理，使用云端 API + 知识图谱约束 |
| 自主治疗方案 | AI 提出完整治疗方案无人工审核，危险且可能违法 |
| 社区/社交功能 | 增加巨大范围，医疗建议不应众包 |
| 方剂编辑器 | 需要药师监督，责任风险 |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| FOUN-01 | Phase 1 | Complete |
| FOUN-02 | Phase 1 | Complete |
| FOUN-03 | Phase 1 | Complete |
| FOUN-04 | Phase 1 | Complete |
| FOUN-05 | Phase 1 | Complete |
| RETR-01 | Phase 2 | Complete |
| RETR-02 | Phase 2 | Complete |
| RETR-03 | Phase 3 | Pending |
| RETR-04 | Phase 3 | Complete |
| TOOL-01 | Phase 3 | Complete |
| TOOL-02 | Phase 3 | Complete |
| TOOL-03 | Phase 3 | Complete |
| TOOL-04 | Phase 3 | Pending |
| TOOL-05 | Phase 3 | Pending |
| TOOL-06 | Phase 3 | Pending |
| AGNT-01 | Phase 4 | Pending |
| AGNT-02 | Phase 4 | Pending |
| AGNT-03 | Phase 4 | Pending |
| AGNT-04 | Phase 4 | Pending |
| MEMO-01 | Phase 4 | Pending |
| MEMO-02 | Phase 4 | Pending |
| MEMO-03 | Phase 4 | Pending |
| MEMO-04 | Phase 4 | Pending |
| MEMO-05 | Phase 4 | Pending |
| MEMO-06 | Phase 4 | Pending |
| SAFE-01 | Phase 4 | Pending |
| SAFE-02 | Phase 4 | Pending |
| SAFE-03 | Phase 4 | Pending |
| APIL-01 | Phase 5 | Pending |
| APIL-02 | Phase 5 | Complete |
| APIL-03 | Phase 5 | Complete |
| APIL-04 | Phase 5 | Pending |
| FRNT-01 | Phase 6 | Complete |
| FRNT-02 | Phase 6 | Complete |
| FRNT-03 | Phase 6 | Complete |
| FRNT-04 | Phase 6 | Complete |
| FRNT-05 | Phase 6 | Pending |
| FRNT-06 | Phase 6 | Complete |
| FRNT-07 | Phase 6 | Complete |

**Coverage:**
- v1 requirements: 38 total
- Mapped to phases: 38
- Unmapped: 0 ✓

---
*Requirements defined: 2026-04-01*
*Last updated: 2026-04-01 after initial definition*
