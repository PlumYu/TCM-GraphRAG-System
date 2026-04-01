# Codebase Concerns

**Analysis Date:** 2026-04-01

## Security Issues

**Hardcoded Credentials in Graph Service:**
- Issue: Database credentials hardcoded directly in source code
- Files: `backend/app/services/graph_service.py` (lines 6-8), `backend/app/agent/nodes.py` (lines 17-19)
- Impact: Credentials exposed in version control; production deployment risk
- Fix approach: Move all credentials to environment variables via `settings` object like `backend/app/core/config.py` does

**SQL Injection Risk in Graph Queries:**
- Issue: String interpolation used in Cypher queries with user input
- Files: `backend/app/services/graph_service.py` (lines 20-25, 40-48, 70-76)
- Impact: Malicious input could manipulate graph queries
- Fix approach: Use parameterized queries consistently (already done in some places, apply everywhere)

**Missing Input Validation:**
- Issue: User input (`question`, `keyword`) passed directly to LLM and graph queries without sanitization
- Files: `backend/app/routers/chat.py` (line 35), `backend/app/services/graph_service.py` (line 15)
- Impact: Prompt injection, XSS if output rendered in frontend
- Fix approach: Add Pydantic validators to strip/escape dangerous characters

**JWT Token Expiration Too Long:**
- Issue: Default token expiration set to 24 hours
- Files: `backend/app/core/security.py` (line 25)
- Impact: Compromised tokens remain valid for extended period
- Fix approach: Reduce to 1-2 hours; implement refresh token mechanism

**Optional API Key Without Validation:**
- Issue: `DASHSCOPE_API_KEY` marked as `Optional[str] = None` but used without null checks
- Files: `backend/app/core/config.py` (line 15), `backend/app/services/llm.py` (line 8)
- Impact: Runtime error if key missing; no graceful degradation
- Fix approach: Make required in config; add startup validation

## Error Handling Issues

**Silent Exception Swallowing:**
- Issue: Exceptions caught and logged with `print()` but not re-raised or properly handled
- Files: `backend/app/services/graph_service.py` (lines 31-33, 60-62), `backend/app/services/llm.py` (lines 27-28, 52-53)
- Impact: Failures masked; client receives misleading responses
- Fix approach: Use structured logging; return explicit error states; propagate critical errors

**Generic Exception Handling:**
- Issue: Bare `except Exception` catches all errors indiscriminately
- Files: `backend/app/services/llm.py` (line 27), `backend/app/services/graph_service.py` (line 31)
- Impact: Difficult to debug; masks programming errors
- Fix approach: Catch specific exceptions (e.g., `Neo4jError`, `APIError`)

**Missing Null Checks:**
- Issue: Code assumes graph queries return results without validation
- Files: `backend/app/services/graph_service.py` (line 52: `.single()` without null check)
- Impact: AttributeError if query returns no results
- Fix approach: Add explicit null checks before accessing result properties

**Unhandled Stream Disconnection:**
- Issue: Stream interruption caught but error message not properly formatted
- Files: `backend/app/routers/chat.py` (lines 226-240)
- Impact: Incomplete error recovery; database update may fail silently
- Fix approach: Add retry logic; ensure transaction rollback on failure

## Performance Bottlenecks

**N+1 Query Problem in Chat History:**
- Issue: Chat history fetched with `.limit(6)` but no pagination or cursor-based approach
- Files: `backend/app/routers/chat.py` (lines 54-62)
- Impact: Scales poorly as conversation history grows
- Fix approach: Implement cursor-based pagination; add database index on `(user_id, session_id, created_at)`

**Synchronous Graph Operations in Async Context:**
- Issue: Neo4j driver calls wrapped in `asyncio.to_thread()` but driver not connection-pooled per request
- Files: `backend/app/routers/chat.py` (line 87), `backend/app/services/graph_service.py` (lines 27, 51)
- Impact: Thread pool exhaustion under load; blocking I/O
- Fix approach: Use async Neo4j driver; implement connection pooling

**Inefficient LLM Streaming:**
- Issue: Stream chunks yielded one character at a time; no buffering
- Files: `backend/app/routers/chat.py` (line 216)
- Impact: Excessive JSON serialization overhead; network overhead
- Fix approach: Buffer chunks (e.g., 50-100 chars) before yielding

**Large Prompt Context:**
- Issue: Full chat history + system prompt + graph context concatenated into single message
- Files: `backend/app/routers/chat.py` (lines 183-209)
- Impact: Token waste; slower LLM inference; cost increase
- Fix approach: Implement sliding window; summarize old messages

## Fragile Areas

**Agent Graph State Management:**
- Issue: State passed as plain dict; no type validation between nodes
- Files: `backend/app/agent/graph.py`, `backend/app/agent/nodes.py`
- Impact: Silent data loss if node returns unexpected keys; hard to debug
- Fix approach: Use strict TypedDict or Pydantic model for `GraphState`

**Triage Decision Logic Ambiguous:**
- Issue: `needs_clarification` and `is_chat` flags can both be true; routing logic unclear
- Files: `backend/app/agent/graph.py` (lines 10-27)
- Impact: Conflicting behavior; unclear which branch executes
- Fix approach: Make flags mutually exclusive; add explicit priority rules

**Missing Conflict Detection Validation:**
- Issue: `tcm_graph.detect_conflicts_in_text()` called but method not shown; unclear if it exists
- Files: `backend/app/routers/chat.py` (line 151)
- Impact: Runtime error if method missing; no fallback
- Fix approach: Add method existence check; implement graceful degradation

**Database Session Not Properly Closed on Error:**
- Issue: Session cleanup in `finally` block uses `anyio.CancelScope(shield=True)` but doesn't handle all error paths
- Files: `backend/app/routers/chat.py` (lines 229-240)
- Impact: Connection leak if database update fails
- Fix approach: Use context manager; ensure cleanup before response

## Test Coverage Gaps

**No Unit Tests:**
- What's not tested: Graph service queries, LLM service calls, auth logic, chat routing
- Files: `backend/app/services/`, `backend/app/routers/`, `backend/app/agent/`
- Risk: Regressions undetected; refactoring dangerous
- Priority: High

**No Integration Tests:**
- What's not tested: End-to-end chat flow, database transactions, Neo4j integration
- Files: All backend modules
- Risk: Production failures; deployment risk
- Priority: High

**No Mock Tests for External APIs:**
- What's not tested: LLM API failures, Neo4j connection failures, timeout scenarios
- Files: `backend/app/services/llm.py`, `backend/app/services/graph_service.py`
- Risk: Tests fail in CI/CD; unreliable test suite
- Priority: Medium

## Tech Debt

**Logging Uses print() Instead of Logger:**
- Issue: All logging done with `print()` statements
- Files: `backend/app/services/graph_service.py`, `backend/app/agent/nodes.py`, `backend/app/routers/chat.py`, all scripts
- Impact: No log levels; no structured logging; hard to filter/search logs
- Fix approach: Replace all `print()` with `logging.getLogger(__name__)` calls

**Inconsistent Error Response Format:**
- Issue: Some endpoints return error strings, others raise HTTPException
- Files: `backend/app/services/llm.py` (returns string), `backend/app/routers/auth.py` (raises exception)
- Impact: Frontend must handle multiple error formats
- Fix approach: Standardize on HTTPException with consistent schema

**Magic Strings Throughout Codebase:**
- Issue: Stop words, prompts, status messages hardcoded in multiple places
- Files: `backend/app/routers/chat.py` (lines 26-30, 110-178)
- Impact: Difficult to maintain; inconsistent messaging
- Fix approach: Move to `prompts/` directory; use configuration files

**No Type Hints in Some Modules:**
- Issue: `backend/app/services/graph_service.py` missing return type hints
- Files: `backend/app/services/graph_service.py` (lines 15, 35, 64)
- Impact: IDE autocomplete fails; harder to catch type errors
- Fix approach: Add complete type annotations to all functions

**Duplicate Neo4j Driver Initialization:**
- Issue: Driver created in both `backend/app/agent/nodes.py` and `backend/app/services/graph_service.py`
- Files: `backend/app/agent/nodes.py` (line 22), `backend/app/services/graph_service.py` (line 9)
- Impact: Multiple connections; resource waste; inconsistent configuration
- Fix approach: Single driver instance in `backend/app/core/` shared across modules

**Database URL Construction in Config:**
- Issue: Password embedded in connection string; no escaping for special characters
- Files: `backend/app/core/config.py` (line 18)
- Impact: Connection fails if password contains `@` or `:` characters
- Fix approach: Use SQLAlchemy URL object with proper escaping

## Scaling Limits

**Single Neo4j Connection Pool:**
- Current capacity: Default pool size (not configured)
- Limit: Under concurrent load, connection pool exhausted
- Scaling path: Configure `pool_size` and `max_overflow` in Neo4j driver initialization

**MySQL Connection Pool Not Tuned:**
- Current capacity: `pool_size=10, max_overflow=20` (lines 9-10 in `backend/app/db/session.py`)
- Limit: 30 concurrent connections; insufficient for production
- Scaling path: Increase pool size; implement connection pooling proxy (PgBouncer equivalent for MySQL)

**LLM API Rate Limiting:**
- Current capacity: No rate limiting implemented
- Limit: Dashscope API has rate limits; no backoff strategy
- Scaling path: Implement exponential backoff; add request queuing

**Graph Query Performance:**
- Current capacity: LIMIT 50 on graph traversal
- Limit: Large graphs will timeout; no query optimization
- Scaling path: Add database indexes; implement query result caching

## Dependencies at Risk

**Deprecated LangChain Version:**
- Risk: `langchain==1.2.13` is old; newer versions have breaking changes
- Impact: Security patches missed; compatibility issues with newer LangGraph
- Migration plan: Update to latest stable LangChain; test agent workflows

**Pinned Versions Without Upper Bounds:**
- Risk: Dependencies locked to exact versions; no flexibility for security patches
- Impact: Can't apply critical security updates without full regression testing
- Migration plan: Use version ranges (e.g., `langchain>=1.2,<2.0`) in `pyproject.toml`

**Neo4j Driver Version Mismatch:**
- Risk: `neo4j==6.1.0` may not support latest Neo4j server versions
- Impact: Connection failures; feature incompatibility
- Migration plan: Verify driver version matches server; update if needed

## Missing Critical Features

**No Request Rate Limiting:**
- Problem: No protection against abuse; no quota per user
- Blocks: Cannot safely expose API publicly
- Fix approach: Add FastAPI middleware with rate limiting (e.g., `slowapi`)

**No Audit Logging:**
- Problem: No record of who accessed what data; no compliance trail
- Blocks: Cannot meet regulatory requirements (HIPAA, GDPR)
- Fix approach: Log all user actions with timestamp, user ID, action type

**No Data Encryption at Rest:**
- Problem: Chat history stored in plaintext in MySQL
- Blocks: Cannot meet security compliance
- Fix approach: Encrypt sensitive fields (chat content, user data) using `cryptography` library

**No API Documentation:**
- Problem: No OpenAPI schema; no endpoint documentation
- Blocks: Frontend developers cannot integrate without reading code
- Fix approach: Add docstrings to all endpoints; FastAPI auto-generates Swagger UI

---

*Concerns audit: 2026-04-01*
