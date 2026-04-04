# Project Research Summary

**Project:** TCM-GraphRAG-System v2.0
**Domain:** Medical AI / TCM Knowledge Management with GraphRAG
**Researched:** 2026-04-04
**Confidence:** MEDIUM-HIGH

## Executive Summary

TCM-GraphRAG v2.0 extends a working v1.0 monolith (FastAPI + LangGraph ReAct Agent + MySQL/Neo4j/Qdrant) with four capability pillars: user-managed knowledge base (document upload pipeline), multi-model LLM routing with local model support, multimodal inputs (herb image identification, voice), and production hardening (caching, retries, observability). The recommended approach is incremental extension of the existing architecture -- not a rewrite. The monolith stays monolithic, new services follow the existing singleton pattern (with a critical refactoring to lazy initialization), and Redis is the single new infrastructure dependency serving both as task queue broker and cache store.

The technology selections are well-supported: Docling for document parsing, arq for async task queues, Redis for caching, LiteLLM for multi-provider LLM routing, faster-whisper for speech-to-text, and Qwen2.5-VL for vision tasks. The arq choice over Celery is significant -- it eliminates the sync/async impedance mismatch that is the single most common production pitfall in FastAPI + Celery systems. LiteLLM requires version pinning due to a March 2026 supply chain incident (v1.82.7-1.82.8 compromised; v1.83.0+ is clean).

The dominant risk is building new features on top of unresolved v1.0 technical debt. Three existing bugs -- the RRF graph leg silently dropping all Neo4j results, double VectorService instantiation wasting VRAM, and module-level singletons blocking testability -- must be fixed before any new feature work. Without this stability phase, every new retrieval source and service module compounds these problems. The second major risk is Chinese document chunking: standard English-centric text splitters destroy TCM terminology, and this must be validated with domain-specific benchmarks before the upload pipeline ships.

## Key Findings

### Recommended Stack

The v2.0 stack is purely additive -- no v1.0 dependencies change. Six technology groups are introduced to cover document processing, background tasks, caching, multi-model LLM, and multimodal capabilities.

**Core technologies:**
- **Docling** (>=2.84.0): Document parsing (PDF/DOCX/TXT/MD) -- best-in-class layout analysis, local inference preserves medical data privacy, outputs Markdown ready for chunking
- **arq** (>=0.27.0) + **Redis 7.x**: Async-native task queue -- eliminates Celery's sync/async mismatch, Redis also serves as cache store (one service, two purposes)
- **LiteLLM** (>=1.83.0): Multi-provider LLM gateway -- unified interface for Qwen/GLM/DeepSeek/Claude/GPT/Ollama with fallback chains and cost tracking. Pin version explicitly (supply chain incident history)
- **langchain-ollama** (>=1.0.1) + **Ollama**: Local model inference -- privacy-preserving, zero API cost for simple queries
- **faster-whisper** (>=1.2.1): Chinese speech-to-text -- 4x faster than Whisper, INT8 quantization keeps VRAM manageable alongside BGE
- **Qwen2.5-VL API**: Vision-language model for herb identification and tongue diagnosis -- zero-shot VLM approach avoids custom model training

**Critical version requirements:**
- LiteLLM must be >=1.83.0 (post-security-incident clean release)
- Neo4j driver must stay <6.0.0 (existing constraint)
- VRAM budget: ~6-7 GB total with all models loaded. Load faster-whisper on-demand, not at startup.

### Expected Features

**Must have (table stakes, in priority order):**
1. **T1 - Source citations** -- Medical AI without citations is a liability; highest trust impact
2. **T7 - Error recovery/retry** -- Stabilizes production reliability with tenacity decorators
3. **T5 - Cross-encoder reranking** -- 10-20% nDCG improvement over bare RRF fusion
4. **T4 - Response caching** -- 90% latency reduction on cache hits, cuts LLM API costs
5. **T3 + T9 + T2 - Document pipeline** -- Async queue + chunking + upload must ship together; single most requested capability gap
6. **T6 - Knowledge CRUD** -- Online editing without re-running init scripts
7. **T8 - Retrieval metrics** -- Required to validate that reranking and chunking actually improved quality

**Should have (differentiators):**
- **D3 + D4 - Model routing + local models** -- Cost reduction and privacy
- **D5 - Knowledge graph path explanation** -- Unique to GraphRAG systems, makes TCM reasoning visible
- **D8 - Voice input** -- Low effort via Web Speech API, accessibility win for elderly users

**Defer to v3.0:**
- **D1 - Herb image recognition** -- Needs training data and model validation
- **D2 - Tongue diagnosis** -- Very high complexity, requires dedicated ML research
- **D6 - Formula recommendation** -- Requires significant knowledge graph expansion
- **D9 - Evaluation pipeline** -- Requires curated test datasets that do not exist yet

### Architecture Approach

The system remains a monolith with Redis as the only new infrastructure addition. New components (Model Router, Document Pipeline, Cache Service, Multimodal Service, Task Manager) are added as FastAPI services following the existing singleton pattern. The key architectural decision is using arq (async-native) instead of Celery for background tasks, which keeps the entire stack consistently async. The Model Router wraps the existing LLMService for backward compatibility rather than replacing it, allowing gradual migration.

**Major components:**
1. **Model Router + LLM Pool** -- Task-based model selection (CHAT/MEDICAL_REASONING/IMAGE_RECOGNITION tiers), extends existing triage node with `model_tier` field in AgentState
2. **Document Pipeline** -- Orchestrates parse (Docling) -> chunk (langchain-text-splitters) -> embed (BGE) -> store (Qdrant + Neo4j), dispatched via arq tasks
3. **Cache Service** -- Redis exact-match cache-aside pattern for retrieval results. No semantic caching (medical domain: false cache hits give wrong advice)
4. **Task Manager** -- arq task submission/tracking with granular progress (stage + percentage), frontend polls at 2-second intervals
5. **Multimodal Service** -- VLM-based herb identification as an Agent tool; pre-processes images to text descriptions before entering agent graph

### Critical Pitfalls

1. **Orphaned vectors on document update/delete** -- Design `source_doc_id` + `content_hash` in every Qdrant payload and maintain a `document_chunks` mapping table in MySQL from day one. Without this, deleted documents haunt retrieval results forever.
2. **RRF graph leg bug (existing)** -- `neo4j_id=-1` silently drops all graph results from fusion. Must fix before adding any new retrieval sources. Building on a broken retrieval foundation makes debugging impossible.
3. **Singleton services block testing** -- Module-level instantiation triggers all DB connections and GPU model loading at import time. Refactor to `lifespan` + `app.state` + `Depends()` before adding new services.
4. **Chinese document chunking** -- Standard text splitters destroy multi-character TCM terms and classical formula references. Must use Chinese-aware splitting with domain-specific term protection and benchmark before deploying.
5. **LLM provider response format inconsistency** -- Different providers handle tool calling differently. Provider-specific adapters with normalized output are required before adding models to the routing pool.

## Implications for Roadmap

Based on research, suggested phase structure:

### Phase 1: Stability and Quality Foundation
**Rationale:** Three existing bugs (RRF graph leg, singleton testability, double VectorService instantiation) must be fixed before any new feature compounds them. This is the prerequisite for everything else. Aerich migration system must be initialized before adding new ORM models.
**Delivers:** Working hybrid retrieval (graph results actually included), testable service architecture, database migration system, SSE heartbeat for long tool calls, dynamic drug list for conflict guard
**Addresses:** T7 (error recovery/retry), T1 (source citations -- can be added to existing tools immediately)
**Avoids:** Pitfall 4 (singleton testing), Pitfall 6 (RRF bug), Pitfall 11 (no migrations), Pitfall 13 (SSE timeouts), Pitfall 14 (hardcoded drug list)
**Research needed:** No -- these are well-understood refactoring patterns

### Phase 2: Infrastructure + Caching
**Rationale:** Redis is the foundation for both the task queue (Phase 3) and caching. Adding it first as infrastructure provides immediate value (retrieval caching) and enables all downstream phases.
**Delivers:** Redis in docker-compose, CacheService with exact-match cache-aside pattern, cached hybrid retrieval results (90% latency reduction on hits), cache invalidation on data mutation
**Addresses:** T4 (response caching)
**Uses:** Redis 7.x, redis (Python) >=5.0.0
**Avoids:** Pitfall 2 (semantic caching in medical domain -- use exact-match only)
**Research needed:** No -- standard Redis cache-aside pattern, well-documented

### Phase 3: Retrieval Quality
**Rationale:** Cross-encoder reranking and retrieval metrics should be added before the document pipeline, so that when new document sources are added in Phase 4, there is already a quality measurement system in place to validate that document retrieval works well.
**Delivers:** Cross-encoder reranking step in hybrid retrieval, retrieval quality metrics logging, golden-set validation queries
**Addresses:** T5 (reranking), T8 (retrieval metrics)
**Uses:** bge-reranker-v2-m3 model (shares GPU with BGE embedding)
**Avoids:** Pitfall 2 (embedding model change -- golden-set validation catches regressions)
**Research needed:** Minimal -- reranking is well-documented in RAG literature. Need to select specific reranker model and tune top-k parameters.

### Phase 4: Document Management Pipeline
**Rationale:** Document upload is the single most requested capability gap. Depends on Redis (Phase 2) for arq task broker. Depends on retrieval quality infrastructure (Phase 3) to validate that ingested documents produce good retrieval results.
**Delivers:** File upload endpoint, Docling parsing, Chinese-aware chunking with term protection, BGE embedding via arq async tasks, new `tcm_documents` Qdrant collection, Document ORM model with Aerich migration, task progress tracking
**Addresses:** T2 (document upload), T3 (async task queue), T9 (chunking strategy), T6 (knowledge CRUD)
**Uses:** Docling, arq, langchain-text-splitters, aiofiles, python-multipart
**Implements:** Document Pipeline, Task Manager, Doc Processor components
**Avoids:** Pitfall 1 (orphaned vectors -- chunk-to-document mapping from day one), Pitfall 5 (Chinese chunking -- domain-specific term dictionary), Pitfall 12 (file upload security -- size/type validation), Pitfall 7 (tool explosion -- separate `retrieve_documents` tool, keep agent lean)
**Research needed:** YES -- Chinese TCM text chunking strategy needs benchmarking. Docling output format for Chinese medical PDFs needs validation. arq task retry patterns for GPU-bound embedding need testing.

### Phase 5: Multi-Model LLM Routing
**Rationale:** Model Router enables cost optimization (cheap models for simple queries) and is required by Phase 6 (multimodal needs vision-capable model selection). Depends on Phase 1 (singleton refactoring) so that the LLM pool can be properly tested.
**Delivers:** LLM Provider Protocol, provider registry (cloud + local), task-based model selection in triage node, Ollama integration for local inference, LiteLLM unified gateway, fallback chains, cost tracking
**Addresses:** D3 (model routing), D4 (local model support), D7 (multi-model pool)
**Uses:** LiteLLM >=1.83.0, langchain-ollama, Ollama
**Implements:** Model Router, LLM Pool components
**Avoids:** Pitfall 10 (inconsistent response formats -- provider adapters), Pitfall 16 (Ollama cold start -- warm-up strategy + frontend loading event)
**Research needed:** YES -- LiteLLM in-process vs proxy mode tradeoffs. Ollama tool-calling reliability with specific models. Provider-specific adapter testing for each target LLM.

### Phase 6: Multimodal Capabilities
**Rationale:** Narrowest user impact and highest uncertainty. Depends on Model Router (Phase 5) for vision model selection. Depends on Document Pipeline (Phase 4) patterns for file upload handling.
**Delivers:** Herb image identification via VLM, voice input via faster-whisper, image upload preprocessing, new `identify_herb_image` agent tool, `/api/chat/voice` endpoint, SSE `image_analysis` event type
**Addresses:** D1 (herb image recognition -- basic VLM approach), D8 (voice input), D5 (graph path explanation -- if time permits)
**Uses:** Qwen2.5-VL API, faster-whisper, Pillow
**Implements:** Multimodal Service
**Avoids:** Pitfall 8 (GPU VRAM -- load faster-whisper on-demand, profile memory), Pitfall 15 (agent state schema -- pre-process multimodal to text before agent graph)
**Research needed:** YES -- VLM accuracy for TCM herb identification is unvalidated. Tongue diagnosis via VLM prompt engineering feasibility is LOW-MEDIUM confidence. GPU VRAM profiling needed with all models loaded simultaneously.

### Phase Ordering Rationale

- **Phase 1 before everything:** Existing bugs (RRF, singletons, missing migrations) create a fragile foundation that will amplify every subsequent bug. Fixing these first is non-negotiable.
- **Phase 2 (Redis/cache) before Phase 4 (documents):** Redis is required infrastructure for arq task queue. Adding it early also provides immediate caching benefits.
- **Phase 3 (retrieval quality) before Phase 4 (documents):** Without metrics and reranking, there is no way to validate that document ingestion produces good results. Build the measurement system before adding what it measures.
- **Phase 4 (documents) before Phase 5 (LLM routing):** Document management has broader user impact than model routing. It also establishes file upload and async processing patterns that Phase 6 reuses.
- **Phase 5 (LLM routing) before Phase 6 (multimodal):** Multimodal needs vision-capable model selection from the Model Router. Building multimodal first means hardcoding model choices.
- **Phase 6 (multimodal) last:** Highest uncertainty (VLM herb identification accuracy), narrowest immediate user value, most GPU resource contention.

### Research Flags

Phases likely needing deeper research during planning:
- **Phase 4 (Document Management):** Chinese TCM text chunking is domain-specific and sparsely documented. Docling output quality for Chinese pharmacopoeia PDFs is untested. Chunking strategy must be benchmarked before implementation.
- **Phase 5 (Multi-Model LLM):** LiteLLM supply chain history warrants extra scrutiny. Ollama tool-calling reliability varies by model -- each target model needs validation.
- **Phase 6 (Multimodal):** VLM herb identification accuracy is genuinely unknown. Tongue diagnosis via prompt engineering is the highest-risk feature. This phase may need a research spike before committing to implementation.

Phases with standard patterns (skip research-phase):
- **Phase 1 (Stability):** Singleton-to-DI refactoring, Aerich migration init, RRF bug fix -- all well-documented patterns with clear implementation paths.
- **Phase 2 (Caching):** Redis cache-aside pattern is one of the most documented patterns in web development.
- **Phase 3 (Retrieval Quality):** Cross-encoder reranking in RAG pipelines has extensive documentation and benchmarks.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | MEDIUM-HIGH | All packages verified on PyPI with recent releases. LiteLLM supply chain risk mitigated by version pinning. arq is in maintenance mode (stable but no new features). |
| Features | HIGH | Feature landscape well-mapped against competitors (Dify, RAGFlow, ChatPDF). Clear table-stakes vs differentiator classification. Anti-features are well-reasoned. |
| Architecture | MEDIUM-HIGH | Architecture is conservative (extend monolith, add Redis). Build order aligns with dependency chain. The Celery vs arq decision was researched but arq has less production documentation. |
| Pitfalls | HIGH | Pitfalls cross-reference specific line numbers and known bugs in the codebase. Phase warnings are actionable with clear prevention strategies. |

**Overall confidence:** MEDIUM-HIGH

### Gaps to Address

- **Chinese chunking benchmarks:** No quantitative data on how different chunking strategies perform on TCM texts. Must be validated empirically during Phase 4 planning with real pharmacopoeia PDFs.
- **VLM herb identification accuracy:** LOW-MEDIUM confidence. The VLM zero-shot approach is a bet that general vision models can recognize Chinese medicinal herbs. Needs a validation spike with 50+ herb images before committing implementation effort.
- **arq at scale:** arq is stable but "maintenance only." If the project outgrows arq's capabilities, Taskiq (0.12.1) is the identified migration path, but this transition is not yet documented.
- **VRAM budget under full load:** Estimated 6-7 GB but not profiled. With BGE + faster-whisper + Ollama 7B model all loaded simultaneously, actual VRAM could exceed estimates on consumer GPUs.
- **Tongue diagnosis feasibility:** Classified LOW-MEDIUM confidence. May need to be descoped to a research prototype rather than a production feature in v2.0.

## Sources

### Primary (HIGH confidence)
- [Docling on PyPI](https://pypi.org/project/docling/) -- v2.84.0, April 2026
- [arq on PyPI](https://pypi.org/project/arq/) -- v0.27.0, Feb 2026
- [faster-whisper on PyPI](https://pypi.org/project/faster-whisper/) -- v1.2.1, Oct 2025
- [langchain-ollama on PyPI](https://pypi.org/project/langchain-ollama/) -- v1.0.1, Dec 2025
- [LangGraph tool binding docs](https://langchain.com) -- official source
- [Ollama production docs](https://ollama.com) -- GPU memory management
- Project CONCERNS.md -- known bugs and tech debt (local, verified)

### Secondary (MEDIUM confidence)
- [LiteLLM supply chain incident report](https://datadoghq.com) -- v1.83.0 clean post-incident
- [LiteLLM official site](https://litellm.ai) -- multi-model routing
- [Qwen2.5-VL model page](https://qwen.ai) -- vision-language capabilities
- [Celery + FastAPI production guide](https://testdriven.io) -- event loop blocking analysis
- [RAG evaluation metrics (RAGAS)](https://evidentlyai.com) -- retrieval quality benchmarks
- [Redis caching for RAG](https://redis.io) -- exact-match vs semantic caching tradeoffs

### Tertiary (LOW confidence, needs validation)
- [TCM herb identification AI](https://frontiersin.org) -- academic papers, dataset scarcity noted
- [Chinese document RAG challenges](https://chatrag.ai) -- chunking strategies
- [Tongue diagnosis AI research](https://frontiersin.org) -- feasibility but no production implementations found
- [Docling vs Unstructured comparison](https://medium.com) -- community anecdotes

---
*Research completed: 2026-04-04*
*Ready for roadmap: yes*
