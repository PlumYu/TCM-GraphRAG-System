---
gsd_state_version: 1.0
milestone: v2.0
milestone_name: milestone
status: executing
stopped_at: Completed 04-05-PLAN.md
last_updated: "2026-04-05T19:18:31.688Z"
last_activity: 2026-04-05
progress:
  total_phases: 4
  completed_phases: 3
  total_plans: 21
  completed_plans: 20
  percent: 80
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-04-04)

**Core value:** Users get evidence-backed TCM answers with traceable sources -- explainability and accuracy over everything.
**Current focus:** Phase 04 — multimodal-and-llm-strategy

## Current Position

Phase: 04 (multi-model-llm-multimodal) — EXECUTING
Plan: 2 of 6
Status: Ready to execute
Last activity: 2026-04-05

Progress: [████████░░] 80%

## Performance Metrics

**Velocity:**

- Total plans completed: 5
- Average duration: 5.0 min
- Total execution time: 0.42 hours

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 01 | 1/5 | 7.5m | 7.5m |

**Recent Trend:**

- Last 5 plans: 7.5m
- Trend: starting

| Phase 01 P02 | 16 | 2 tasks | 20 files |
| Phase 01 P03 | 17 | 2 tasks | 7 files |
| Phase 02 P01 | 5m | 2 tasks | 8 files |
| Phase 02 P02 | 1m | 2 tasks | 8 files |
| Phase 02 P03 | 8m | 2 tasks | 4 files |
| Phase 02 P04 | 5m | 2 tasks | 7 files |
| Phase 02 P05 | 6m | 2 tasks | 8 files |
| Phase 03 P01 | 58m | 2 tasks | 10 files |
| Phase 03 P02 | 6m | 2 tasks | 4 files |
| Phase 03 P03 | 15m | 2 tasks | 6 files |
| Phase 03 P04 | 10m | 2 tasks | 8 files |
| Phase 03 P05 | deferred | human-verify | 0 files |
| Phase 04 P01 | 5m | 3 tasks | 7 files |
| Phase 04 P05 | 6m | 2 tasks | 9 files |

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
Recent decisions affecting current work:

- [01-01] Use id(d) in Cypher to get real Neo4j internal node IDs
- [01-01] Use done_sent flag pattern for SSE done event reliability
- [Phase 01]: Created tools/registry.py to break circular import in DI service registry
- [Phase 01]: All 5 services managed by FastAPI lifespan with constructor injection for HybridRetrievalService
- [Phase 01]: Deleted all legacy graph code (build_tcm_graph, tcm_agent, extract_entities, retrieve_from_neo4j, GraphState)
- [Phase 01]: Do not apply retry to async generators (LLM stream method) -- tenacity limitation
- [Phase 01]: Split except pattern: transient errors re-raised for tenacity, non-transient caught for fallback
- [02-01] Reranker optional via None default -- degrades to RRF-only without reranker
- [02-01] Follow VectorService FP16 pattern for reranker VRAM management
- [02-02] 5-hop fixed chain Cypher for deterministic reasoning path traversal (D-09)
- [02-02] Constitution-based formula filtering via CONTRAINDICATED_FOR relationship (D-11)
- [Phase 02]: D-16: Use TypedDict (MetricsAccumulator/TokenUsage) for typed metrics in AgentState, not bare dict
- [Phase 02]: Use astream v2 'values' stream_mode to extract final agent state metrics for SSE done event
- [02-04] Constitution filtering uses user_constitutions tool parameter -- no AgentState access needed
- [02-04] get_contraindicated_drugs_for_constitution returns set[str] for O(1) membership test
- [02-05] Use LangchainLLMWrapper to wrap project's ChatOpenAI for Ragas evaluation (D-17)
- [02-05] Online mode calls actual hybrid_retrieve() per sample; offline mode uses reference as context proxy
- [02-05] Eval pipeline isolated in evals/ directory with optional dependency group
- [03-01] Use RecursiveCharacterTextSplitter with Chinese sentence separators for TCM text chunking
- [03-01] Batch embedding at EMBEDDING_BATCH_SIZE=100 to prevent OOM on large documents
- [03-01] tcm_terms.txt generated from project data files plus common TCM terms (416 total)
- [03-02] Qdrant vector deletion before MySQL soft-delete to prevent orphaned vectors
- [03-02] Redis PubSub for real-time SSE progress with MySQL polling fallback
- [03-02] File streaming in 1MB chunks with size validation against MAX_UPLOAD_SIZE

- [03-03] DrugManagementService 通过构造函数注入，在 lifespan 中初始化
- [03-03] 删除顺序 Qdrant -> Neo4j -> MySQL 防止孤立向量
- [03-03] sync_status 追踪部分失败（synced/neo4j_failed/qdrant_failed/partial）
- [03-04] Admin.vue 使用本地状态而非独立 store
- [03-04] 用户资料 API 增加 is_superuser 字段用于前端权限判断
- [04-01] ModelPool uses dataclass-based ProviderConfig/ProviderHealth, not Pydantic (lightweight internal config)
- [04-01] LLMService singleton removed in favor of ModelPool constructor injection
- [04-01] Cross-tier fallback: HEAVY failure falls back to LIGHT providers
- [04-01] triage_node uses heavy model for classification, sets model_tier for agent_node
- [Phase 04]: Inline result cards (HerbIdentificationCard, TongueDiagnosisCard) in AI message flow per D-26
- [Phase 04]: Voice transcript to input field, not auto-submitted per D-20
- [Phase 04]: Image preview floating card with absolute positioning above input area

### Pending Todos

None yet.

### Blockers/Concerns

- [Research] Phase 3: Chinese TCM text chunking strategy needs benchmarking with real pharmacopoeia PDFs before implementation.
- [Research] Phase 4: VLM herb identification accuracy is unvalidated (LOW-MEDIUM confidence). May need a validation spike.
- [Research] Phase 4: LiteLLM must be pinned >=1.83.0 due to supply chain incident in v1.82.7-1.82.8.
- [Infra] Phase 4: VRAM budget (~6-7 GB) unverified under full load with all models.

## Session Continuity

Last session: 2026-04-05T19:18:31.684Z
Stopped at: Completed 04-05-PLAN.md
Resume file: None
