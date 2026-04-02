# Feature Landscape

**Domain:** AI-powered TCM (Traditional Chinese Medicine) consultation system with GraphRAG, ReAct agent, and personalized memory
**Researched:** 2026-04-01
**Confidence:** HIGH (based on deep codebase analysis + domain knowledge of LangGraph, Mem0, medical AI patterns)

---

## Existing Baseline (Already Built)

Before categorizing new features, these capabilities already exist and are preserved:

| Feature | Implementation | Notes |
|---------|---------------|-------|
| JWT auth (register/login) | FastAPI + SQLAlchemy | Working |
| TCM knowledge graph | Neo4j (Drug/Ingredient/Symptom) | Working |
| Three-branch intent routing | LangGraph triage node | Fixed pipeline, replacing with ReAct |
| LLM entity extraction | Structured output (Pydantic) | Working |
| Neo4j Cypher retrieval | Fuzzy string CONTAINS match | Recall instability, improving with vector |
| Drug conflict detection (十八反/十九畏) | Neo4j CONFLICTS_WITH relation | Working |
| SSE streaming chat | FastAPI StreamingResponse | Working |
| Constitution assessment (9Q/60Q) | Dual-mode scoring | Working |
| Constitution-aware recommendations | System prompt injection | Working |
| Session-based chat history | MySQL ChatHistory model | 4-message window, no persistence across sessions |
| Anti-hallucination prompt | Strict grounding constraints | Working |

---

## Table Stakes

Features users expect in a medical AI consultation system. Missing any of these makes the product feel broken or untrustworthy.

### 1. Reliable, Grounded Medical Answers

| Aspect | Why Expected | Complexity | Notes |
|--------|--------------|------------|-------|
| Source citations in every response | Users must be able to verify medical claims; trust depends on it | Low | Already partially done via status messages; needs explicit citation UI |
| Graph provenance — which nodes triggered this answer | Medical AI must show its work | Medium | Existing graph_context is raw text; needs structured citations |
| "I don't know" honesty | Hallucination is catastrophic in health domain | Low | Already enforced via anti-hallucination prompt; needs consistent surfacing |
| Safety warnings displayed prominently | Drug interaction warnings must be impossible to miss | Low | Exists; needs visual severity tiers (not just text injection) |

### 2. Persistent Multi-Turn Conversation

| Aspect | Why Expected | Complexity | Notes |
|--------|--------------|------------|-------|
| Remember what was said earlier in the same session | Users refer back to previous messages | Low | Already exists (4-message window) |
| Agent knows who the user is across sessions | Core Mem0 use case; without this every session is a cold start | High | Missing — this is the Mem0 milestone target |
| Correct co-reference resolution | "Can I take that herb with this one?" needs context | Medium | Currently handled only if in 4-message window |

### 3. Accurate Intent Handling

| Aspect | Why Expected | Complexity | Notes |
|--------|--------------|------------|-------|
| Distinguish medical query from casual chat | Users mix chitchat and medical questions | Low | Existing triage node handles this |
| Ask clarifying questions when input is vague | "疼" as a complete query needs follow-up | Low | Existing needs_clarification branch; keep in ReAct |
| Handle multi-entity queries ("人参和附子一起能用吗?") | Real users ask compound questions | High | Current pipeline extracts entities but doesn't reason about relationships between them |

### 4. Drug Safety — Non-Negotiable

| Aspect | Why Expected | Complexity | Notes |
|--------|--------------|------------|-------|
| 十八反/十九畏 conflict detection | Core TCM safety domain; missing = dangerous | Low | Exists; keep and surface more clearly |
| Conflict detection before any recommendation | Check must happen before LLM generates, not after | Low | Already done but tightly coupled in chat router |
| Severity level on each conflict | "禁忌" vs "慎用" vs "注意" are very different clinically | Medium | Current system treats all conflicts equally — no severity tier |
| Clear "consult a doctor" boundary | System must not be used as a replacement for diagnosis | Low | Needs explicit disclaimer per session, not just per conflict |

### 5. User Identity and Profile

| Aspect | Why Expected | Complexity | Notes |
|--------|--------------|------------|-------|
| Constitution profile visible to user | Users need to see and update their profile | Low | API exists; frontend profile page |
| Constitution used in every recommendation | Already done; must survive ReAct migration | Low | Must wire into new ReAct tool context |
| Retake constitution assessment | Constitution changes over time | Low | Frontend modal for retake |

### 6. Conversation Management UI

| Aspect | Why Expected | Complexity | Notes |
|--------|--------------|------------|-------|
| Multiple named sessions | Users have different topics | Low | Sessions API exists; UI needs proper list + naming |
| Load previous sessions | Go back and read old conversations | Low | History API exists |
| Delete a session | Basic data hygiene | Low | API missing; needs implementation |

---

## Differentiators

Features that set this product apart from generic medical chatbots. Not expected as baseline, but create real competitive advantage.

### 1. ReAct Agent with Transparent Reasoning (HIGH VALUE)

| Aspect | Value Proposition | Complexity | Notes |
|--------|-------------------|------------|-------|
| Agent decides which tools to call, in what order | Can handle "先查体质，再查药，再检查禁忌" reasoning chains that fixed pipelines can't | High | Core milestone target |
| Visible thought chain in UI ("正在查询图谱...") | Builds trust; users see the AI is doing real work, not hallucinating | Medium | Already partially done with status SSE events; formalize as AgentThought stream |
| Tool call visibility ("调用了 search_drug 工具") | Differentiates from black-box LLM chatbots | Medium | New — show which tool was called and its result summary |
| Agent can retry and self-correct | "图谱未找到，改用症状检索" — adaptive retrieval | High | ReAct loop naturally enables this |
| Multi-hop reasoning | "找到人参的禁忌→找到禁忌对象的替代品" | High | Requires graph traversal tool chaining |

**Feature Dependency:** Requires Function Call tools to be defined before ReAct can reason about them.

### 2. Mem0 Persistent Memory with User-Visible Profile (HIGH VALUE)

| Aspect | Value Proposition | Complexity | Notes |
|--------|-------------------|------------|-------|
| Remember constitution, preferences, past queries across sessions | No other TCM chatbot does this at scale | High | Core Mem0 milestone |
| "上次你说过你怕冷" — contextual memory recall | Creates the feeling of a real practitioner who knows the patient | High | Mem0 semantic retrieval enables this |
| User-visible memory ("小元记住了你有阳虚体质") | Transparency builds trust in a health context | Medium | Show what was remembered; let users delete memories |
| Memory-informed recommendations | "根据你上次说的情况..." — improves answer quality | High | Inject retrieved memories into ReAct agent context |
| Privacy: user can clear memories | Required for trust and eventual GDPR compliance | Medium | Mem0 supports memory deletion by user_id |

**Feature Dependency:** Mem0 memory retrieval feeds into ReAct agent as context at session start.

### 3. Hybrid Retrieval (Vector + Graph) with Provenance

| Aspect | Value Proposition | Complexity | Notes |
|--------|-------------------|------------|-------|
| Vector semantic search catches fuzzy/synonym queries | "肚子不舒服" finds "胃痛" nodes; pure Cypher CONTAINS fails | High | Core milestone target; needs vector DB selection |
| Graph traversal provides explainability | "找到该药是因为它 TREATS 气虚, 而你有气虚体质" | Medium | Graph edges are natural explanations |
| Source citation with node ID + relationship path | Show exactly which graph path produced each fact | Medium | New feature; requires structured citation object from retrieval |
| Confidence scoring per retrieved fact | Vector similarity score + graph edge weight | Medium | Show user which sources are stronger |
| Graceful degradation when vector misses | Fall back to Cypher if vector returns low-confidence results | High | ReAct can handle this via tool retry |

**Feature Dependency:** Vector retrieval tool + graph retrieval tool must both be Function Call tools available to the ReAct agent.

### 4. Function Call Tool Suite (INFRASTRUCTURE — enables all agent features)

Each tool below is a callable unit the ReAct agent can invoke. Define these before building the agent.

| Tool Name | Input | Output | Complexity |
|-----------|-------|--------|------------|
| `search_drug_by_name` | drug_name: str | Drug node with ingredients, symptoms, contraindications | Low |
| `search_drugs_by_symptom` | symptom: str, constitution: list[str] | Ranked drug list with constitution compatibility | Medium |
| `check_drug_conflicts` | drug_names: list[str] | Conflict pairs with type + reason + severity | Low |
| `get_constitution_profile` | user_id: str | Current constitution tags + last_updated | Low |
| `search_symptom_by_description` | description: str | Matched Symptom nodes via vector search | High |
| `get_drug_details` | drug_name: str | Full drug profile: ingredients, symptoms, usage | Low |
| `get_graph_neighborhood` | node_name: str, depth: int | Subgraph for visualization | Medium |
| `retrieve_hybrid` | query: str, filters: dict | Combined vector + graph results ranked by relevance | High |

**Feature Dependency:** Each tool wraps existing service methods + new vector search; all feed into ReAct agent.

### 5. Multi-Model Support with Graceful Switching

| Aspect | Value Proposition | Complexity | Notes |
|--------|-------------------|------------|-------|
| Support Qwen / GLM / DeepSeek at config level | Not locked into single provider; competitive pricing | Medium | Abstraction layer over OpenAI-compatible API |
| Model selection per request type | Use cheaper model for triage, stronger for synthesis | High | Complex; defer to second iteration |
| Fallback on API failure | If Qwen is down, try DeepSeek | Medium | Needs retry logic + circuit breaker |
| User-facing model indicator (optional) | Shows which model answered (useful for power users) | Low | Nice to have; not essential |

**Feature Dependency:** LLM abstraction layer must be built before multi-model is wired into ReAct agent.

### 6. Constitution-Aware Personalized Recommendations

| Aspect | Value Proposition | Complexity | Notes |
|--------|-------------------|------------|-------|
| Drug contraindication by constitution | "阳虚质慎用大寒之品" injected as filter, not just warning | Medium | Upgrade from current prompt injection to tool-level filtering |
| Seasonal recommendations | TCM emphasizes 顺应四时 — seasonal herb timing | High | Requires seasonal logic layer; defer to later phase |
| Diet and lifestyle suggestions alongside drug recs | Holistic TCM view: 食疗 + 药疗 | Medium | Can be encoded in knowledge graph as node type |

### 7. Knowledge Graph Visualization

| Aspect | Value Proposition | Complexity | Notes |
|--------|-------------------|------------|-------|
| Interactive graph showing how drugs connect to symptoms | Visual explanation of reasoning path | Medium | Already exists in backend (get_visual_graph); needs polished frontend |
| Highlight the path that produced this recommendation | "你的推荐是通过这条路径得出的" | High | Requires structured retrieval output with path info |
| Click node to explore | Drill into any drug or symptom in the graph | Medium | ECharts already in frontend; needs routing |

---

## Anti-Features

Features to deliberately NOT build in this milestone. Each has a specific reason.

| Anti-Feature | Why Avoid | What to Do Instead |
|--------------|-----------|-------------------|
| Diagnosis (诊断) — "你得了XXX病" | Medical diagnosis requires licensed practitioner; legal liability; LLM hallucination risk is catastrophic | Always recommend consulting a doctor; system only informs, never diagnoses |
| Prescription generation ("每日服用X克") | Dosage requires individual clinical assessment; dangerous without exam | Provide general herb information; defer dosage to practitioner |
| Lab result interpretation | Out of domain entirely; creates false medical authority | Hard redirect: "请咨询主治医师" |
| Voice/video consultation | Out of scope explicitly per PROJECT.md | Web chat only |
| Mobile app | Out of scope per PROJECT.md | Responsive web design only |
| Multi-language support | TCM domain is primarily Chinese; translation introduces medical term ambiguity | Chinese-only |
| Autonomous treatment plans | An AI proposing a complete treatment plan without human review is dangerous and likely illegal | Single-query Q&A format only; no "plan mode" |
| Social/community features | Adds enormous scope; medical advice should not be crowdsourced | Focus on individual consultation |
| Self-hosted LLM fine-tuning | Out of scope per PROJECT.md; cost/complexity unjustifiable now | Use cloud API with grounding |
| Free-text formula builder (方剂编辑器) | Requires pharmacist oversight; liability issue | Display known formulas from graph only |
| Over-explanatory reasoning traces | Showing every LangGraph node transition in UI is noise | Show clean status messages only: "正在查询图谱", "安全核验通过" |

---

## Feature Dependencies Map

```
Constitution Assessment (existing)
    → Constitution Profile Tool (search_get_constitution_profile)
        → ReAct Agent context injection
            → Personalized recommendations

Drug data in Neo4j (existing)
    → Function Call Tools (search_drug_by_name, check_drug_conflicts, etc.)
        → ReAct Agent tool suite
            → Multi-hop reasoning
            → Hybrid retrieval (vector + graph)
                → Source citations with provenance

Chat history in MySQL (existing)
    → Mem0 memory extraction
        → Persistent user profile (constitution, preferences, conditions)
            → Cross-session memory recall
                → Memory-informed recommendations

LLM abstraction layer (new)
    → Multi-model support (Qwen / GLM / DeepSeek)
        → Model fallback on failure
```

**Critical path:** Function Call tools must be defined and tested before ReAct agent can be built. Mem0 memory schema must be designed before the agent knows what to remember.

---

## MVP Recommendation

The minimum set that delivers the core value proposition of this upgrade:

**Must have for v2 to feel meaningfully different from v1:**

1. **ReAct agent with 4 core tools** — `search_drug_by_name`, `search_drugs_by_symptom`, `check_drug_conflicts`, `retrieve_hybrid`. Without these, ReAct is an empty shell.
2. **Mem0 cross-session memory** — at minimum, persist constitution + "有哪些过敏史". This is the feature users will talk about.
3. **Hybrid retrieval** — fixes the core reliability complaint (fuzzy Cypher CONTAINS recall instability). Users notice when the AI "doesn't find" what they're asking about.
4. **Structured citations** — show which graph node backed each claim. Essential for trust.
5. **Severity tiers for drug conflicts** — CRITICAL (禁忌) vs WARNING (慎用) vs INFO (注意). Flat warning is insufficient.

**Defer to next phase:**
- Multi-model switching (complex, low user-visible impact)
- Seasonal recommendations (requires new knowledge graph content)
- Full graph visualization upgrade (nice UX, not core function)
- Constitution retake flow (UX polish, not functional gap)
- Memory management UI (users need to use the system first to have memories)

---

## Sources and Confidence

| Area | Confidence | Basis |
|------|------------|-------|
| Existing features | HIGH | Direct codebase analysis of all backend files |
| ReAct agent tool design | HIGH | Domain expertise in LangGraph ReAct pattern; matches LangGraph prebuilt already in stack |
| Mem0 memory capabilities | HIGH | Mem0 API is designed for exactly this pattern (user_id scoped memories, semantic retrieval) |
| Medical AI anti-features | HIGH | Well-established domain constraints; consistent across regulatory guidance |
| Hybrid retrieval design | HIGH | Standard RAG pattern; vector + graph is established approach |
| Severity tier standards | MEDIUM | TCM pharmacology knowledge; specific severity classification should be validated with domain expert |
| Seasonal recommendation complexity | MEDIUM | TCM theory is clear; implementation scope estimated from existing graph structure |
