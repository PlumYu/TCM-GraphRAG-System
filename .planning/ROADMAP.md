# Roadmap: TCM-GraphRAG-System v2.0

## Overview

v2.0 transforms the working v1.0 prototype into a production-quality system in four phases: first harden the existing architecture and fix known bugs, then improve retrieval quality with reranking and observability, then add the most-requested feature (document upload pipeline), and finally expand LLM and multimodal capabilities. Each phase delivers independently verifiable value without breaking v1.0 compatibility.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3, 4): Planned milestone work
- Decimal phases (e.g., 2.1): Urgent insertions (marked with INSERTED)

- [ ] **Phase 1: Stability & Architecture Hardening** - Fix critical bugs, refactor to DI, add caching and error recovery
- [ ] **Phase 2: Retrieval Quality & Observability** - Cross-encoder reranking, retrieval metrics, graph path explanation
- [ ] **Phase 3: Knowledge Management Pipeline** - Document upload, async processing, chunking, knowledge CRUD
- [ ] **Phase 4: Multi-Model LLM & Multimodal** - Model routing, local models, herb image recognition, voice input

## Phase Details

### Phase 1: Stability & Architecture Hardening
**Goal**: The existing system becomes reliable, testable, and fast -- bugs are fixed, services are properly managed, failures are handled gracefully, and repeated queries are served from cache
**Depends on**: Nothing (first phase)
**Requirements**: STAB-01, STAB-02, STAB-04, STAB-06, STAB-07
**Success Criteria** (what must be TRUE):
  1. Agent answers include source citations (drug name, knowledge graph node, or document reference) that users can trace back to the knowledge base
  2. When an LLM API call or database query fails transiently, the system retries with backoff and the user either gets a successful response or a clear error message -- never a silent failure
  3. Identical queries within the cache TTL return results at least 5x faster than uncached queries, and cache invalidates automatically when knowledge data changes
  4. The RRF bug is fixed: Neo4j graph results appear in fusion output when relevant, no longer silently dropped
  5. All services use lifespan-managed dependency injection; tests can run with mock services without triggering real DB connections or GPU model loading
**Plans:** 5 plans

Plans:
- [x] 01-01-PLAN.md -- Fix RRF neo4j_id=-1 bug and SSE done event bug
- [x] 01-02-PLAN.md -- Refactor singletons to lifespan DI, delete legacy dead code
- [x] 01-03-PLAN.md -- Add tenacity retry logic to all external service calls
- [x] 01-04-PLAN.md -- Add Redis caching for retrieval results
- [x] 01-05-PLAN.md -- Add structured source citations (backend + frontend)

### Phase 2: Retrieval Quality & Observability
**Goal**: Retrieval results are measurably more relevant through reranking, and every retrieval operation produces observable quality metrics that validate system performance
**Depends on**: Phase 1
**Requirements**: STAB-03, STAB-05, EVAL-01, GRPH-01, GRPH-02
**Success Criteria** (what must be TRUE):
  1. After RRF fusion, a cross-encoder reranking step reorders results by semantic relevance, producing measurably better top-k precision than bare RRF
  2. Every retrieval operation logs context precision, recall estimate, latency breakdown, and token usage -- accessible for analysis
  3. A RAG evaluation pipeline can run against a golden-set dataset and report faithfulness, context precision, and answer relevancy scores
  4. When the agent recommends a treatment, users can see the reasoning path (symptom -> pattern/syndrome -> treatment principle -> herb) rendered from the knowledge graph
  5. Given a symptom combination and user constitution, the system can suggest matching classical formulas from an expanded formula knowledge graph
**Plans:** 5 plans

Plans:
- [x] 02-01-PLAN.md -- Cross-encoder reranker service and hybrid retrieval integration
- [x] 02-02-PLAN.md -- Knowledge graph expansion (syndrome, treatment, formula, constitution data + graph_service methods)
- [x] 02-03-PLAN.md -- Retrieval observability (latency timing, token tracking, SSE metrics)
- [x] 02-04-PLAN.md -- Reasoning path and formula recommendation tools + constitution filtering
- [x] 02-05-PLAN.md -- RAG evaluation pipeline with Ragas and golden-set dataset

### Phase 3: Knowledge Management Pipeline
**Goal**: Users can upload documents and manage knowledge entries, with all processing handled asynchronously and all changes reflected across the three-database architecture
**Depends on**: Phase 2
**Requirements**: KNOW-01, KNOW-02, KNOW-03, KNOW-04, KNOW-05, KNOW-06
**Success Criteria** (what must be TRUE):
  1. User can upload PDF, Word, TXT, or Markdown files through the UI, and the system parses content and indexes it into the vector store for retrieval
  2. Document processing runs asynchronously via a task queue; the frontend shows real-time progress (parsing -> chunking -> embedding -> done) without blocking the user
  3. Uploaded TCM documents are chunked with awareness of Chinese medical terminology -- multi-character herb names, formula references, and classical terms are never split mid-term
  4. User can create, edit, and delete drug entries through an admin interface, with changes propagated to MySQL, Neo4j, and Qdrant simultaneously
  5. User can browse uploaded documents (searchable by name, sortable by date) and delete any document along with its associated vector index entries
**Plans:** 5 plans

Plans:
- [x] 03-01-PLAN.md -- Foundation: dependencies, Document model, schemas, DocumentService with parsing and TCM-aware chunking
- [x] 03-02-PLAN.md -- Document upload API, async processing, SSE progress, list and delete endpoints
- [x] 03-03-PLAN.md -- Drug CRUD admin API with three-database sync (MySQL + Neo4j + Qdrant)
- [x] 03-04-PLAN.md -- Frontend: Documents page and Admin page with API clients and stores
- [x] 03-05-PLAN.md -- Integration verification checkpoint (deferred to manual verify)

### Phase 4: Multi-Model LLM & Multimodal
**Goal**: The system supports multiple LLM providers with intelligent routing, local model inference, and multimodal inputs (image and voice) for richer diagnostic interactions
**Depends on**: Phase 3
**Requirements**: LLM-01, LLM-02, LLM-03, LLM-04, MULT-01, MULT-02, MULT-03
**Success Criteria** (what must be TRUE):
  1. Multiple LLM providers (Qwen, GLM, DeepSeek, Claude, GPT) are configured simultaneously; the system routes simple conversations to lightweight models and complex medical reasoning to high-capability models
  2. Users can interact with a locally-deployed model via Ollama with zero external API calls, and the experience is functionally equivalent to cloud models for supported tasks
  3. The model pool monitors provider health and automatically fails over to an alternative provider when one goes down, without user-visible interruption
  4. User can upload a photo of a Chinese medicinal herb and receive identification results with properties (nature, flavor, meridian tropism) and efficacy information
  5. User can speak symptoms via voice input, which is transcribed and processed through the normal retrieval pipeline, producing the same quality results as text input
**Plans:** 6 plans
**UI hint**: yes

Plans:
- [x] 04-01-PLAN.md -- ModelPool with multi-provider routing, Ollama support, health monitoring, and LLMService refactor
- [x] 04-02-PLAN.md -- VLM service, response models, herb identification and tongue diagnosis agent tools
- [x] 04-03-PLAN.md -- Wire image tools into agent, SSE events, multimodal router, VLMService in lifespan
- [ ] 04-04-PLAN.md -- Voice input composable (Web Speech API) and backend ASR fallback service
- [ ] 04-05-PLAN.md -- Frontend multimodal UI: image/voice components, result cards, Chat.vue extension
- [ ] 04-06-PLAN.md -- End-to-end integration verification checkpoint

## Progress

**Execution Order:**
Phases execute in numeric order: 1 -> 2 -> 3 -> 4

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Stability & Architecture Hardening | 5/5 | Complete | 2026-04-04 |
| 2. Retrieval Quality & Observability | 5/5 | Complete | 2026-04-05 |
| 3. Knowledge Management Pipeline | 5/5 | Complete | 2026-04-05 |
| 4. Multi-Model LLM & Multimodal | 1/6 | In Progress | - |
