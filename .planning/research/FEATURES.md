# Feature Landscape

**Domain:** Medical AI / TCM Knowledge Management with GraphRAG
**Researched:** 2026-04-04
**Overall confidence:** MEDIUM-HIGH

## Existing v1.0 Capabilities (baseline)

Before categorizing new features, here is what v1.0 already delivers:

- JWT auth (register/login)
- SSE streaming chat with ReAct Agent (5-round max)
- Hybrid retrieval (vector + graph + RRF fusion)
- Drug search by name/symptom
- 18-incompatibilities / 19-fears conflict detection (conflict_guard)
- Mem0 user memory system with TTL
- TCM constitution assessment
- Knowledge graph visualization (ECharts)
- Session-based chat history
- Markdown rendering with code highlighting

---

## Table Stakes

Features users expect in a 2026 medical AI knowledge system. Missing any of these makes the product feel unfinished or untrustworthy.

| # | Feature | Why Expected | Complexity | Notes |
|---|---------|--------------|------------|-------|
| T1 | **Source citation in responses** | Medical AI without citations is a liability. Users (especially practitioners/students) need to verify claims against the original source (drug monograph, classical text, guideline). Industry standard since 2024. | Medium | Requires tool responses to carry source identifiers (book, page, collection) and LLM prompt engineering to surface them. v1.0 tools have a `source` Literal field but it only marks data origin ("graph"/"vector"), not specific documents. |
| T2 | **Multi-format document upload** (PDF/Word/TXT/Markdown) | Knowledge bases are only useful if users can add their own content. Every comparable platform (Dify, RAGFlow, ChatPDF) supports this. Without it, the knowledge base is frozen at init-script time. | High | Requires: file parsing pipeline (PyMuPDF/python-docx/markdown), chunking strategy (semantic or paragraph-level), embedding + Qdrant ingestion, async processing (documents can be large). |
| T3 | **Async task queue for document processing** | Document parsing + embedding is CPU/GPU-bound and takes seconds to minutes. Blocking the HTTP request is unacceptable UX. Direct dependency for T2. | Medium | Celery + Redis or arq (async-native, lighter). arq fits the async FastAPI stack better. Task status polling or SSE progress notification. |
| T4 | **Response/retrieval caching** | Identical or semantically similar queries should not re-run the full retrieval + LLM pipeline. Industry standard for production RAG. Reduces latency by 90% on cache hits and cuts LLM API costs. | Medium | Two layers: (1) exact-match cache via Redis with TTL, (2) semantic cache comparing query embeddings against cached query vectors. Cache invalidation on knowledge base updates. |
| T5 | **Cross-encoder reranking** | v1.0 uses RRF to merge vector + graph results, but has no precision refinement step. Reranking the top-k candidates with a cross-encoder (e.g., bge-reranker-v2-m3) is now standard practice to boost retrieval quality. Every serious RAG benchmark shows 10-20% nDCG improvement. | Medium | Add a reranking step after RRF fusion in `hybrid_retrieval.py`. Model can share GPU with the embedding model. Adds ~50-100ms latency per query but significantly improves answer quality. |
| T6 | **Knowledge entry CRUD** (online editing) | Admins need to correct, add, or remove individual drug entries without re-running init scripts. Table stakes for any content management system. | Medium | REST API for Drug/Ingredient/Symptom CRUD in MySQL + sync to Neo4j + re-embed to Qdrant. Requires atomic multi-store consistency. |
| T7 | **Error recovery and retry with exponential backoff** | v1.0 service layer catches errors and returns empty fallbacks. Production systems need structured retry logic for transient failures (LLM API timeouts, Neo4j connection drops) with proper logging. | Low | Use tenacity library for retry decorators on LLM calls and database operations. Already partially in place but inconsistent. |
| T8 | **Retrieval quality metrics and observability** | Without metrics, you cannot improve retrieval. Need to track: context precision, context recall, faithfulness, latency per component (embedding, vector search, graph query, LLM generation). | Medium | Log retrieval scores, LLM token usage, latency breakdowns. Dashboard or structured log queries. Consider RAGAS for offline evaluation. |
| T9 | **Improved chunking strategy** | v1.0 uses init scripts to embed whole drug descriptions. For user-uploaded documents (T2), naive fixed-size chunking destroys context. Need semantic/structure-aware chunking with metadata enrichment. | Medium | Implement paragraph-grouping or recursive character splitting with overlap. Prepend contextual summaries (source file, category) to each chunk before embedding. |

---

## Differentiators

Features that set this product apart from generic RAG chatbots. Not expected, but create real competitive advantage in the TCM/medical AI space.

| # | Feature | Value Proposition | Complexity | Notes |
|---|---------|-------------------|------------|-------|
| D1 | **TCM herb image recognition** (camera-based identification) | Unique to TCM domain. Users photograph an herb and get identification + properties + contraindications. Bridges physical practice with digital knowledge. No generic RAG product offers this. | High | Requires a vision model (fine-tuned or a multimodal LLM like Qwen-VL / GLM-4V). Training data: publicly available TCM herb image datasets. Can start with a smaller set of common herbs (50-100 species). |
| D2 | **Tongue diagnosis assistant** | Core TCM diagnostic method. AI-assisted tongue analysis (color, coating, shape) mapped to TCM syndromes. Research shows high accuracy in published studies. Very few products implement this end-to-end. | Very High | Requires: image upload pipeline, tongue segmentation model, classification model for tongue features, mapping to TCM syndrome patterns. Consider using a multimodal LLM with carefully crafted few-shot prompts as a simpler v1 approach. |
| D3 | **Intelligent model routing** (task-based LLM selection) | Use cheap/fast models for simple queries (greetings, FAQ), expensive models for complex reasoning (multi-symptom diagnosis, herb interaction analysis). Cuts costs 40-60% while maintaining quality where it matters. | Medium | Extend the existing triage node. Route "chat" intent to a small model, "medical" intent to the best available model. Add fallback chains (if primary model fails, try secondary). Leverage existing `is_chat` classification in AgentState. |
| D4 | **Local model support** (Ollama integration) | Run models without API costs or internet dependency. Critical for privacy-sensitive medical scenarios. Appeals to practitioners who cannot send patient data to cloud APIs. | Low-Medium | LangChain already supports Ollama via `ChatOllama`. Add `ollama` as a provider option in `llm.py`. Need to handle model-specific prompt formats and capability differences. |
| D5 | **Knowledge graph path explanation** | When the agent recommends a treatment, show the graph traversal path: Symptom -> Syndrome -> Treatment Principle -> Herb -> Formula. Makes TCM reasoning visible and educates users. Unique to GraphRAG systems. | Medium | Extend Neo4j Cypher queries to return paths, not just end nodes. Frontend visualization showing the reasoning chain (can reuse ECharts graph component). |
| D6 | **Prescription/formula recommendation** | Given a set of symptoms and constitution, recommend classical formulas (not just individual herbs). Leverage the knowledge graph's formula-ingredient-symptom relationships. | Medium-High | Requires expanding the knowledge graph with formula data (classical prescriptions from TCM texts). New tool `recommend_formula` that traverses formulas matching the symptom set. Must integrate with conflict_guard. |
| D7 | **Multi-model pool with health monitoring** | Support multiple LLM providers simultaneously. Auto-failover when one provider is down. Track response quality and latency per provider. | Medium | Add provider health checks (periodic ping or passive failure tracking). Implement fallback chain in LLMService. Store per-provider metrics (latency, error rate, token cost). |
| D8 | **Voice input for queries** | Speech-to-text before the RAG pipeline. Accessibility feature for elderly users (major TCM demographic). Web Speech API on frontend or Whisper on backend. | Low-Medium | Frontend: Web Speech API (browser-native, zero backend cost). Backend fallback: Whisper via faster-whisper. Voice input is transcribed to text, then flows through the normal chat pipeline. |
| D9 | **Retrieval evaluation pipeline** | Automated quality assessment of retrieval results using RAGAS or custom eval framework. Run as CI/CD step or scheduled job. Catches regressions when the knowledge base or retrieval logic changes. | Medium | Build an eval dataset: (query, expected_sources, expected_answer) tuples. Run RAGAS metrics (faithfulness, context precision, answer relevancy) on the dataset. Store results for trend tracking. |

---

## Anti-Features

Features to explicitly NOT build in v2.0. Each has a clear reason.

| Anti-Feature | Why Avoid | What to Do Instead |
|--------------|-----------|-------------------|
| **Electronic prescription / medication dispensing** | Medical device regulation (CFDA/FDA SaMD classification). Legal liability if a patient takes AI-recommended medication without practitioner oversight. Way out of scope for a knowledge system. | Frame all recommendations as "educational reference" with explicit disclaimers. Never generate dosage-specific prescriptions. |
| **Real-time video consultation** | Massive infrastructure complexity (WebRTC, TURN servers, recording, compliance). Not core to a RAG system. Solved better by dedicated telemedicine platforms. | Integrate with external telemedicine if needed. Focus on async text/voice interaction. |
| **Pulse diagnosis hardware integration** | Requires proprietary pulse-sensing hardware. No standardized protocol exists. Market is fragmented and devices are expensive. R&D cost is astronomical for marginal benefit. | If pulse data is available from a third-party device, accept it as structured text input. Do not build hardware integration. |
| **Full EHR/EMR integration** (FHIR, HL7) | Enterprise healthcare integration is a separate product category. Requires HIPAA/GDPR compliance infrastructure, BAAs, security audits. Massive scope creep. | Support structured data import (CSV/JSON) for patient constitution and symptom history. Leave formal EHR integration to a later product version. |
| **Mobile native app** (iOS/Android) | v2.0 should stabilize the web platform first. Native apps double the frontend maintenance burden. | Ensure the Vue 3 frontend is responsive/PWA-capable. Mobile app is a v3.0 consideration. |
| **Microservice architecture** | Current codebase is a well-structured monolith. Splitting into microservices at this scale adds deployment complexity (K8s, service mesh, distributed tracing) with no meaningful benefit. | Keep the monolith. Use internal module boundaries (which already exist) to maintain separation of concerns. Extract services only when a specific module needs independent scaling. |
| **User-facing fine-tuning / model training** | Users should not train or fine-tune models through the product UI. Introduces massive compute costs, data quality issues, and unpredictable model behavior. | Pre-built, validated models only. Knowledge customization happens through the knowledge base (document upload, entry editing), not model weights. |
| **Multi-tenant SaaS features** (billing, org management, role-based seats) | Premature commercialization. The product's value proposition is not validated at this stage. Adding billing/org complexity before product-market fit is wasted effort. | Single-tenant deployment. Simple admin/user role distinction is sufficient. |

---

## Feature Dependencies

```
T2 (document upload) --> T3 (async task queue)     [T3 is required for T2]
T2 (document upload) --> T9 (chunking strategy)    [T9 determines upload quality]
T3 (async task queue) --> T6 (knowledge CRUD)      [re-embedding on edit uses task queue]
T5 (reranking) --> T8 (retrieval metrics)          [metrics needed to measure reranking impact]
T4 (caching) --> T6 (knowledge CRUD)               [cache invalidation on content changes]

D1 (herb image) --> D8 (voice input)               [parallel multimodal, no dependency]
D3 (model routing) --> D4 (local model)            [local model is a routing target]
D3 (model routing) --> D7 (multi-model pool)       [pool provides routing candidates]
D5 (graph path) --> D6 (formula recommendation)    [formulas use graph paths]
D9 (eval pipeline) --> T5 (reranking)              [eval measures reranking effectiveness]
D9 (eval pipeline) --> T8 (retrieval metrics)      [eval feeds into metrics dashboard]

T1 (citations) is independent — can be added to existing tools immediately.
T7 (retry/backoff) is independent — infrastructure improvement, no feature deps.
```

---

## MVP Recommendation (v2.0 Scope)

### Must ship (table stakes, in priority order):

1. **T1 - Source citations** — Highest trust impact, lowest risk. Modify tool responses and prompts.
2. **T7 - Error recovery/retry** — Stabilizes production reliability. Low effort, high value.
3. **T5 - Cross-encoder reranking** — Directly improves answer quality. Medium effort, measurable impact.
4. **T4 - Response caching** — Reduces latency and API costs. Medium effort.
5. **T3 + T9 + T2 - Async queue + chunking + document upload** — The document pipeline must ship together. High effort but the single most requested capability gap.
6. **T6 - Knowledge CRUD** — Enables ongoing knowledge base maintenance without developer intervention.
7. **T8 - Retrieval metrics** — Required to validate that T5/T9 actually improved quality.

### Ship if time permits (differentiators):

1. **D3 + D4 - Model routing + local model support** — Cost reduction and privacy improvement.
2. **D5 - Knowledge graph path explanation** — Unique differentiator, leverages existing infrastructure.
3. **D8 - Voice input** — Low effort via Web Speech API, accessibility win.

### Defer to v3.0:

- **D1 - Herb image recognition** — Needs training data collection and model fine-tuning. Research-heavy.
- **D2 - Tongue diagnosis** — Very high complexity. Requires dedicated ML research phase.
- **D6 - Formula recommendation** — Needs significant knowledge graph expansion with formula data.
- **D9 - Eval pipeline** — Valuable but requires curated test datasets that do not yet exist.

---

## Sources

- Medical AI RAG trends 2025-2026: [healthtechmagazine.net](https://healthtechmagazine.net), [nstarxinc.com](https://nstarxinc.com)
- TCM AI knowledge graph research: [NIH/PubMed](https://pubmed.ncbi.nlm.nih.gov), [arxiv.org](https://arxiv.org)
- OpenTCM system capabilities: [arxiv.org (OpenTCM paper)](https://arxiv.org)
- Knowledge base management (Dify/RAGFlow comparison): [dify.ai](https://dify.ai), [ragflow.io](https://ragflow.io)
- RAG evaluation metrics (RAGAS): [evidentlyai.com](https://evidentlyai.com), [braintrust.dev](https://braintrust.dev)
- LLM model routing and orchestration: [medium.com](https://medium.com), [aimultiple.com](https://aimultiple.com)
- RAG caching strategies: [georgian.io](https://georgian.io), [galileo.ai](https://galileo.ai)
- Medical AI citation and explainability: [thescimus.com](https://thescimus.com), [NIH](https://nih.gov)
- TCM herb/tongue/pulse AI: [people.cn](https://people.cn), [online-journals.org](https://online-journals.org)
- Document chunking best practices: [firecrawl.dev](https://firecrawl.dev), [genaiprotos.com](https://genaiprotos.com)
