# Architecture Patterns: v3.0 Feature Integration

**Domain:** 中医药 GraphRAG 系统 -- 辨证论治推理链 + RBAC权限 + 中医教学 + CI/CD
**Researched:** 2026-04-09
**Overall confidence:** HIGH (基于已读源码 + 官方文档 + 社区验证)

---

## Integration Map: New vs Modified Components

### Legend

- **[NEW]** = 全新组件，不影响现有代码
- **[MODIFY]** = 修改现有文件（需要审慎处理兼容性）
- **[EXTEND]** = 在现有文件中添加方法/字段（不改动原有逻辑）

### Backend Changes Summary

| Feature | New Files | Modified Files | Risk Level |
|---------|-----------|----------------|------------|
| 引导式问诊 | `agent/inquiry_graph.py`, `agent/inquiry_state.py`, `agent/inquiry_nodes.py` | `routers/chat.py` [MODIFY], `main.py` [EXTEND], `agent/graph.py` [MODIFY] | HIGH -- 新子图 + checkpointer 引入 |
| 证型推理 | `tools/syndrome_tools.py` | `services/graph_service.py` [EXTEND], `tools/__init__.py` [EXTEND], `tools/responses.py` [EXTEND] | MEDIUM -- 在已有模式上扩展 |
| 加减方推荐 | `services/formula_modification_service.py` | `services/graph_service.py` [EXTEND], `tools/retrieval_tools.py` [EXTEND], `tools/responses.py` [EXTEND] | MEDIUM -- 必须经过 conflict_guard |
| RBAC | `core/rbac.py` | `models/user.py` [MODIFY], `deps.py` [MODIFY], `core/security.py` [EXTEND], migrations | MEDIUM -- 数据模型变更需 migration |
| PDF 导出 | `services/report_service.py`, `routers/report.py`, `templates/` | `main.py` [EXTEND] | LOW -- 完全独立 |
| 管理后台增强 | `schemas/admin.py` [EXTEND] | `routers/admin.py` [EXTEND] | LOW -- 纯增量 |
| 经典医案 | `models/medical_case.py`, `routers/cases.py`, `services/case_service.py`, `schemas/case.py` | `main.py` [EXTEND], `services/graph_service.py` [EXTEND] | LOW -- 三库同步已有先例 |
| 图谱交互增强 | 无后端新文件 | `services/graph_service.py` [EXTEND] | LOW -- 主要前端工作 |
| CI/CD | `.github/workflows/ci.yml` | 无 | LOW -- 不涉及应用代码 |

### Frontend Changes Summary

| Feature | New Files | Modified Files |
|---------|-----------|----------------|
| 引导式问诊 | `components/InquiryFlow.vue`, `composables/useInquiry.ts` | `views/Chat.vue` [MODIFY], `stores/chatStore.ts` [EXTEND] |
| 证型推理 | `components/SyndromeReasoningCard.vue` | `stores/chatStore.ts` [EXTEND] |
| 加减方推荐 | `components/FormulaModificationCard.vue` | `stores/chatStore.ts` [EXTEND] |
| RBAC | 无 | `stores/authStore.ts` [EXTEND], `router/index.ts` [MODIFY] |
| PDF 导出 | `components/ExportButton.vue`, `api/report.js` | 无 |
| 管理后台增强 | `views/AdminUsers.vue`, `views/AdminStats.vue` | `views/Admin.vue` [MODIFY] |
| 经典医案 | `views/Cases.vue`, `components/CaseCard.vue`, `api/cases.js` | `router/index.ts` [EXTEND] |
| 图谱交互增强 | 无 | `views/Graph.vue` [MODIFY] |

---

## Component 1: 引导式多轮问诊（LangGraph Subgraph + interrupt()）

### Architecture Decision: Subgraph with Checkpointer, NOT Modifying Main ReAct Graph

**Rationale:** 引导式问诊是一个确定性的状态机流程（主诉 -> 伴随症状 -> 舌脉 -> 病史），与 ReAct Agent 的自由工具调用模式根本不同。将其作为独立子图避免污染主 Agent 逻辑，且允许独立测试和演进。

**Key insight:** 当前 `build_react_agent_graph()` 在 `routers/chat.py` 模块加载时编译一次（`react_agent = build_react_agent_graph()`），没有 checkpointer（`builder.compile()` 无参数）。引入 checkpointer 是 v3.0 最大的架构变更。

### InquiryState Definition

```python
# agent/inquiry_state.py [NEW]
class InquiryPhase(str, Enum):
    CHIEF_COMPLAINT = "chief_complaint"    # 主诉
    ACCOMPANYING = "accompanying"          # 伴随症状
    TONGUE_PULSE = "tongue_pulse"          # 舌脉
    HISTORY = "history"                    # 病史
    ANALYSIS = "analysis"                  # 辨证分析

class InquiryState(TypedDict):
    phase: InquiryPhase
    symptoms: list[str]              # 收集到的症状
    tongue_features: dict | None     # 舌象特征
    pulse_features: dict | None      # 脉象特征
    medical_history: dict | None     # 既往史/过敏史
    user_id: int
    session_id: str
    messages: Annotated[list, add_messages]
```

### Subgraph Node Flow

```
START -> chief_complaint_node -> interrupt() -> accompanying_node -> interrupt()
      -> tongue_pulse_node -> interrupt() -> history_node -> interrupt()
      -> analysis_node -> END

analysis_node:
  1. 整合收集到的 symptoms + tongue_features + pulse_features
  2. 调用 graph_service.infer_syndromes() 进行证型推理
  3. 返回辨证结论 + 推荐治法 + 推荐方剂
  4. 将结论注入主 Agent 供后续问答引用
```

### Checkpointer Integration

```python
# agent/graph.py [MODIFY]:
def build_react_agent_graph(checkpointer=None):
    """构建 ReAct Agent StateGraph。checkpointer 可选，支持会话持久化。"""
    builder = StateGraph(AgentState)
    # ... existing node/edge setup ...
    return builder.compile(checkpointer=checkpointer)

# agent/inquiry_graph.py [NEW]:
def build_inquiry_graph(checkpointer):
    """构建引导式问诊子图。必须有 checkpointer 以支持 interrupt/resume。"""
    builder = StateGraph(InquiryState)
    builder.add_node("chief_complaint", chief_complaint_node)
    builder.add_node("accompanying", accompanying_node)
    builder.add_node("tongue_pulse", tongue_pulse_node)
    builder.add_node("history", history_node)
    builder.add_node("analysis", analysis_node)
    builder.add_edge(START, "chief_complaint")
    builder.add_edge("chief_complaint", "accompanying")
    builder.add_edge("accompanying", "tongue_pulse")
    builder.add_edge("tongue_pulse", "history")
    builder.add_edge("history", "analysis")
    builder.add_edge("analysis", END)
    return builder.compile(checkpointer=checkpointer)

# main.py lifespan [EXTEND]:
from langgraph.checkpoint.memory import MemorySaver
# 生产环境: from langgraph.checkpoint.postgres import PostgresSaver
# 或使用已有 Redis: from langgraph.checkpoint.redis import RedisSaver

checkpointer = MemorySaver()  # 开发阶段
app.state.checkpointer = checkpointer
app.state.inquiry_graph = build_inquiry_graph(checkpointer)
# 修改现有图编译，加入 checkpointer:
# react_agent = build_react_agent_graph(checkpointer)  -> 在 chat.py 模块级改
```

**Critical migration note:** 当前 `routers/chat.py` 在模块加载时调用 `react_agent = build_react_agent_graph()`。加入 checkpointer 后，需要将图编译延迟到 lifespan 阶段（因为 checkpointer 依赖 Redis 连接）。这意味着 `react_agent` 不能再是模块级变量，需改为从 `app.state` 获取。

```python
# routers/chat.py [MODIFY]:
# 删除: react_agent = build_react_agent_graph()  (模块级)
# 改为在 endpoint 中:
async def chat_stream(request: Request, ...):
    react_agent = request.app.state.react_agent
    config = {"configurable": {"thread_id": session_id}}
    async for mode, data in react_agent.astream(initial_state, config=config, ...):
        ...
```

### New SSE Event Types

```python
# api/sse_events.py [EXTEND]:
class SSEEventType(str, Enum):
    # ... existing 11 types ...
    INQUIRY_QUESTION = "inquiry_question"         # 问诊节点提出问题
    INQUIRY_PROGRESS = "inquiry_progress"         # 问诊阶段进度
    SYNDROME_RESULT = "syndrome_result"           # 辨证结论
    FORMULA_RECOMMENDATION = "formula_recommendation"  # 加减方推荐结果
```

### New API Endpoints

```python
# routers/chat.py [EXTEND]:

@router.post("/chat/inquiry/start")
async def inquiry_start(
    request: Request,
    question: str,
    session_id: str = Query(..., min_length=1),
    current_user: User = Depends(get_current_user),
):
    """启动引导式问诊。首次调用，系统提出主诉相关问题。"""
    inquiry_graph = request.app.state.inquiry_graph
    config = {"configurable": {"thread_id": f"inquiry_{session_id}"}}
    # 图执行到 interrupt() 处暂停，返回问诊问题

@router.post("/chat/inquiry/answer")
async def inquiry_answer(
    request: Request,
    answer: str,
    session_id: str = Query(..., min_length=1),
    current_user: User = Depends(get_current_user),
):
    """回答问诊问题，恢复被 interrupt() 暂停的流程。"""
    from langgraph.types import Command
    inquiry_graph = request.app.state.inquiry_graph
    config = {"configurable": {"thread_id": f"inquiry_{session_id}"}}
    # inquiry_graph.invoke(Command(resume=answer), config=config)
```

### Confidence: HIGH

- LangGraph `interrupt()` + `Command(resume=)` 是官方推荐 HITL 模式
- `MemorySaver` 用于开发，项目已有 Redis 可直接切 `RedisSaver`
- Subgraph 模式与现有 ReAct 图互不干扰
- interrupt 内节点需幂等设计（LLM 调用放在 interrupt 之后）

---

## Component 2: 证型推理（Neo4j Graph Traversal Extension）

### Architecture Decision: 扩展 graph_service.py + 新增 Agent Tool

**Rationale:** 已有 `get_reasoning_path()` 实现 5-hop 链查询（`Symptom -> SyndromeType -> TreatmentMethod -> Formula -> Drug`）。证型推理需要的是**加权多症状匹配**而非单症状查询。在已有 Cypher 查询模式上扩展，不需要新服务类。

### Neo4j Schema: Existing vs New

**已有节点和关系（不修改）:**

```
(:Symptom)-[:INDICATES]->(:SyndromeType)-[:APPLIES]->(:TreatmentMethod)
    -[:PRESCRIBES]->(:Formula)-[:COMPOSED_OF]->(:Drug)
(:Drug)-[:CONTAINS]->(:Ingredient)
(:Drug)-[:TREATS]->(:Symptom)
(:Drug)-[:CONFLICTS_WITH]->(:Drug)
(:Drug)-[:CONTRAINDICATED_FOR]->(:Constitution)
```

**v3.0 新增属性和关系:**

```cypher
# 1. 为 INDICATES 关系添加权重（表示症状对证型的指示强度）
# 通过数据导入脚本批量添加，不改动已有关系结构
MATCH (s:Symptom)-[r:INDICATES]->(st:SyndromeType)
SET r.weight = 1.0, r.is_primary = true

# 2. 新增经典医案节点（Component 7 详述）
(:MedicalCase)-[:DEMONSTRATES]->(:SyndromeType)
(:MedicalCase)-[:USES]->(:Formula)
(:MedicalCase)-[:PRESENTS]->(:Symptom)
```

### New Cypher Queries

```python
# graph_service.py [EXTEND]:

async def infer_syndromes(
    self,
    symptoms: list[str],
    top_k: int = 5,
) -> list[dict]:
    """基于多症状加权匹配推理证型。

    对每个输入症状，沿 INDICATES 关系找到对应证型，
    将同一证型的权重求和作为得分，按得分降序排列。
    """
    query = """
    MATCH (s:Symptom)-[r:INDICATES]->(st:SyndromeType)
    WHERE any(symptom IN $symptoms WHERE s.name CONTAINS symptom)
    WITH st,
         sum(coalesce(r.weight, 1.0)) AS score,
         count(DISTINCT s) AS matched_count,
         collect(DISTINCT s.name) AS matched_symptoms
    ORDER BY score DESC
    LIMIT $top_k
    OPTIONAL MATCH (st)-[:APPLIES]->(tm:TreatmentMethod)
    OPTIONAL MATCH (tm)-[:PRESCRIBES]->(f:Formula)
    RETURN st.name AS syndrome,
           score,
           matched_count,
           matched_symptoms,
           collect(DISTINCT tm.name) AS treatment_methods,
           collect(DISTINCT f.name) AS formulas
    """
    # ... standard async session.run pattern ...

async def get_syndrome_detail(
    self,
    syndrome_name: str,
) -> dict | None:
    """查询证型详情：关联症状、治法、方剂。"""
    query = """
    MATCH (st:SyndromeType {name: $name})
    OPTIONAL MATCH (s:Symptom)-[r:INDICATES]->(st)
    OPTIONAL MATCH (st)-[:APPLIES]->(tm:TreatmentMethod)
    OPTIONAL MATCH (tm)-[:PRESCRIBES]->(f:Formula)
    RETURN st.name AS syndrome,
           collect(DISTINCT {name: s.name, weight: coalesce(r.weight, 1.0)}) AS symptoms,
           collect(DISTINCT tm.name) AS treatments,
           collect(DISTINCT f.name) AS formulas
    """
```

### New Response Models

```python
# tools/responses.py [EXTEND]:

class SyndromeInferenceEntry(BaseModel):
    syndrome: str = Field(description="证型名称")
    score: float = Field(description="加权匹配得分")
    matched_count: int = Field(description="匹配症状数量")
    matched_symptoms: list[str] = Field(description="匹配的症状列表")
    treatment_methods: list[str] = Field(description="推荐治法")
    formulas: list[str] = Field(description="推荐方剂")

class SyndromeInferenceResponse(BaseModel):
    query_symptoms: list[str] = Field(description="输入症状列表")
    inferences: list[SyndromeInferenceEntry] = Field(description="推理结果")
    source: Literal["graph"] = "graph"
    citations: list[SourceCitation] = Field(default_factory=list)
```

### New Agent Tool

```python
# tools/syndrome_tools.py [NEW]:

@tool
async def infer_syndrome(
    symptoms: list[str],
) -> SyndromeInferenceResponse:
    """基于症状组合推理最可能的中医证型。

    通过知识图谱加权匹配，将输入症状与已知证型进行关联度评分，
    返回按匹配度排序的证型列表及对应治法、方剂。
    这是辨证论治的核心推理工具。

    Args:
        symptoms: 症状列表（如 ["头晕", "耳鸣", "口苦", "面红"]）

    Returns:
        SyndromeInferenceResponse 包含按加权得分排序的证型推理结果。
    """
    graph_service = get_service("graph_service")
    raw_results = await graph_service.infer_syndromes(symptoms)
    # ... build response ...
```

### Integration: conflict_guard Unchanged

证型推理结果会推荐治法和方剂 -> 方剂含药物名称 -> Agent 回复中包含药物名 -> `_contains_drug_names()` 检测触发 -> `conflict_guard_node` 自动执行配伍检查。**不需要修改 conflict_guard**。

### Tool Registration

```python
# tools/__init__.py [EXTEND]:
from app.tools.syndrome_tools import infer_syndrome

ALL_TOOLS = [
    # ... existing 9 tools ...
    infer_syndrome,  # 第 10 个
]
```

### Confidence: HIGH

- 扩展已有 `graph_service.py` 和 `tools/responses.py` 模式
- Cypher 加权聚合是 Neo4j 原生能力
- 工具注册通过 `ALL_TOOLS` 列表即可自动生效
- 唯一风险：INDICATES 关系的 weight 数据质量（需要领域专家审核）

---

## Component 3: 加减方推荐（Formula Modification Service）

### Architecture Decision: 新建独立 Service + 新增 Agent Tool

**Rationale:** 加减方逻辑复杂度足够独立成服务：需要基础方查询、体质禁忌过滤、药物冲突检查、随证加减规则匹配。不适合直接放在 tool 函数或 graph_service 中。

### Data Flow

```
Agent 调用 recommend_modified_formula(symptoms, constitution, base_formula?)
  |
  v
FormulaModificationService:
  1. graph_service.infer_syndromes(symptoms) -> 确定证型
  2. graph_service.find_formulas_by_symptoms(symptoms, constitution) -> 基础方
  3. graph_service.get_formula_modifications(formula_name, symptoms) -> 加减规则
  4. graph_service.get_contraindicated_drugs_for_constitution(constitution) -> 禁忌药
  5. 应用加减规则:
     - 符合条件 -> 加味药物
     - 禁忌过滤 -> 减去禁忌药物
  6. 检查最终药方配伍 (复用 detect_conflicts_in_text)
  7. 返回 ModifiedFormulaResponse
```

### Neo4j Schema for Modifications

```cypher
# 加减方规则作为关系属性存储于 Formula 节点
# 或作为独立的 Modification 节点:

(:Formula)-[:HAS_MODIFICATION]->(m:Modification {
    condition: "气虚甚",
    action: "add",
    herb: "黄芪",
    dosage_note: "倍用"
})

(:Formula)-[:HAS_MODIFICATION]->(m:Modification {
    condition: "痰多",
    action: "add",
    herb: "半夏",
    dosage_note: ""
})

(:Formula)-[:HAS_MODIFICATION]->(m:Modification {
    condition: "阳虚质",
    action: "remove",
    herb: "黄连",
    dosage_note: "去苦寒药"
})
```

### New graph_service Methods

```python
# graph_service.py [EXTEND]:

async def get_formula_modifications(
    self,
    formula_name: str,
    symptoms: list[str],
) -> list[dict]:
    """查询方剂的加减规则，按当前症状过滤匹配的规则。"""
    query = """
    MATCH (f:Formula {name: $formula})-[:HAS_MODIFICATION]->(m:Modification)
    WHERE any(s IN $symptoms WHERE m.condition CONTAINS s)
       OR m.condition = ''
    RETURN m.condition AS condition,
           m.action AS action,
           m.herb AS herb,
           m.dosage_note AS dosage_note
    """
```

### Response Models

```python
# tools/responses.py [EXTEND]:

class FormulaModification(BaseModel):
    action: Literal["add", "remove", "replace"] = Field(description="加/减/换")
    herb: str = Field(description="目标药物")
    reason: str = Field(description="加减原因")
    condition: str = Field(description="触发条件")

class ModifiedFormulaResponse(BaseModel):
    base_formula: str = Field(description="基础方剂名称")
    syndrome_type: str = Field(description="对应证型")
    original_drugs: list[str] = Field(description="原方药物")
    modifications: list[FormulaModification] = Field(description="加减方记录")
    final_drugs: list[str] = Field(description="最终药物组成")
    contraindications_applied: list[str] = Field(description="因体质禁忌移除的药物")
    has_conflicts: bool = Field(default=False, description="最终药方是否有配伍冲突")
    conflict_details: list[ConflictInfo] = Field(default_factory=list)
    source: Literal["graph"] = "graph"
    citations: list[SourceCitation] = Field(default_factory=list)
```

### Confidence: MEDIUM

- 技术实现路径清晰
- 加减方规则的数据需要从中医教材手动整理入 Neo4j（工作量大）
- Modification 节点数据需要领域专家审核质量

---

## Component 4: RBAC 角色权限

### Architecture Decision: Enum-based Role + RoleChecker Callable Dependency

**Rationale:** 当前系统使用 `is_superuser: bool` 做二元权限控制（`deps.py` 中的 `get_superuser` 依赖）。v3.0 需要 4 级角色。使用 `str, Enum` + callable `RoleChecker` 是 FastAPI 社区标准做法，与现有 `Depends(get_current_user)` 模式对接。

### New Module: core/rbac.py

```python
# core/rbac.py [NEW]:
from enum import Enum
from fastapi import Depends, HTTPException, status
from app.deps import get_current_user
from app.models.user import User

class UserRole(str, Enum):
    ADMIN = "admin"       # 管理员：全部权限
    DOCTOR = "doctor"     # 医师：问诊+医案+处方建议
    STUDENT = "student"   # 学生：只读+教学模式
    PATIENT = "patient"   # 患者：基础问诊+体质测评

class RoleChecker:
    """Reusable dependency for role-based access control."""

    def __init__(self, allowed_roles: list[UserRole]):
        self.allowed_roles = allowed_roles

    async def __call__(self, user: User = Depends(get_current_user)) -> User:
        if user.role not in [r.value for r in self.allowed_roles]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user.role}' not permitted",
            )
        return user

# 预构建常用检查器
require_admin = RoleChecker([UserRole.ADMIN])
require_doctor_or_above = RoleChecker([UserRole.ADMIN, UserRole.DOCTOR])
require_medical_staff = RoleChecker([UserRole.ADMIN, UserRole.DOCTOR, UserRole.STUDENT])
```

### User Model Migration

```python
# models/user.py [MODIFY]:
class User(Model, TimestampMixin, SoftDeleteMixin):
    # ... existing fields unchanged ...
    is_superuser = fields.BooleanField(default=False, description="是否管理员")  # 保留兼容
    role = fields.CharField(
        max_length=20,
        default="patient",
        description="用户角色: admin/doctor/student/patient",
        db_index=True,
    )
```

**Migration strategy (3 步):**

1. Aerich 生成 migration：添加 `role` 字段，默认 `"patient"`
2. 数据迁移脚本：`UPDATE users SET role='admin' WHERE is_superuser=1`
3. 过渡期保留 `is_superuser`（`get_superuser` 依赖仍可用），新代码使用 `RoleChecker`
4. 下个大版本移除 `is_superuser`

### JWT Token Extension

```python
# core/security.py [EXTEND]:
def create_access_token(
    subject: str | Any,
    role: str = "patient",      # 新增参数
    expires_delta: timedelta = None,
) -> str:
    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "role": role,            # 新增 claim
    }
    # ...

# deps.py [MODIFY] -- get_current_user 读取 role:
async def get_current_user(credentials: ...) -> User:
    # ... existing JWT decode ...
    # role from token 仅作为快速检查，数据库查询仍是权威来源
    user = await User.get_or_none(username=username)
    # ...
```

**Backward compatibility:** 老 JWT token 没有 `role` claim。`get_current_user` 中 `payload.get("role", "patient")` fallback 到 "patient"，不会破坏已登录用户。

### Route-Level Changes (Examples)

```python
# admin.py: Depends(get_superuser) -> Depends(require_admin)
# 渐进迁移，两者可共存

# cases.py (新): 医案编辑需要医师以上
@router.post("/cases", dependencies=[Depends(require_doctor_or_above)])

# chat.py: 所有已认证用户可用，不变
@router.post("/chat/stream")
async def chat_stream(..., current_user: User = Depends(get_current_user)):
```

### Frontend Impact

```typescript
// stores/authStore.ts [EXTEND]:
const role = ref<string | null>(localStorage.getItem('role'))

function login(newToken: string, newUsername: string, newRole: string) {
    role.value = newRole
    localStorage.setItem('role', newRole)
    // ... existing token/username storage
}

// router/index.ts [MODIFY]:
// 路由 meta 增加 requiredRoles:
{ path: '/admin', meta: { requiredRoles: ['admin'] } }
{ path: '/cases/new', meta: { requiredRoles: ['admin', 'doctor'] } }
// 路由守卫检查 authStore.role
```

### Permission Matrix

| Feature | admin | doctor | student | patient |
|---------|-------|--------|---------|---------|
| 基础对话 | Y | Y | Y | Y |
| 引导式问诊 | Y | Y | Y | Y |
| 体质测评 | Y | Y | Y | Y |
| 医案查看 | Y | Y | Y | N |
| 医案编辑 | Y | Y | N | N |
| 多模态（识药/舌诊） | Y | Y | Y | Y |
| PDF 导出 | Y | Y | Y (有水印) | N |
| 用户管理 | Y | N | N | N |
| 中药 CRUD | Y | N | N | N |
| 文档管理 | Y | Y | N | N |
| 使用统计 | Y | N | N | N |

### Confidence: HIGH

- FastAPI RoleChecker 是社区标准模式
- 数据库 migration 通过 Aerich 工具完成
- JWT claim 扩展是非破坏性变更（fallback 机制）

---

## Component 5: PDF 导出（Report Service）

### Architecture Decision: WeasyPrint + Jinja2 + run_in_threadpool

**Rationale:** WeasyPrint 是 Python 生态中最成熟的 HTML-to-PDF 库，支持 CSS3 和中文字体。CPU 密集型操作通过 FastAPI 的 `run_in_threadpool` 避免阻塞事件循环。完全独立组件，不影响任何现有功能。

### Component Structure

```
backend/
  app/
    services/
      report_service.py [NEW]
    routers/
      report.py [NEW]
  templates/
    consultation_report.html [NEW]
    report_styles.css [NEW]
```

### Data Flow

```
GET /api/report/consultation?session_id=xxx
  |
  v
1. 从 ChatHistory 加载该 session 的对话记录
2. 从对话记录中提取:
   - 主诉 (第一条 user 消息)
   - 辨证结论 (syndrome_result 相关内容)
   - 推荐方剂 (tool_result 中的 formula 数据)
   - 配伍警告 (conflict_warning 事件数据)
3. 查询用户体质信息
4. Jinja2 渲染 HTML 字符串
5. run_in_threadpool(weasyprint.HTML(string=html).write_pdf())
6. 返回 Response(content=pdf_bytes, media_type="application/pdf")
```

### Report Data Model

```python
# services/report_service.py [NEW]:
from dataclasses import dataclass

@dataclass(frozen=True)
class ConsultationReportData:
    session_id: str
    patient_name: str
    consultation_date: datetime
    chief_complaint: str
    symptoms: list[str]
    tongue_features: dict | None
    syndrome_diagnosis: str
    reasoning_paths: list[dict]
    recommended_formula: str
    formula_drugs: list[str]
    modifications: list[dict]
    conflict_warnings: list[dict]
    disclaimer: str  # 医疗免责声明（必须包含）
```

### Dependency

```toml
# pyproject.toml 新增:
weasyprint = ">=62.0"
```

**Platform note:** WeasyPrint 需要系统级 C 依赖（cairo, pango, gdk-pixbuf）。
- Docker: `apt-get install libpango-1.0-0 libpangocairo-1.0-0 libffi-dev`
- Windows 开发: 安装 GTK3 runtime 或 MSYS2
- CI: GitHub Actions ubuntu-latest 已预装这些依赖

### Confidence: HIGH

- 完全独立组件，零耦合风险
- WeasyPrint + Jinja2 是成熟方案
- `run_in_threadpool` 是 FastAPI/Starlette 原生支持

---

## Component 6: 管理后台增强

### Architecture Decision: 扩展现有 admin.py Router

**Rationale:** 已有 `admin.py` router 和 `get_superuser` 依赖（后续迁移到 `require_admin`）。新增用户管理和统计端点，纯增量添加。

### New Endpoints

```python
# routers/admin.py [EXTEND]:

@router.get("/users")
async def list_users(
    page: int = 1,
    page_size: int = 20,
    role: str | None = None,
    search: str | None = None,
    user: User = Depends(require_admin),
) -> dict:
    """用户列表（分页+搜索+角色过滤）。"""

@router.patch("/users/{user_id}/role")
async def update_user_role(
    user_id: int,
    role: str,
    user: User = Depends(require_admin),
) -> dict:
    """修改用户角色。"""

@router.patch("/users/{user_id}/status")
async def toggle_user_status(
    user_id: int,
    is_active: bool,
    user: User = Depends(require_admin),
) -> dict:
    """启用/禁用用户。"""

@router.get("/stats")
async def get_system_stats(
    user: User = Depends(require_admin),
) -> dict:
    """系统使用统计:
    - 总用户数/活跃用户数/各角色分布
    - 总会话数/今日会话数
    - 最近 7 天活跃趋势
    """
```

### Confidence: HIGH

---

## Component 7: 经典医案

### Architecture Decision: 遵循 Drug CRUD 三库同步模式

**Rationale:** 项目已有成熟的三库同步模式（`DrugManagementService`：MySQL + Neo4j + Qdrant 同步写入，删除按 Qdrant -> Neo4j -> MySQL 顺序）。经典医案完全复用同一模式。

### Data Model

```python
# models/medical_case.py [NEW]:
class MedicalCase(Model, TimestampMixin):
    id = fields.IntField(primary_key=True, autoincrement=True)
    title = fields.CharField(max_length=200, description="医案标题")
    source_book = fields.CharField(max_length=100, description="出处")
    patient_profile = fields.TextField(description="患者概况")
    chief_complaint = fields.TextField(description="主诉")
    symptoms = fields.JSONField(description="症状列表: list[str]")
    tongue_pulse = fields.TextField(null=True, description="舌脉描述")
    syndrome = fields.CharField(max_length=100, description="辨证结论")
    treatment_method = fields.CharField(max_length=100, description="治法")
    formula = fields.CharField(max_length=100, description="方剂名称")
    formula_drugs = fields.JSONField(description="方剂组成: list[str]")
    modifications = fields.JSONField(null=True, description="加减: list[dict]")
    outcome = fields.TextField(null=True, description="疗效记录")
    commentary = fields.TextField(null=True, description="按语/分析")
    created_by: fields.ForeignKeyRelation["User"] = fields.ForeignKeyField(
        "models.User", related_name="created_cases", null=True
    )

    class Meta:
        table = "medical_cases"
```

### Three-Database Sync

| Database | 存储内容 | 用途 |
|----------|----------|------|
| MySQL | MedicalCase 完整结构化数据 | CRUD 主表 |
| Neo4j | `(:MedicalCase)-[:DEMONSTRATES]->(:SyndromeType)` + `-[:USES]->(:Formula)` + `-[:PRESENTS]->(:Symptom)` | 图谱关联查询（"哪些医案用了四逆汤"） |
| Qdrant | `medical_cases` collection，BGE 嵌入 `title + symptoms + syndrome + commentary` | 语义搜索（"类似的肝阳上亢医案"） |

### Service

```python
# services/case_service.py [NEW]:
class CaseService:
    def __init__(self, graph_service, vector_service, cache_service):
        # 与 DrugManagementService 完全相同的 DI 模式

    async def create_case(self, data) -> tuple[MedicalCase, dict]:
        # MySQL -> Neo4j -> Qdrant (同 Drug CRUD 模式)

    async def delete_case(self, case_id: int) -> dict:
        # Qdrant -> Neo4j -> MySQL (同 Drug CRUD 删除顺序)
```

### Confidence: HIGH

- 三库同步模式已在 DrugManagementService 验证
- 数据导入可复用现有 scripts/ 下的导入脚本模式

---

## Component 8: 知识图谱交互式探索增强

### Architecture Decision: 前端 ECharts 扩展 + 后端可选深度参数

**Rationale:** 当前 `Graph.vue` 使用 ECharts force graph，`get_visual_graph(keyword)` 查询 1 度关联（LIMIT 50）。增强为点击展开（多度关联）+ 路径高亮，主要是前端 ECharts 配置和交互逻辑工作。

### Backend Extension

```python
# graph_service.py [EXTEND]:

async def get_visual_graph(
    self,
    keyword: str,
    depth: int = 1,  # 新增参数，默认 1 保持向后兼容
) -> dict:
    """depth 参数控制查询跳数。"""
    limit = 50 * depth  # 深度越大允许更多结果
    query = f"""
    MATCH (n)-[r*1..{depth}]-(m)
    WHERE n.name CONTAINS $keyword
    UNWIND r AS rel
    WITH startNode(rel) AS source, endNode(rel) AS target, type(rel) AS rel_type
    RETURN DISTINCT source.name AS s_name, labels(source)[0] AS s_label,
           rel_type, target.name AS t_name, labels(target)[0] AS t_label
    LIMIT {limit}
    """
    # ... 复用现有的 nodes_dict + links 构建逻辑 ...

async def get_shortest_path(
    self,
    source_name: str,
    target_name: str,
) -> dict:
    """查询两个节点之间的最短路径。"""
    query = """
    MATCH path = shortestPath((a)-[*..5]-(b))
    WHERE a.name = $source AND b.name = $target
    RETURN [n IN nodes(path) | n.name] AS node_names,
           [r IN relationships(path) | type(r)] AS rel_types
    """
```

### Frontend Implementation Notes

```
Graph.vue [MODIFY]:
  1. 节点点击事件 -> 调用 /api/graph?keyword=nodeName&depth=2
  2. 增量合并新节点到现有图（不替换整个图）
  3. 新展开的节点用半透明/小尺寸区分层级
  4. 路径高亮: 选中两个节点 -> 调用 /api/graph/path
     -> 高亮路径上的节点和边 (ECharts lineStyle/itemStyle 动态修改)
  5. 右侧面板: 显示选中节点的详情（属性、关联数据）
```

### Confidence: HIGH

- ECharts 原生支持节点/边动态样式和交互
- Neo4j shortestPath 是内置算法
- 主要工作量在前端

---

## Component 9: CI/CD Pipeline

### Architecture Decision: GitHub Actions with Service Containers

**Rationale:** 项目已在 GitHub 托管。GitHub Actions 原生支持 service containers（MySQL, Redis），无需额外 CI 服务。使用 `uv` 加速依赖安装。

### Workflow Structure

```yaml
# .github/workflows/ci.yml
name: CI

on:
  push:
    branches: [main, zhq_dev]
  pull_request:
    branches: [main]

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.11" }
      - run: pip install ruff
      - run: ruff check backend/
      - run: ruff format --check backend/

  backend-test:
    needs: lint
    runs-on: ubuntu-latest
    services:
      mysql:
        image: mysql:8.4
        env:
          MYSQL_ROOT_PASSWORD: root
          MYSQL_DATABASE: tcm_rag
        ports: ["3306:3306"]
        options: --health-cmd="mysqladmin ping" --health-interval=10s
      redis:
        image: redis:7
        ports: ["6379:6379"]
    env:
      DB_HOST: 127.0.0.1
      DB_PASSWORD: root
      SECRET_KEY: ci-test-key-not-for-production
      REDIS_URL: redis://localhost:6379/0
      LLM_API_KEY: fake-key-for-ci
      NEO4J_URI: neo4j://localhost:7687
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.11" }
      - name: Install uv
        run: pip install uv
      - name: Install dependencies
        run: cd backend && uv sync
      - name: Run tests
        run: cd backend && pytest tests/ -v --tb=short -x

  frontend-lint-test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: "20" }
      - run: cd frontend && npm ci
      - run: cd frontend && npm run test
      - run: cd frontend && npm run build
```

**Design decisions:**
- Neo4j 和 Qdrant 不作为 CI service container（资源开销大），单元测试通过 mock 覆盖
- `uv sync` 用于安装（比 pip install 快 10-100x）
- 前端 lint + test + build 合并为一个 job（省 npm ci 时间）
- `fail-fast: true`（默认）-- 一个 job 失败立即取消其他

### Confidence: HIGH

- 标准 GitHub Actions 做法
- 不涉及应用代码变更

---

## Cross-Cutting: State Management Evolution

### AgentState Extension

```python
# agent/state.py [EXTEND]:
class AgentState(TypedDict):
    # --- 现有 11 字段不修改 ---
    messages: Annotated[list, add_messages]
    question: str
    iterations: int
    max_iterations: int
    tool_call_history: list[dict]
    conflicts_checked: bool
    is_chat: bool
    entities: list[str]
    user_id: int
    metrics: MetricsAccumulator
    model_tier: str

    # --- v3.0 新增字段 ---
    syndrome_result: dict | None       # 辨证结论（来自 infer_syndrome 工具）
    formula_modifications: list[dict]  # 加减方记录
    inquiry_data: dict | None          # 从问诊子图传入的结构化数据
```

新增 3 个字段。因为 TypedDict 是结构化类型，旧代码通过 `state.get("syndrome_result")` 访问不存在的键时返回 `None`，不会报错。

### SSE Event Types Extension

```python
class SSEEventType(str, Enum):
    # --- 现有 11 个不修改 ---
    AGENT_START = "agent_start"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    CONTENT = "content"
    CONFLICT_WARNING = "conflict_warning"
    SOURCES = "sources"
    IMAGE_PROCESSING = "image_processing"
    IMAGE_RESULT = "image_result"
    TONGUE_RESULT = "tongue_result"
    DONE = "done"
    ERROR = "error"

    # --- v3.0 新增 ---
    INQUIRY_QUESTION = "inquiry_question"
    INQUIRY_PROGRESS = "inquiry_progress"
    SYNDROME_RESULT = "syndrome_result"
    FORMULA_RECOMMENDATION = "formula_recommendation"
```

### Service Registry Extension

```python
# main.py lifespan [EXTEND]:
register_services({
    # ... existing 12 services unchanged ...
    "case_service": app.state.case_service,           # 医案服务
    "report_service": app.state.report_service,       # PDF 报告服务
    "formula_modification_service": app.state.formula_modification_service,
})
```

---

## Anti-Patterns to Avoid

### Anti-Pattern 1: 在主 ReAct Graph 中添加问诊节点

**What:** 把引导式问诊的 4 个阶段作为 node 加入现有 `build_react_agent_graph()`。
**Why bad:** ReAct Agent 是自由工具调用模式（`should_continue` 路由到 tools/conflict_guard/end），问诊是确定性状态机（固定阶段顺序）。混在一起导致 `should_continue` 路由逻辑指数级复杂化，且无法独立测试问诊流程。
**Instead:** 独立子图 `build_inquiry_graph()`，完成后将结果注入主 Agent 状态。

### Anti-Pattern 2: 在 JWT Token 中存储完整权限列表

**What:** 把 `["can_view_drugs", "can_edit_cases", ...]` 全放进 JWT payload。
**Why bad:** Token 膨胀 + 权限变更需要重新颁发 token + 无法实时撤销权限。
**Instead:** Token 只存 `role` 字符串，权限在后端由 `RoleChecker` 根据 role 判断。角色变更后，下次 token 刷新即生效。

### Anti-Pattern 3: 为每个新功能创建独立的 SSE 流端点

**What:** `/api/chat/inquiry/stream`, `/api/chat/syndrome/stream`, `/api/chat/formula/stream`...
**Why bad:** 前端需要维护多个 EventSource 连接，事件模型碎片化。
**Instead:** 统一使用 `/api/chat/stream` 端点，通过 SSEEventType 枚举区分事件语义。问诊流需要独立端点（因为是不同的图），但使用相同的 SSE 事件格式。

### Anti-Pattern 4: 直接在 Python 代码中硬编码加减方规则

**What:** 把 "如果气虚甚则加黄芪" 这种规则写成 Python if-else 链。
**Why bad:** 规则不可维护、不可搜索、不可扩展、领域专家无法参与审核。
**Instead:** 将加减规则作为 Neo4j 节点和关系存储，通过 Cypher 查询匹配。

### Anti-Pattern 5: 将 react_agent 保持为模块级全局变量

**What:** 引入 checkpointer 后仍在 `routers/chat.py` 模块顶部编译图。
**Why bad:** Checkpointer 可能依赖 Redis 连接（lifespan 阶段才可用）。模块加载时 Redis 尚未初始化。
**Instead:** 在 `lifespan` 中编译图，存入 `app.state`。路由中通过 `request.app.state.react_agent` 访问。

---

## Suggested Build Order (Based on Dependencies)

```
Phase 1: CI/CD + RBAC (基础设施)
  理由:
  - CI/CD 先行: 后续所有代码变更都有自动化验证（lint + test）
  - RBAC 先行: 后续所有新端点的权限都依赖角色系统
  - 两者互相独立，可并行开发

Phase 2: Checkpointer + 引导式问诊 (核心架构变更)
  理由:
  - 引入 checkpointer 是最大的架构变更（修改 graph.py 编译 + chat.py 图获取方式）
  - 问诊流程是辨证论治的入口，后续证型推理依赖问诊收集的症状
  - 需要尽早验证 interrupt/resume 机制与现有 SSE 流的兼容性
  依赖: RBAC (问诊端点需要权限)

Phase 3: 证型推理 + 加减方推荐 (核心业务逻辑)
  理由:
  - 证型推理依赖 Phase 2 收集的症状数据
  - 加减方依赖证型推理结果
  - 两者是链式依赖，但可以在同一阶段实现
  依赖: 问诊流程 (数据来源), graph_service (已有)

Phase 4: 经典医案 + PDF 导出 + 管理后台增强 (产品化)
  理由:
  - 医案数据为教学模式提供素材，但不阻塞核心辨证功能
  - PDF 导出依赖问诊 + 辨证结果（Phase 2 + 3 的产出）
  - 管理后台增强依赖 RBAC (Phase 1)
  - 三者互相独立，可并行开发
  依赖: RBAC, 辨证结论 (数据来源)

Phase 5: 图谱交互增强 (独立前端工作)
  理由:
  - 纯前端 ECharts 交互增强，后端只需可选的 depth 参数
  - 与业务逻辑解耦，可与任何阶段并行
  - 锦上添花性质，优先级最低
  依赖: 无（后端 API 向后兼容）
```

**Phase ordering rationale:**

1. **RBAC + CI/CD 在第一阶段**: 这两者是"乘数效应"组件 -- CI/CD 保护后续所有变更不引入回归，RBAC 保护后续所有端点的权限边界。越早引入，后续阶段受益越大。
2. **Checkpointer 在第二阶段**: 这是对 `build_react_agent_graph()` 和 `routers/chat.py` 最侵入性的变更。越早做完，后续阶段在稳定基础上构建。延后会导致所有新功能都在不确定的架构基础上开发。
3. **问诊 -> 推理 -> 加减方是严格链式依赖**: 推理需要问诊收集的症状，加减方需要推理的证型。顺序不可调换。
4. **医案/PDF/管理后台可并行**: 它们依赖 Phase 1-3 的产出，但互相之间无依赖。可以分配给不同开发者并行推进。

---

## Sources

- [LangGraph interrupt() API - 官方 HITL 文档](https://langchain.com)
- [LangGraph MemorySaver/RedisSaver Checkpointer](https://langchain.com)
- [FastAPI RBAC Dependency Injection Pattern](https://medium.com)
- [WeasyPrint + FastAPI async 集成](https://stackoverflow.com)
- [GitHub Actions CI/CD for Python FastAPI](https://github.com)
- [中医辨证论治知识图谱 Neo4j Schema 设计](https://core.ac.uk)
- 项目源码直接阅读: `agent/graph.py`, `agent/state.py`, `agent/nodes.py`, `services/graph_service.py`, `tools/registry.py`, `tools/responses.py`, `tools/retrieval_tools.py`, `models/user.py`, `core/security.py`, `deps.py`, `main.py`, `routers/chat.py`, `routers/admin.py`, `api/sse_events.py`, `api/event_mapper.py`, `agent/prompts.py`, `stores/chatStore.ts`, `stores/authStore.ts`

---

*Architecture analysis: 2026-04-09 for v3.0 milestone*
