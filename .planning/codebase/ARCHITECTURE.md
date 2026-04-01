# Architecture

**Analysis Date:** 2026-04-01

## Pattern Overview

**Overall:** LangGraph-based Agent with RAG (Retrieval-Augmented Generation) and Neo4j Knowledge Graph

**Key Characteristics:**
- Multi-stage intent routing (triage → entity extraction → graph retrieval)
- Streaming chat interface with real-time status updates
- Dual database backend: MySQL (relational) + Neo4j (knowledge graph)
- Structured LLM output using Pydantic models
- User profile-aware personalization (gender, TCM constitution)

## Layers

**API Layer:**
- Purpose: HTTP endpoints for client communication
- Location: `backend/app/routers/` (auth.py, chat.py, drugs.py, graph.py, user.py)
- Contains: FastAPI route handlers, request/response schemas
- Depends on: Services, database session, authentication
- Used by: Frontend clients

**Agent/Orchestration Layer:**
- Purpose: LangGraph workflow orchestration and intent routing
- Location: `backend/app/agent/` (graph.py, nodes.py, state.py)
- Contains: State machine definition, conditional routing logic, node implementations
- Depends on: LLM (Qwen), Neo4j driver, structured output models
- Used by: Chat router for intelligent request processing

**Service Layer:**
- Purpose: Business logic and external integrations
- Location: `backend/app/services/` (graph_service.py, llm.py)
- Contains: Neo4j queries, LLM calls, conflict detection
- Depends on: Neo4j driver, LangChain, external APIs
- Used by: Routers and agent nodes

**Data Access Layer:**
- Purpose: Database connectivity and session management
- Location: `backend/app/db/` (session.py, base.py)
- Contains: SQLAlchemy async engine, session factory
- Depends on: SQLAlchemy, database drivers
- Used by: All data-dependent services and routers

**Model Layer:**
- Purpose: Data structure definitions
- Location: `backend/app/models/` (user.py, drug.py, history.py)
- Contains: SQLAlchemy ORM models with mixins
- Depends on: SQLAlchemy, base classes
- Used by: Data access layer, routers

## Data Flow

**Chat Request Flow:**

1. Client sends question via `/api/chat/stream` or `/api/chat`
2. Authentication middleware validates JWT token
3. Chat router receives request with session_id and user context
4. Agent invokes LangGraph workflow:
   - **Triage Node**: Classifies intent (chat vs medical vs clarification needed)
   - **Route Decision**: Branches based on triage output
   - **Entity Extraction Node**: Extracts TCM entities (drugs, symptoms, etc.)
   - **Neo4j Retrieval Node**: Queries knowledge graph for context
5. Chat router enriches response with:
   - Conflict detection (drug interaction warnings)
   - User constitution-aware recommendations
   - Historical context (last 4 messages)
6. LLM generates response with grounding constraints
7. Response streamed back as Server-Sent Events (SSE)
8. Chat history persisted to MySQL

**State Management:**
- GraphState (TypedDict) maintains workflow state across nodes
- Fields: question, entities, graph_context, needs_clarification, is_chat, clarify_msg, answer
- State flows through conditional edges based on routing decisions

## Key Abstractions

**GraphState:**
- Purpose: Unified state container for LangGraph workflow
- Examples: `backend/app/agent/state.py`
- Pattern: TypedDict with optional fields for each processing stage

**TriageDecision & TCMEntities:**
- Purpose: Structured LLM outputs with validation
- Examples: `backend/app/agent/nodes.py` (lines 38-55)
- Pattern: Pydantic BaseModel with Field descriptions for LLM instruction

**TCMGraphService:**
- Purpose: Encapsulates Neo4j operations
- Examples: `backend/app/services/graph_service.py`
- Pattern: Singleton instance with methods for symptom lookup, drug details, conflict detection

**ChatHistory Model:**
- Purpose: Persistent conversation storage with session isolation
- Examples: `backend/app/models/history.py`
- Pattern: SQLAlchemy ORM with user_id + session_id composite key

## Entry Points

**FastAPI Application:**
- Location: `backend/app/main.py`
- Triggers: Server startup (uvicorn)
- Responsibilities: Initialize database tables, register routers, manage lifespan

**Chat Stream Endpoint:**
- Location: `backend/app/routers/chat.py` (line 32)
- Triggers: POST /api/chat/stream
- Responsibilities: Orchestrate agent, stream responses, persist history

**Agent Graph:**
- Location: `backend/app/agent/graph.py` (line 30)
- Triggers: Called from chat router via `tcm_agent.invoke()`
- Responsibilities: Execute multi-stage workflow with conditional routing

## Error Handling

**Strategy:** Explicit exception raising with context, graceful degradation for graph queries

**Patterns:**
- Neo4j query failures return empty lists/dicts with error logging
- LLM call failures propagate as exceptions (no silent fallback)
- Stream interruption handled via `request.is_disconnected()` check
- Database errors caught in finally block with shield context manager

## Cross-Cutting Concerns

**Logging:** Print statements (should migrate to structured logging module)

**Validation:** 
- Pydantic schemas for request/response
- Structured LLM output validation via `with_structured_output()`
- Email validation via EmailStr

**Authentication:** 
- JWT token-based via `get_current_user` dependency
- Token creation in auth router, verification in deps.py

**Personalization:**
- User gender and TCM constitution injected into system prompt
- Constitution-aware drug recommendations and warnings
- Session-based conversation history for context continuity
