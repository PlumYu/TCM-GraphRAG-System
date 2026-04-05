# Requirements: TCM-GraphRAG-System v2.0

**Defined:** 2026-04-04
**Core Value:** 用户提出中医药相关问题时，系统必须基于知识图谱和向量检索返回有据可查的回答，可解释性和准确性是一切功能的基础。

## v1 Requirements

Requirements for v2.0 release. Each maps to roadmap phases.

### Stability & Quality (STAB)

- [ ] **STAB-01**: Agent 回答中显示具体来源引用（药典条目、知识图谱节点、上传文档段落）
- [x] **STAB-02**: LLM 调用和数据库操作支持指数退避重试，失败时记录结构化错误日志
- [x] **STAB-03**: RRF 融合后增加 Cross-encoder 重排序步骤，提升检索精度
- [ ] **STAB-04**: 相同查询命中 Redis 缓存时响应延迟降低 90%，知识库更新时自动失效
- [x] **STAB-05**: 每次检索记录上下文精度、召回率、延迟分解和 token 用量指标
- [x] **STAB-06**: 修复 RRF neo4j_id=-1 bug，确保图谱检索结果不被丢弃
- [x] **STAB-07**: 单例服务重构为 lifespan 管理的依赖注入，支持测试隔离

### Knowledge Management (KNOW)

- [x] **KNOW-01**: 用户可上传 PDF/Word/TXT/Markdown 文档，系统自动解析并入库
- [x] **KNOW-02**: 文档解析和向量化通过异步任务队列处理，前端显示处理进度
- [x] **KNOW-03**: 文档使用语义/结构感知分块策略，保留中药术语和方剂名完整性
- [ ] **KNOW-04**: 用户可在线增加、编辑、删除中药条目，变更同步到 MySQL + Neo4j + Qdrant 三库
- [x] **KNOW-05**: 用户可查看已上传文档列表，支持按名称搜索和按时间排序
- [x] **KNOW-06**: 用户可删除已上传的文档及其对应的向量索引

### Multi-Model LLM (LLM)

- [x] **LLM-01**: 系统支持同时配置多个 LLM 供应商（Qwen/GLM/DeepSeek/Claude/GPT），按任务类型智能路由
- [x] **LLM-02**: 支持通过 Ollama 使用本地部署的模型，无需外部 API 调用
- [x] **LLM-03**: 多模型池具备健康监控和自动故障转移，单个供应商下线不影响服务
- [x] **LLM-04**: 简单对话（问候、FAQ）路由到轻量模型，复杂推理路由到高能力模型

### Multimodal (MULT)

- [x] **MULT-01**: 用户可上传中药材照片，系统识别药材并返回其性味归经和功效信息
- [x] **MULT-02**: 用户可通过语音输入描述症状，系统转文字后执行正常检索流程
- [x] **MULT-03**: 用户可上传舌诊图片，系统分析舌象特征并映射到中医证型

### Knowledge Graph Enhancement (GRPH)

- [x] **GRPH-01**: Agent 推荐治疗方案时，展示症状→证型→治法→药材的图谱推理路径
- [x] **GRPH-02**: 根据症状组合和体质，推荐匹配的经典方剂（需扩展方剂知识图谱数据）

### Evaluation (EVAL)

- [x] **EVAL-01**: 建立 RAG 评估管线，使用标注数据集自动评估检索质量（faithfulness、context precision、answer relevancy）

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Advanced Diagnostics

- **DIAG-01**: 脉诊数据结构化输入（接收第三方设备文本数据）
- **DIAG-02**: 多轮问诊引导式交互（系统主动追问症状细节）

### Platform

- **PLAT-01**: PWA 支持，移动端响应式适配
- **PLAT-02**: 多语言支持（英文界面）

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| 电子处方/开药功能 | 医疗资质合规问题，法律风险 |
| 实时视频问诊 | 复杂度高，非 RAG 系统核心 |
| 脉诊硬件集成 | 无标准化协议，硬件成本高 |
| EHR/EMR 集成 (FHIR/HL7) | 企业级医疗集成是独立产品类别 |
| 移动端原生 App | 先稳定 Web 平台 |
| 微服务架构 | 当前规模不需要，引入复杂度过高 |
| 用户端模型微调 | 计算成本高，数据质量难控制 |
| 多租户 SaaS (计费/组织管理) | 产品价值未验证，过早商业化 |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| STAB-01 | Phase 1 | Pending |
| STAB-02 | Phase 1 | Complete |
| STAB-03 | Phase 2 | Complete |
| STAB-04 | Phase 1 | Pending |
| STAB-05 | Phase 2 | Complete |
| STAB-06 | Phase 1 | Complete |
| STAB-07 | Phase 1 | Complete |
| KNOW-01 | Phase 3 | Complete |
| KNOW-02 | Phase 3 | Complete |
| KNOW-03 | Phase 3 | Complete |
| KNOW-04 | Phase 3 | Pending |
| KNOW-05 | Phase 3 | Complete |
| KNOW-06 | Phase 3 | Complete |
| LLM-01 | Phase 4 | Complete |
| LLM-02 | Phase 4 | Complete |
| LLM-03 | Phase 4 | Complete |
| LLM-04 | Phase 4 | Complete |
| MULT-01 | Phase 4 | Complete |
| MULT-02 | Phase 4 | Complete |
| MULT-03 | Phase 4 | Complete |
| GRPH-01 | Phase 2 | Complete |
| GRPH-02 | Phase 2 | Complete |
| EVAL-01 | Phase 2 | Complete |

**Coverage:**
- v1 requirements: 23 total
- Mapped to phases: 23
- Unmapped: 0

---
*Requirements defined: 2026-04-04*
*Last updated: 2026-04-04 after roadmap creation*
