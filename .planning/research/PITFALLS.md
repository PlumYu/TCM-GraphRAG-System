# Domain Pitfalls

**Domain:** TCM-GraphRAG System v3.0 -- 辨证论治推理链、RBAC 权限、中医教学、CI/CD
**Project:** TCM-GraphRAG-System v3.0
**Researched:** 2026-04-09

---

## Critical Pitfalls

Mistakes that cause rewrites, data corruption, or system-wide breakage.

---

### Pitfall 1: 引导式问诊 State Machine 与 ReAct Agent 流冲突

**What goes wrong:** 引导式问诊（主诉 -> 伴随 -> 舌脉 -> 病史）需要一个线性/半线性的状态机来驱动多轮追问，但现有 ReAct Agent 是自由形式循环：`triage -> agent -> tools -> update_state -> agent`。如果在同一个 StateGraph 里同时容纳两种控制流，问诊状态机的"必须追问舌象"逻辑和 ReAct 的"LLM 自己决定下一步"逻辑会互相覆盖。

**Why it happens:** 现有 `AgentState` 有 11 个字段（`messages`, `question`, `iterations`, `tool_call_history`, `conflicts_checked`, `is_chat`, `entities`, `user_id`, `metrics`, `model_tier`, `max_iterations`），完全围绕 ReAct 循环设计。引导式问诊需要额外的状态：`consultation_phase`（当前问诊阶段）、`collected_symptoms`（已收集症状）、`pending_questions`（待追问事项）。直接往 `AgentState` 里塞这些字段会导致：
1. ReAct 节点读到问诊状态字段时行为不可预测
2. 问诊节点需要阻止 LLM 自动调用工具，但 `agent_node` 总是 `bind_tools(ALL_TOOLS)`
3. `should_continue` 的三路分支（tools / conflict_guard / end）无法路由到"继续追问"

**Consequences:**
- 问诊流程在第二轮追问时跳回 ReAct 循环，LLM 忽略结构化问诊直接给出诊断
- 用户回答了"舌苔黄腻"，但 agent 没有记录到 `collected_symptoms`，推理链丢失上下文
- 冲突守卫 `conflict_guard_node` 在问诊阶段被意外触发（因为用户提到了药名），打断问诊流程
- 前端 SSE 事件流收到混乱的事件序列——问诊追问和工具调用交替出现

**Prevention:**
1. **用 LangGraph subgraph 隔离**：创建独立的 `ConsultationGraph`（StateGraph），定义 `ConsultationState`（包含 `phase`, `collected_data`, `pending_questions`），作为 subgraph 嵌入主图。triage 节点增加第三路分支 `"consultation"` 路由到子图
2. **不扩展 AgentState**：`ConsultationState` 是子图内部状态，不污染 `AgentState`。子图完成后输出结构化问诊结果（`ConsultationResult`），注入 `AgentState.messages` 作为 context 传递给 ReAct 循环
3. **问诊阶段禁用工具调用**：子图的 agent 节点不 `bind_tools`，只做纯对话推理
4. **新增 SSE 事件类型**：`consultation_question`（追问事件）和 `consultation_complete`（问诊完成），前端据此切换 UI 模式

**Detection:** 集成测试：发送"我最近头晕"，验证系统进入问诊子图且连续追问 3-4 轮，不提前跳到 ReAct 循环。

**Phase mapping:** 辨证论治阶段 -- 架构设计必须先于任何节点实现。

---

### Pitfall 2: RBAC 迁移破坏所有现有用户的认证

**What goes wrong:** 现有 User 模型只有 `is_superuser: bool` 字段，迁移到 RBAC（admin/doctor/student/patient 四角色）时，如果不提供 `default` 值或迁移脚本处理不当，会导致：
1. 现有用户的 `role` 字段为 NULL，JWT token 解析时崩溃
2. 前端 authStore 没有 `role` 字段，路由守卫失效
3. `get_superuser` 依赖检查 `user.is_superuser`，如果直接删除这个字段换成 `role`，所有管理员操作立即失效

**Why it happens:** 现有认证链条极其紧密：
- `deps.py::get_current_user()` 通过 JWT sub 字段查 User，返回 User 对象
- `deps.py::get_superuser()` 检查 `user.is_superuser`
- `admin.py` 所有端点 `Depends(get_superuser)`
- `auth.py::register()` 硬编码 `is_superuser=False`
- `auth.py::login()` 返回的 Token 只包含 `access_token` + `token_type` + `username`
- 前端 `authStore.ts` 只存 `token` + `username`，没有角色信息
- JWT payload 只有 `{exp, sub}` 两个字段，没有 role

**Consequences:**
- 数据库 migration 如果没有 default 值，Aerich 生成的 ALTER TABLE 在非空约束下会失败
- 如果直接在 JWT 里加 role claim，所有已发放的 token 没有 role 字段，`jwt.decode` 不报错但 `payload.get("role")` 返回 None，权限检查静默放行
- 前端不知道用户角色，无法做条件渲染（医师看到问诊面板，学生看到教学面板）

**Prevention:**
1. **渐进式迁移**：
   - Step 1: 给 User 模型添加 `role = fields.CharField(max_length=20, default="patient")`，保留 `is_superuser` 字段不删
   - Step 2: 写 Aerich 数据迁移脚本：`UPDATE users SET role='admin' WHERE is_superuser=TRUE`
   - Step 3: 新建 `require_role(roles: list[str])` 依赖函数，和 `get_superuser` 并存
   - Step 4: 逐个端点从 `Depends(get_superuser)` 迁移到 `Depends(require_role(["admin"]))`
   - Step 5: 所有端点迁移完毕后，再删除 `is_superuser` 字段
2. **JWT payload 添加 role**：`create_access_token` 中 `to_encode = {"exp": expire, "sub": str(subject), "role": role}`。向下兼容：如果 payload 没有 `role` 字段，fallback 查数据库
3. **前端 login 响应扩展**：Token 返回时附带 `role` 字段，`authStore` 增加 `role` ref 并持久化到 localStorage
4. **不要一次性切换**：保持 `is_superuser` 和 `role` 双字段运行至少一个阶段，确认无回归后再删除旧字段

**Detection:** 单元测试：用 v2.1 生成的 JWT（无 role 字段）调用 v3.0 的 `get_current_user`，验证不报错且 fallback 查库获取 role。

**Phase mapping:** RBAC 阶段 -- 必须是该阶段第一个任务，后续所有权限功能依赖此基础。

---

### Pitfall 3: 证型推理过度依赖 LLM 而非图谱推理

**What goes wrong:** 开发者用 LLM 的 prompt 做证型推理（"根据以下症状判断证型"），而不是利用 Neo4j 已有的 `Symptom -[:INDICATES]-> SyndromeType -[:APPLIES]-> TreatmentMethod -[:PRESCRIBES]-> Formula` 推理链。结果系统退化为一个带 RAG 装饰的 ChatGPT 包装器，核心价值（可解释性和准确性）丧失。

**Why it happens:** 现有 `get_reasoning_path` 工具已经有 5-hop Cypher 查询（`graph_service.py` 第 211-249 行），但它是被动的——只有 LLM 主动决定调用 `get_reasoning_path` 工具时才执行。在引导式问诊流程中，开发者容易走捷路：收集完症状后直接把 `collected_symptoms` 拼成 prompt 让 LLM 判断证型，跳过图谱查询。

**Consequences:**
- 系统丧失可解释性：用户看不到"头晕 -> 肝阳上亢 -> 平肝潜阳 -> 天麻钩藤饮"推理链，只看到 LLM 的文字叙述
- 结果不可复现：同一组症状，不同 LLM 供应商或不同温度参数会给出不同证型
- 与项目 Core Value 直接矛盾："必须基于知识图谱和向量检索返回有据可查的回答"
- 误诊风险：LLM 的中医知识来自训练数据，可能混淆相近证型（如肝阳上亢 vs 肝火上炎）

**Prevention:**
1. **图谱推理优先原则**：问诊完成后，首先用收集到的症状列表执行图谱 Cypher 查询，获取所有匹配的证型推理链
2. **LLM 只做排序和解释**：把图谱返回的 N 条推理链作为 context 传给 LLM，让它选择最匹配的并生成人类可读的解释，而不是让 LLM 从零推理
3. **图谱增强**：当前 Neo4j 可能缺少足够的 Symptom->SyndromeType 关系。在数据初始化阶段扩充这些关系，而不是让 LLM 弥补图谱的不足
4. **可解释性断言**：每个诊断结果必须附带至少一条图谱推理路径。如果图谱查询返回空（无匹配证型），明确告知用户"当前知识图谱未覆盖该组合"，不让 LLM 补位

**Detection:** 在 SSE 事件中检查：每个包含证型推理的回答是否附带 `source_type="graph"` 的 citation。如果 citation 全部来自 vector 或缺失，说明推理走了 LLM 捷径。

**Phase mapping:** 辨证论治阶段 -- 图谱数据扩充是前置依赖，推理逻辑是核心实现。

---

### Pitfall 4: 加减方推荐不经过现有配伍禁忌检测

**What goes wrong:** 经典方剂加减（如"六味地黄丸去泽泻加杜仲"）产生一个修改后的药物组合。这个新组合必须经过十八反/十九畏配伍禁忌检测，但 `conflict_guard_node` 只在 ReAct 循环的 `should_continue` 路由中触发，问诊子图的加减方流程不经过这个守卫。

**Why it happens:** 现有冲突检测依赖两个机制：
1. `should_continue` 检查 `_contains_drug_names(state)` 且 `conflicts_checked == False` 时路由到 `conflict_guard_node`
2. `_contains_drug_names` 检查 `DRUG_LIST` 中 28 个硬编码药名

加减方的问题：
- 新加的药（如杜仲）可能不在 `DRUG_LIST` 里，bypass 冲突检测
- 加减方推荐可能在问诊子图中完成，根本不经过主图的 `should_continue`
- `conflict_guard_node` 只调用 `check_drug_conflicts` 工具，但该工具接收的是从消息文本中提取的药名，不是结构化的方剂组合

**Consequences:**
- 系统推荐"半夏+附子"的加减方（十八反）却不发出警告
- 用户信任系统的安全性保证，但加减方绕过了安全层
- 医疗安全事故风险

**Prevention:**
1. **加减方生成后必须调用冲突检测**：作为子图的强制最终节点，不依赖 LLM 决定是否检查
2. **结构化冲突检测**：创建新工具 `check_formula_conflicts(drug_list: list[str])`，接收精确的药物列表而不是从自然语言文本中提取
3. **动态药物列表**：`DRUG_LIST` 从 Neo4j 启动时加载（查询所有 Drug 节点名称），而不是硬编码 28 个
4. **子图-主图冲突联动**：子图输出 `ConsultationResult` 时，包含完整的推荐药物列表，主图在接收后强制执行冲突检测

**Detection:** 集成测试：构造一个问诊场景，使加减方结果包含十八反药物对，验证系统在最终输出前发出 `conflict_warning` SSE 事件。

**Phase mapping:** 辨证论治阶段 -- 加减方推荐和冲突检测必须同步实现，不能先做推荐后补检测。

---

### Pitfall 5: PDF 导出阻塞 FastAPI 异步事件循环

**What goes wrong:** 问诊记录 PDF 导出（含推理路径、药方、证型分析）使用 WeasyPrint/FPDF2 等库生成。这些库是 CPU 密集型的同步操作，直接在 `async def` 路由中调用会阻塞事件循环。一个用户导出 PDF 时，所有其他用户的 SSE 聊天流和 API 请求全部挂起。

**Why it happens:** 开发者在 FastAPI 的 `async def export_pdf()` 路由中直接调用 `HTML(string=html_content).write_pdf()`。FastAPI 的单线程事件循环被 PDF 渲染（通常 2-10 秒）完全阻塞。这个问题在本地开发时不明显（单用户），但多用户场景下立即暴露。

**Consequences:**
- 一个用户导出 PDF 期间，所有 SSE 流暂停推送（因为 `yield` 无法执行）
- 如果 PDF 渲染因内存问题挂死，整个 API 不可用
- 前端 SSE 连接超时断开，用户看到"连接中断"

**Prevention:**
1. **`asyncio.to_thread()` 包装**：将 PDF 生成函数封装在 `await asyncio.to_thread(generate_pdf_sync, data)` 中，offload 到线程池
2. **更好的方案 -- ProcessPoolExecutor**：PDF 渲染是 CPU 密集型，GIL 限制线程池效果。使用 `ProcessPoolExecutor` 真正并行
3. **超时保护**：PDF 生成设置 30 秒超时，超时则返回错误而不是无限等待
4. **异步任务模式**：大型 PDF（含多个推理路径图表）走异步任务——返回 task_id，前端轮询或 SSE 推送完成通知，完成后提供下载链接
5. **选择轻量库**：FPDF2 比 WeasyPrint 轻量得多（不需要 Cairo/Pango），足以满足中医问诊记录的排版需求

**Detection:** 负载测试：同时运行 5 个 SSE 聊天流 + 1 个 PDF 导出请求，监控 SSE 事件的推送延迟是否出现尖峰。

**Phase mapping:** 辨证论治阶段（PDF 导出功能）。架构决策先于实现。

---

### Pitfall 6: 医案数据模型不接入现有检索管线

**What goes wrong:** 经典医案（结构化录入的临床案例）只存入 MySQL 作为记录展示，没有嵌入到 Qdrant 向量库，也没有在 Neo4j 中建立和现有知识图谱的关联。结果用户问"有没有类似我这种情况的医案"时，混合检索完全检索不到医案数据。

**Why it happens:** 医案和中药是不同的数据类型。中药数据已经有完整的三库同步管线（MySQL + Neo4j + Qdrant），但医案数据的结构不同：
- 中药：名称、性味归经、功效（结构化属性）
- 医案：主诉、辨证过程、处方、疗效评价（叙事性文本 + 结构化字段）

开发者可能只做 MySQL CRUD 而忽略向量化和图谱关联。

**Consequences:**
- 医案数据成为孤岛，对 RAG 系统没有贡献
- 问诊推理无法参考类似病例，失去教学价值
- 已有的混合检索管线和 RRF 融合对医案无效

**Prevention:**
1. **医案向量化**：将医案的关键字段（主诉 + 辨证分析 + 处方）拼接后嵌入 Qdrant，存入专用 collection `tcm_cases`
2. **医案图谱关联**：在 Neo4j 中创建 `Case` 节点，通过 `[:HAS_SYNDROME]` 关联证型、`[:USES_FORMULA]` 关联方剂，融入现有推理链
3. **混合检索扩展**：`HybridRetrievalService` 增加 `tcm_cases` collection 作为检索源，RRF 融合时与 `tcm_drugs` 和 `documents` 并列
4. **遵循现有 DI 模式**：新建 `CaseService`，在 `lifespan` 中注册，通过 `register_services` 注入

**Detection:** 录入 5 个医案后，执行混合检索查询"头晕耳鸣腰膝酸软"，检查结果中是否包含 `source_type="case"` 的条目。

**Phase mapping:** 中医教学阶段 -- 数据模型设计必须考虑三库集成，不能只做 MySQL CRUD。

---

## Moderate Pitfalls

---

### Pitfall 7: 知识图谱 UI 改动破坏现有 ECharts 可视化

**What goes wrong:** 为支持新的节点类型（SyndromeType、TreatmentMethod、Formula、Case），修改 `Graph.vue` 中的 `categories` 和 `renderGraph` 逻辑时，破坏了对现有三种节点类型（Drug/Ingredient/Symptom）的渲染。

**Why it happens:** `Graph.vue` 中硬编码了三个 category：
```javascript
const categories = [
  { name: '中药', itemStyle: { color: '#3b82f6' } },
  { name: '成分', itemStyle: { color: '#10b981' } },
  { name: '症状', itemStyle: { color: '#f59e0b' } }
]
```
`renderGraph` 中的映射逻辑也是三路 if-else：
```javascript
let cat = node.category === 'Drug' ? '中药' : (node.category === 'Ingredient' ? '成分' : '症状')
```
这意味着任何新节点类型都会被错误地归类为"症状"（else 兜底）。

**Consequences:**
- SyndromeType 节点显示为"症状"颜色和图标，用户无法区分
- 新的关系类型（INDICATES, APPLIES, PRESCRIBES）在 tooltip 中显示原始英文标签而不是中文
- 如果 `get_visual_graph` 返回的 links 中包含新关系类型，`formattedLinks` 的翻译逻辑只处理 CONTAINS 和 TREATS，其余保持原始值

**Prevention:**
1. **数据驱动 category 映射**：用 Map 对象替代 if-else 链
   ```javascript
   const categoryMap = {
     'Drug': '中药', 'Ingredient': '成分', 'Symptom': '症状',
     'SyndromeType': '证型', 'TreatmentMethod': '治法',
     'Formula': '方剂', 'Case': '医案'
   }
   ```
2. **ECharts series 配置外移**：categories 数组从 Map 动态生成，新增节点类型只需修改一处
3. **后端 `get_visual_graph` 扩展**：增加参数控制查询深度和节点类型过滤，避免返回过多新类型节点导致图谱过于复杂
4. **渐进式测试**：每增加一种节点类型，手动在图谱页面搜索一个已知关联该类型的关键词，验证渲染正确

**Detection:** 搜索一个包含推理链的关键词（如某证型名称），检查图谱中是否出现正确颜色和标签的节点。

**Phase mapping:** 辨证论治阶段 -- 在 Neo4j 扩充新节点类型时同步更新前端可视化。

---

### Pitfall 8: CI/CD 管线不处理 GPU 依赖测试

**What goes wrong:** GitHub Actions 标准 runner 没有 GPU。现有 296 个测试中，`conftest.py` 通过 `sys.modules` mock 掉 `VectorService`（含 BGE 嵌入模型），但没有系统性地标记哪些测试需要 GPU、哪些不需要。CI 管线要么全跑（因缺少 GPU 模块导入失败）、要么全 mock（失去集成测试价值）。

**Why it happens:** 现有 `conftest.py` 用 `sys.modules["app.services.vector_service"] = MagicMock()` 在模块级 mock 掉整个 VectorService，这意味着所有测试都不会真正加载嵌入模型。但 v3.0 新增的功能（问诊流程集成测试、证型推理端到端测试）可能需要真正的 Neo4j 和向量检索来验证正确性。同时，重排序模型（bge-reranker-v2-m3）也需要 GPU。

**Consequences:**
- CI 管线在 `import torch` 时失败（如果 runner 没装 torch CPU 版本）
- 如果全 mock，新功能的集成测试失去意义——mock 总是返回预设值
- 如果不分层，CI 运行时间过长（GPU runner 昂贵且有限）

**Prevention:**
1. **测试分层标记**：
   ```python
   # conftest.py
   @pytest.mark.unit        # 纯逻辑，无外部依赖
   @pytest.mark.integration # 需要数据库连接（Docker 容器）
   @pytest.mark.gpu         # 需要 CUDA GPU
   ```
2. **CI 管线分级**：
   - **PR 检查（必过）**：`pytest -m "not integration and not gpu"` -- lint + 单元测试，2 分钟
   - **合并后（必过）**：`pytest -m "not gpu"` + Docker 容器数据库 -- 含集成测试，5 分钟
   - **每夜/手动（非阻塞）**：`pytest` 全量 -- self-hosted GPU runner，15 分钟
3. **torch CPU fallback**：在 CI 环境安装 `torch` 的 CPU 版本（`pip install torch --index-url https://download.pytorch.org/whl/cpu`），嵌入模型在 CPU 上可运行（只是慢），用于集成测试
4. **conftest.py 改造**：用 `pytest.fixture` 条件判断替代 `sys.modules` hack
   ```python
   @pytest.fixture
   def vector_service():
       if os.getenv("CI") and not torch.cuda.is_available():
           return MockVectorService()
       return VectorService()  # 真实服务
   ```

**Detection:** 在 GitHub Actions 中运行 `pytest --co -q` 列出所有测试，确认标记覆盖率。

**Phase mapping:** CI/CD 阶段 -- 测试标记是管线设计的前置依赖。

---

### Pitfall 9: 现有用户的角色迁移数据一致性

**What goes wrong:** 现有数据库中的用户只有 `is_superuser` 布尔字段。迁移到四角色系统时，如何确定现有普通用户（`is_superuser=False`）应该是 `patient` 还是 `student` 或 `doctor`？错误的默认赋值导致权限错配。

**Why it happens:** `is_superuser=True` 的用户明确对应 `admin` 角色，但 `is_superuser=False` 的用户可能有三种身份。没有历史数据可以区分。如果简单地全部赋值为 `patient`，那些实际是医师或学生的用户需要手动升级角色，但升级功能本身依赖 RBAC 系统已经就位。

**Consequences:**
- 鸡生蛋问题：角色管理 UI 需要 RBAC 工作，但 RBAC 需要角色数据正确
- 如果默认都是 patient，某些用户登录后发现自己没有了之前的管理权限（因为 is_superuser 被弃用）
- 如果迁移脚本有 bug，admin 用户被降级为 patient，无人能进入管理后台修复

**Prevention:**
1. **保守默认值**：所有 `is_superuser=False` 用户默认 `role="patient"`，`is_superuser=True` 用户默认 `role="admin"`。这是唯一能从现有数据推断的映射
2. **双字段过渡期**：保留 `is_superuser` 字段至少一个版本，`get_superuser` 同时检查 `role=="admin" OR is_superuser==True`
3. **管理员自助升级**：admin 用户登录后可以在管理后台将其他用户角色从 patient 升级为 doctor/student
4. **迁移脚本验证**：迁移前后各执行一次 `SELECT COUNT(*) FROM users GROUP BY role`，确认数字一致
5. **回滚计划**：保留 `is_superuser` 字段数据，如果 RBAC 出问题可以回退到旧逻辑

**Detection:** 迁移后用旧 JWT token（无 role 字段）登录，验证系统 fallback 到数据库查询角色且功能正常。

**Phase mapping:** RBAC 阶段 -- 数据迁移是第一步，必须在代码改动之前或同时完成。

---

### Pitfall 10: 问诊流程的前端状态管理与现有 chatStore 冲突

**What goes wrong:** 现有 `chatStore` 管理的是自由对话模式：`messages`, `activeToolCalls`, `isStreaming`。引导式问诊需要额外的 UI 状态：当前问诊阶段、进度指示器、已收集症状摘要、"跳过此问题"按钮状态。如果把这些状态全塞进 `chatStore`，会导致状态爆炸和 SSE 事件处理混乱。

**Why it happens:** `useSSEStream.ts` 的 `handleEvent` 函数是一个 switch-case，处理 11 种事件类型。新增问诊事件（`consultation_question`, `consultation_progress`, `consultation_complete`）后，switch-case 膨胀且事件之间的状态依赖变得复杂。例如：
- 问诊阶段不应该显示 `activeToolCalls`
- `consultation_complete` 后需要切换回正常聊天模式
- 如果用户在问诊途中手动输入一条不相关的消息，系统应该如何处理？

**Consequences:**
- 前端在问诊阶段和自由对话之间切换时出现闪烁或状态残留
- `clearSSEState()` 清除了问诊进度数据
- 问诊和聊天的消息混在同一个 `messages` 数组中，历史记录回放时无法区分

**Prevention:**
1. **独立的 consultationStore**：创建 `consultationStore.ts`，管理问诊专属状态（`phase`, `collectedSymptoms`, `isConsulting`, `consultationHistory`）
2. **SSE 事件路由**：`handleEvent` 根据事件类型前缀路由到不同 store
   ```typescript
   if (event.type.startsWith('consultation_')) {
     consultationStore.handleEvent(event)
   } else {
     // existing chatStore logic
   }
   ```
3. **UI 模式切换**：Chat.vue 根据 `consultationStore.isConsulting` 切换渲染模式——问诊模式显示问诊面板，对话模式显示原有聊天界面
4. **问诊消息标记**：后端在存储问诊消息到 ChatHistory 时增加 `message_type` 字段区分普通对话和问诊对话

**Detection:** 用户完成一次完整问诊后，切换到另一个普通聊天 session，检查问诊相关状态是否完全清除。

**Phase mapping:** 辨证论治阶段 -- 前端架构设计和后端子图设计同步进行。

---

### Pitfall 11: Neo4j 图谱扩充新节点类型但缺少索引和约束

**What goes wrong:** 辨证论治需要在 Neo4j 中添加新节点类型（SyndromeType, TreatmentMethod, Formula, Case, Constitution）和新关系（INDICATES, APPLIES, PRESCRIBES, COMPOSED_OF, CONTRAINDICATED_FOR, HAS_SYNDROME, USES_FORMULA）。直接 CREATE 节点而不添加约束和索引，导致查询性能退化和数据重复。

**Why it happens:** Neo4j 是 schema-optional 的。开发者通过 `CREATE (s:SyndromeType {name: "肝阳上亢"})` 创建节点后，如果不创建唯一性约束，重复运行脚本会创建重复节点。现有的初始化脚本（`init_db_data.py`, `import_risk_data.py`）可能没有幂等性保护。

**Consequences:**
- 重复节点导致 `get_reasoning_path` 返回重复推理路径
- 缺少 name 属性索引时，`CONTAINS` 匹配查询做全图扫描，随着节点增长性能线性退化
- `find_formulas_by_symptoms` 查询（已有 5 个 MATCH 子句 + OPTIONAL MATCH）在无索引情况下可能超时

**Prevention:**
1. **创建约束和索引**：
   ```cypher
   CREATE CONSTRAINT syndrome_type_name IF NOT EXISTS
   FOR (st:SyndromeType) REQUIRE st.name IS UNIQUE;
   
   CREATE INDEX treatment_method_name IF NOT EXISTS
   FOR (tm:TreatmentMethod) ON (tm.name);
   
   CREATE INDEX formula_name IF NOT EXISTS
   FOR (f:Formula) ON (f.name);
   ```
2. **幂等初始化脚本**：使用 `MERGE` 而不是 `CREATE`，确保重复运行不创建重复数据
3. **数据导入后验证**：运行 `CALL db.schema.visualization()` 确认图谱结构，运行 `PROFILE` 分析关键查询的执行计划
4. **在 graph_service.py 的 `__init__` 中自动创建索引**：类似 `main.py` 中对 Qdrant collection 的初始化逻辑

**Detection:** 运行 `MATCH (n) RETURN labels(n), count(*) ORDER BY count(*) DESC` 检查各类型节点数量是否符合预期。

**Phase mapping:** 辨证论治阶段 -- 图谱扩充脚本是第一个任务，约束和索引必须在导入数据之前创建。

---

### Pitfall 12: 教学模式和患者模式共用同一个 Agent 但行为不同

**What goes wrong:** 教学模式下，系统应该展示推理过程（"为什么选择这个证型？"）并允许学生质疑诊断。患者模式下，系统应该给出直接建议并隐藏技术细节。如果两种模式共用同一个 ReAct Agent 而仅通过 prompt 差异控制行为，LLM 会在两种模式之间漂移。

**Why it happens:** 最简单的实现是在 `prompts.py` 中根据用户角色切换系统提示词。但：
- 同一个 `agent_node` 仍然 bind 所有 9+ 工具
- 教学模式需要额外工具（查看医案、对比诊断、解释推理步骤）
- 患者模式应该隐藏某些技术性工具（如 `get_reasoning_path` 的原始输出）
- Token 用量差异大：教学模式的 verbose 输出消耗更多 token

**Prevention:**
1. **模式感知的 triage**：`triage_node` 根据用户角色设置 `mode: "teaching" | "patient" | "professional"`，传入 AgentState
2. **工具集按模式裁剪**：`agent_node` 中根据 `state["mode"]` 选择不同的工具子集
3. **提示词模板化**：`prompts.py` 中用条件模板，教学模式增加"请解释你的推理过程"指令
4. **输出格式差异化**：教学模式的 SSE 事件包含额外的 `reasoning_explanation` 字段，患者模式不包含

**Detection:** 分别以 student 和 patient 角色发送相同症状描述，验证回答的详细程度和工具调用差异。

**Phase mapping:** 中医教学阶段 -- 模式分流逻辑在 RBAC 实现后才能生效。

---

## Minor Pitfalls

---

### Pitfall 13: SSE 事件类型扩展未保持前端向下兼容

**What goes wrong:** 新增 SSE 事件类型（`consultation_question`, `consultation_complete`, `formula_recommendation` 等）后，运行旧版前端的用户收到未知事件类型，`handleEvent` 的 switch-case 没有 default 分支处理，导致静默丢弃或 console 警告刷屏。

**Prevention:**
1. `handleEvent` 添加 `default` 分支，对未知事件类型记录 debug 日志但不报错
2. 新事件类型加入 `SSEEventType` 枚举时，前后端同步更新
3. 考虑在 SSE payload 中增加 `version` 字段，便于前端判断协议版本

**Phase mapping:** 所有新增 SSE 事件时同步处理。

---

### Pitfall 14: 问诊超时和用户中途退出的状态清理

**What goes wrong:** 用户在引导式问诊第三轮时关闭浏览器或切换 session。后端的问诊子图状态（如果使用 LangGraph checkpointer 持久化）残留在内存/Redis 中，下次用户回来时可能恢复到半完成状态，造成混乱。

**Prevention:**
1. 问诊状态设置 TTL（如 30 分钟），过期自动清理
2. 前端在切换 session 或关闭页面时发送 `consultation_abort` 事件
3. 不使用 LangGraph checkpointer 做问诊状态持久化——问诊是短时流程，如果中断则重新开始
4. 已收集的症状存入 ChatHistory（带 `message_type="consultation"`），用户回来时可以从历史中恢复上下文

**Phase mapping:** 辨证论治阶段 -- 问诊生命周期管理。

---

### Pitfall 15: RBAC 权限检查性能影响

**What goes wrong:** 如果每次 API 请求都查数据库获取用户角色和权限，高并发场景下数据库压力增大。现有 `get_current_user` 只做 JWT 解码 + 一次 User 查询，RBAC 如果增加了 Role 表和 Permission 表的 JOIN 查询，延迟翻倍。

**Prevention:**
1. 角色信息编码到 JWT payload 中（`role` 字段），简单角色检查不需要查库
2. 细粒度权限（如果需要）可以用 Redis 缓存用户权限集合，TTL 5 分钟
3. v3.0 的四角色设计足够简单，不需要 Permission 表。用 `require_role(["admin", "doctor"])` 这种硬编码角色检查即可，避免过度设计

**Phase mapping:** RBAC 阶段 -- 架构决策时确定权限模型的复杂度。

---

### Pitfall 16: Docker Compose 服务变化导致本地开发环境不一致

**What goes wrong:** v3.0 可能不需要新增容器服务，但如果需要（如添加 Minio 存文件、或 Celery worker），修改 `docker-compose.yml` 后已有的开发者 `docker-compose up -d` 不会自动拉取新服务的镜像或创建新卷。

**Prevention:**
1. 在 CLAUDE.md 和 README 中明确记录环境变化
2. `docker-compose.yml` 修改后在 PR 描述中高亮提示
3. 考虑用 `docker compose up -d --remove-orphans` 作为标准启动命令

**Phase mapping:** CI/CD 阶段。

---

## Phase-Specific Warnings

| Phase Topic | Likely Pitfall | Mitigation |
|-------------|---------------|------------|
| 辨证论治 -- 问诊流程 | 问诊状态机与 ReAct 循环冲突 (#1) | 用 LangGraph subgraph 隔离，不扩展 AgentState |
| 辨证论治 -- 证型推理 | LLM 猜测证型而非图谱推理 (#3) | 图谱查询优先，LLM 只做排序和解释 |
| 辨证论治 -- 加减方 | 新方剂绕过配伍禁忌检测 (#4) | 加减方生成后强制调用冲突检测工具 |
| 辨证论治 -- PDF 导出 | 同步 PDF 渲染阻塞事件循环 (#5) | `asyncio.to_thread()` 或 ProcessPoolExecutor |
| 辨证论治 -- 前端 | 问诊状态和聊天状态混乱 (#10) | 独立 consultationStore + UI 模式切换 |
| 辨证论治 -- 图谱扩充 | 新节点类型缺少索引和约束 (#11) | 导入数据前创建约束，用 MERGE 保证幂等 |
| RBAC -- 数据迁移 | 现有用户认证全部失效 (#2) | 渐进式双字段迁移，保留 is_superuser 过渡 |
| RBAC -- 角色分配 | 现有用户角色分配不一致 (#9) | 保守默认 + admin 自助升级 + 双字段过渡 |
| RBAC -- 性能 | 每次请求查库获取权限 (#15) | 角色编码到 JWT，简单角色检查不查库 |
| 中医教学 -- 医案 | 医案数据不接入检索管线 (#6) | 医案向量化 + 图谱关联 + RRF 集成 |
| 中医教学 -- 模式切换 | 教学/患者模式行为漂移 (#12) | 模式感知 triage + 工具集按模式裁剪 |
| CI/CD -- 测试分层 | GPU 依赖测试阻塞管线 (#8) | 三级测试标记 + CPU fallback + 分级运行 |
| 图谱可视化 | 新节点类型破坏 ECharts (#7) | 数据驱动 category 映射，替代 if-else |
| SSE 扩展 | 新事件类型前端不兼容 (#13) | switch-case 添加 default 分支 |
| 问诊生命周期 | 中途退出状态残留 (#14) | TTL 过期清理，不持久化短时问诊状态 |

---

## Sources

- 项目 `backend/app/agent/graph.py` + `nodes.py` + `state.py` -- ReAct 循环和 AgentState 结构分析 (LOCAL, HIGH confidence)
- 项目 `backend/app/deps.py` + `core/security.py` -- 现有认证链条分析 (LOCAL, HIGH confidence)
- 项目 `backend/app/services/graph_service.py` -- Neo4j 推理链 Cypher 查询分析 (LOCAL, HIGH confidence)
- 项目 `frontend/src/stores/chatStore.ts` + `composables/useSSEStream.ts` -- 前端状态管理分析 (LOCAL, HIGH confidence)
- 项目 `frontend/src/views/Graph.vue` -- ECharts 可视化硬编码分析 (LOCAL, HIGH confidence)
- 项目 `backend/app/routers/admin.py` + `auth.py` -- 管理员权限和注册流程分析 (LOCAL, HIGH confidence)
- 项目 `backend/tests/conftest.py` -- 测试基础设施分析 (LOCAL, HIGH confidence)
- FastAPI RBAC 迁移实践 -- JWT payload 扩展和渐进式迁移 (WebSearch, MEDIUM confidence)
- LangGraph subgraph 模式 -- 多步骤工作流隔离 (WebSearch, MEDIUM confidence)
- Python 异步 PDF 生成 -- ProcessPoolExecutor 和 asyncio.to_thread 模式 (WebSearch, MEDIUM confidence)
- Neo4j 图谱 schema 迁移 -- 约束、索引和幂等导入 (WebSearch, MEDIUM confidence)
- GitHub Actions GPU 测试策略 -- pytest markers 和 CPU fallback (WebSearch, MEDIUM confidence)
- Tortoise ORM Aerich 迁移 -- 已知问题和数据迁移模式 (WebSearch, MEDIUM confidence)

---

*Concerns audit: 2026-04-09*
