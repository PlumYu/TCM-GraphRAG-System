# Requirements: TCM-GraphRAG-System

**Defined:** 2026-04-06
**Core Value:** 用户提出中医药相关问题时，系统必须基于知识图谱和向量检索返回有据可查的回答 — 可解释性和准确性是一切功能的基础。

## v2.1 Requirements

技术债清理与生产加固。不含新用户功能，聚焦质量、安全、性能。

### Bug 修复

- [x] **BUG-01**: `done` SSE 事件在异常路径也必须发送，前端不再卡在 `isStreaming=true`
- [x] **BUG-02**: 移除 `session_id=default` 默认值，后端强制要求客户端传入 UUID
- [x] **BUG-03**: 修复 conflict_guard 测试使用英文药名导致检测失败
- [x] **BUG-04**: 修复 update_state_after_tools 断言不匹配
- [x] **BUG-05**: 修复 memory_service TTL 测试检查错误的 call_args 路径
- [x] **BUG-06**: 修复 prompts.py 转义引号语法错误

### 死代码清理

- [x] **CLEAN-01**: 移除 Legacy graph（`build_tcm_graph`、`route_triage`、`extract_entities`、`retrieve_from_neo4j`、`tcm_agent`）
- [x] **CLEAN-02**: 消除 VectorService 双重实例化，统一为 DI 管理的单例
- [x] **CLEAN-03**: 提取系统提示词到 `prompts.py` 共享构建函数，消除 chat.py 中的重复

### 安全加固

- [x] **SEC-01**: CORS `allow_origins` 从 `*` 改为环境变量配置的白名单
- [x] **SEC-02**: 注册接口添加密码强度校验（最少 8 位）
- [x] **SEC-03**: Docker Compose 数据库端口绑定 `127.0.0.1`
- [x] **SEC-04**: `python-jose` 替换为 `PyJWT`
- [x] **SEC-05**: 移除 config.py 中硬编码的默认密码，缺失时 pydantic-settings 抛 ValidationError

### 依赖升级

- [x] **DEP-01**: Docker Compose MySQL 镜像从 5.7 升级到 8.4

### 性能优化

- [x] **PERF-01**: Neo4j 同步驱动迁移为 `neo4j.AsyncGraphDatabase` 异步驱动
- [x] **PERF-02**: `get_chat_sessions` N+1 查询优化为单条 SQL（窗口函数或子查询）
- [x] **PERF-03**: 生产环境关闭 SentenceTransformer `show_progress_bar`

### 测试补充

- [x] **TEST-01**: ReAct Agent 完整集成测试（mock 工具调用 + conflict guard 触发 + SSE 事件序列验证）
- [x] **TEST-02**: 体质评分逻辑单元测试（60 题专业模式 + 9 题简版，覆盖所有 9 种体质类型）
- [x] **TEST-03**: 会话端点测试（列表/重命名/删除 + 用户间权限隔离）

### Gap Closure（审计发现的预存问题）

- [ ] **GAP-01**: `initial_state` 补充 `user_id`/`metrics`/`model_tier` 字段，与 AgentState 定义一致
- [ ] **GAP-02**: 移除非流式端点 `/api/chat`（含 `call_qwen_multi_turn` 死导入、`current_round_prompt` 未使用变量、`build_system_prompt(memories=None)` 调用）
- [ ] **GAP-03**: `ChatHistory.session_id` 移除 `default="default"` ORM 默认值
- [ ] **GAP-04**: 移除 `test_session_endpoints.py` 的 pre-import patch hack（GAP-02 修复后不再需要）
- [ ] **GAP-05**: 修复 2 个预存测试英文药名问题（`test_multi_entity_query_resolves_via_react`、`test_state_guard_blocks_without_conflict_check`）

## Future Requirements

### v3.0 候选（待下一里程碑正式定义）

- **辨证论治推理链**：引导式问诊 → 证型推理 → 治法匹配 → 加减方推荐
- **角色权限体系**：管理员/医师/学生/患者 RBAC
- **中医教学模式**：案例库 + 模拟问诊 + 诊断对比
- **生产部署**：CI/CD + 监控告警 + 数据备份

## Out of Scope

| Feature | Reason |
|---------|--------|
| 新用户功能 | v2.1 纯技术债清理，不加功能 |
| 体质安全过滤实现 | 需要 Neo4j 数据补充，移到 v3.0 |
| Aerich 数据库迁移系统 | 需要评估对现有数据的影响，移到 v3.0 |
| Qdrant HTTPS 配置化 | 优先级低，v3.0 部署阶段处理 |
| 嵌入服务独立化 | 微服务拆分不在 v2.1 范围 |
| LangGraph 状态持久化 | 需要额外数据库，移到 v3.0 |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| BUG-01 | Phase 5 | Complete |
| BUG-02 | Phase 5 | Complete |
| BUG-03 | Phase 5 | Complete |
| BUG-04 | Phase 5 | Complete |
| BUG-05 | Phase 5 | Complete |
| BUG-06 | Phase 5 | Complete |
| CLEAN-01 | Phase 5 | Complete |
| CLEAN-02 | Phase 5 | Complete |
| CLEAN-03 | Phase 5 | Complete |
| SEC-01 | Phase 6 | Complete |
| SEC-02 | Phase 6 | Complete |
| SEC-03 | Phase 6 | Complete |
| SEC-04 | Phase 6 | Complete |
| SEC-05 | Phase 6 | Complete |
| DEP-01 | Phase 6 | Complete |
| PERF-01 | Phase 7 | Complete |
| PERF-02 | Phase 7 | Complete |
| PERF-03 | Phase 7 | Complete |
| TEST-01 | Phase 8 | Complete |
| TEST-02 | Phase 8 | Complete |
| TEST-03 | Phase 8 | Complete |
| GAP-01 | Phase 9 | Pending |
| GAP-02 | Phase 9 | Pending |
| GAP-03 | Phase 9 | Pending |
| GAP-04 | Phase 9 | Pending |
| GAP-05 | Phase 10 | Pending |

**Coverage:**
- v2.1 requirements: 26 total
- Mapped to phases: 26
- Unmapped: 0

---
*Requirements defined: 2026-04-06*
*Last updated: 2026-04-08 after gap closure phases creation*
