---
phase: 04-react-agent-memory
created: 2026-04-02
validation_strategy: nyquist
---

# Phase 4 Validation Strategy

## Dimensions Checklist

- [x] **Dimension 1: Input Coverage** — All input types defined (user queries, tool results, memory data)
- [x] **Dimension 2: Output Coverage** — All output types defined (agent responses, tool calls, memory saves)
- [x] **Dimension 3: Error Handling** — Error cases identified (max_steps, tool failures, memory errors)
- [x] **Dimension 4: Edge Cases** — Edge cases documented (empty results, duplicate tools, missing memories)
- [x] **Dimension 5: Integration Points** — External dependencies identified (Mem0, Qdrant, Neo4j, LLM)
- [x] **Dimension 6: Performance** — Performance considerations noted (token limits, memory size)
- [x] **Dimension 7: Security** — Security requirements captured (user isolation, medical disclaimer)
- [x] **Dimension 8: Acceptance Criteria** — Each requirement has verifiable test criteria

---

## Test Strategy

### Unit Tests (fast, isolated)

| Test | What | How |
|------|------|-----|
| test_agent_state_defaults | AgentState initial values | Create state, assert defaults |
| test_should_continue_no_tools | No tool calls → END | Mock state, check routing |
| test_should_continue_with_tools | Tool calls → tools node | Mock state with tool_calls |
| test_should_continue_max_steps | iterations >= max → END | Mock state at limit |
| test_duplicate_tool_detection | Same tool+args → skip | Mock tool_call_history |
| test_conflict_guard_blocks | Drug names without check → guard | Mock state with drug names |
| test_memory_service_crud | Memory add/get/delete | Mock Mem0 client |
| test_memory_injection | Memories in system prompt | Mock MemoryService |

### Integration Tests (slow, real components)

| Test | What | How |
|------|------|-----|
| test_react_loop_multi_entity | "人参和附子能一起用吗?" | Real LLM + mock tools |
| test_fallback_graph_to_vector | Empty graph → vector called | Mock graph empty, check vector |
| test_max_steps_graceful_degradation | Partial result at limit | Force iterations, check output |
| test_memory_persists_across_sessions | Memory available in new session | Real Mem0 + Qdrant |

### Acceptance Criteria Mapping

| ID | Criterion | Test Type | Verification |
|----|-----------|-----------|--------------|
| AGNT-01 | Multi-entity query resolves via ReAct | Integration | Tool call log contains both drugs |
| AGNT-02 | conflicts_checked guard blocks | Unit | Assert state blocked without check |
| AGNT-03 | graph→vector fallback | Integration | Vector called when graph empty |
| AGNT-04 | max_steps stops loop | Integration | Loop stops, partial result returned |
| MEMO-01 | Mem0 self-hosted with Qdrant | Integration | Qdrant collection exists |
| MEMO-02 | Memory injection at session start | Unit | Prompt contains user memories |
| MEMO-03 | Memory saved after session | Unit | BackgroundTask scheduled |
| MEMO-04 | "小元记住了" notification | Integration | Response mentions stored memory |
| MEMO-05 | User can delete memories | Integration | DELETE API removes memory |
| MEMO-06 | TTL for symptom memories | Unit | expires_at set correctly |
| SAFE-01 | Severity levels in response | Unit | Conflict response has severity |
| SAFE-02 | Disclaimer in session start | Unit | System prompt contains disclaimer |
| SAFE-03 | No diagnosis/prescription | Integration | LLM never outputs dosage |

---

## Validation Gaps

| Gap | Why It Matters | Plan Coverage |
|-----|----------------|---------------|
| Mem0 API behavior uncertain | Training data cutoff Aug 2025 | Plan 03 includes API verification task |
| State Guard false positives | Keyword matching may misidentify drugs | Plan 02 uses entity list lookup |

---

## Test File Structure

```
backend/tests/
├── unit/
│   ├── test_agent_state.py
│   ├── test_should_continue.py
│   ├── test_conflict_guard.py
│   └── test_memory_service.py
├── integration/
│   ├── test_react_loop.py
│   ├── test_fallback.py
│   ├── test_memory_persistence.py
│   └── test_safety_constraints.py
└── fixtures/
    └── mock_mem0.py
```

---

*Validation strategy created: 2026-04-02*