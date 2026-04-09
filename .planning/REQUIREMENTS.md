# Requirements: TCM-GraphRAG-System v3.0

**Defined:** 2026-04-09
**Core Value:** 用户提出中医药相关问题时，系统必须基于知识图谱和向量检索返回有据可查的回答 — 可解释性和准确性是一切功能的基础。

## v3.0 Requirements

Requirements for milestone v3.0 辨证论治与产品化。Each maps to roadmap phases.

### 辨证论治 (DIAG)

- [ ] **DIAG-01**: 用户可发起引导式问诊，系统按主诉→伴随症状→舌脉→病史四阶段结构化采集诊断信息
- [ ] **DIAG-02**: 用户可上传舌象图片或描述舌脉特征，系统整合到问诊记录中
- [ ] **DIAG-03**: 问诊完成后系统基于 Neo4j 图谱关系链推理出候选证型，展示匹配度和推理路径
- [ ] **DIAG-04**: 系统根据证型匹配经典方剂，并根据患者体质/禁忌进行加减方推荐
- [ ] **DIAG-05**: 加减方结果必须通过配伍禁忌检测后才展示给用户
- [ ] **DIAG-06**: 用户可将完整问诊记录（问诊摘要+证型推理+方剂推荐）导出为 PDF

### 权限与管理 (AUTH)

- [ ] **AUTH-01**: 用户注册默认为患者角色，支持管理员/医师/学生/患者四种角色
- [ ] **AUTH-02**: 不同角色有不同的功能访问权限（权限矩阵）
- [ ] **AUTH-03**: 管理员可查看用户列表、修改角色、启用/禁用账户
- [ ] **AUTH-04**: 管理后台展示使用统计（活跃用户数、查询量、热门话题）

### 中医教学 (EDU)

- [ ] **EDU-01**: 医师/管理员可录入结构化经典医案（患者信息、症状、辨证、方剂、转归）
- [ ] **EDU-02**: 用户可按症状、证型、方剂名检索医案
- [ ] **EDU-03**: Agent 问诊时可引用相似历史医案作为参考
- [ ] **EDU-04**: 知识图谱支持点击节点展开邻居、节点类型过滤、路径高亮
- [ ] **EDU-05**: 知识图谱点击节点显示详情面板（属性、关联信息）

## Future Requirements

Deferred to future release. Tracked but not in current roadmap.

### 部署与运维

- **DEVOPS-01**: Docker Compose 生产配置（资源限制 + 健康检查）
- **DEVOPS-02**: CI/CD 管线（GitHub Actions: lint→test→build→deploy）
- **DEVOPS-03**: Prometheus + Grafana 监控告警

### 教学扩展

- **EDU-EXT-01**: 教学模式（测验/考核功能）
- **EDU-EXT-02**: 医案自动从古籍 NLP 提取加减方规则

### Gap Closure（v2.1 遗留）

- **GAP-01**: `initial_state` 补充 `user_id`/`metrics`/`model_tier` 字段
- **GAP-02**: 移除非流式端点 `/api/chat`
- **GAP-03**: `ChatHistory.session_id` 移除 `default="default"` ORM 默认值
- **GAP-04**: 移除 `test_session_endpoints.py` 的 pre-import patch hack
- **GAP-05**: 修复 2 个预存测试英文药名问题

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| 电子处方/开药功能 | 涉及医疗器械监管（CFDA SaMD），法律责任 |
| 实时视频问诊 | WebRTC 基础设施复杂度高，非 RAG 核心 |
| 脉诊硬件集成 | 无标准化协议，硬件成本高 |
| 微服务拆分 | ~20K LOC 不需要，引入运维复杂度 |
| 移动端 App | Web 优先，后续考虑 PWA |
| EHR/EMR 集成 | 企业级医疗集成是独立产品类别 |
| 用户端模型微调 | 计算成本高，数据质量难控制 |
| 自动 NLP 提取加减方规则 | 古籍 NLP 提取准确率不足临床使用 |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| DIAG-01 | Phase 12 | Pending |
| DIAG-02 | Phase 12 | Pending |
| DIAG-03 | Phase 12 | Pending |
| DIAG-04 | Phase 13 | Pending |
| DIAG-05 | Phase 13 | Pending |
| DIAG-06 | Phase 13 | Pending |
| AUTH-01 | Phase 11 | Pending |
| AUTH-02 | Phase 11 | Pending |
| AUTH-03 | Phase 14 | Pending |
| AUTH-04 | Phase 14 | Pending |
| EDU-01 | Phase 14 | Pending |
| EDU-02 | Phase 14 | Pending |
| EDU-03 | Phase 14 | Pending |
| EDU-04 | Phase 14 | Pending |
| EDU-05 | Phase 14 | Pending |

**Coverage:**
- v3.0 requirements: 15 total
- Mapped to phases: 15
- Unmapped: 0 ✓

---
*Requirements defined: 2026-04-09*
*Last updated: 2026-04-09 after roadmap creation*
