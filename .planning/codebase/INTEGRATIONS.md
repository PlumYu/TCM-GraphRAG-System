# External Integrations

**Analysis Date:** 2026-04-01

## APIs & External Services

**LLM Provider:**
- Alibaba Qwen (通义千问) - Primary LLM for multi-turn dialogue and streaming responses
  - SDK/Client: `dashscope` (Alibaba DashScope SDK)
  - Auth: `DASHSCOPE_API_KEY` environment variable
  - Model: `qwen-turbo`
  - Features: Multi-turn conversation, streaming output, incremental token generation

**OpenAI Compatibility:**
- openai 2.29.0 - Installed for compatibility but primary provider is Qwen via DashScope

## Data Storage

**Databases:**
- MySQL 5.7+ (Relational)
  - Connection: `mysql+aiomysql://[user]:[password]@[host]:[port]/[database]`
  - Client: SQLAlchemy 2.0.48 (async ORM)
  - Driver: aiomysql 0.3.2 (async) + PyMySQL 1.1.2 (fallback)
  - Purpose: User accounts, drug dictionary, chat history, risk data
  - Config vars: `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`

- Neo4j 5.15.0 (Graph Database)
  - Connection: `neo4j://localhost:7687`
  - Client: neo4j 6.1.0 Python driver
  - Auth: Username `neo4j`, password `tcm_password_123` (hardcoded in `app/services/graph_service.py`)
  - Purpose: Drug-symptom relationships, ingredient mappings, drug conflict detection
  - Deployment: Docker container via `docker-compose.yml`
  - Plugins: APOC (graph computation plugin)
  - Data persistence: Volume mount at `./neo4j_data/`

**File Storage:**
- Local filesystem only - No cloud storage integration

**Caching:**
- None detected

## Authentication & Identity

**Auth Provider:**
- Custom JWT-based authentication
  - Implementation: `app/core/security.py`
  - Secret key: `SECRET_KEY` environment variable
  - Routes: `/api/auth` endpoints in `app/routers/auth.py`

## Monitoring & Observability

**Error Tracking:**
- None detected

**Logs:**
- Console output via print statements (not structured logging)
- SQLAlchemy echo mode enabled in `app/db/session.py` for SQL debugging

**LLM Observability:**
- LangSmith 0.7.22 - Optional integration for LangChain debugging and tracing

## CI/CD & Deployment

**Hosting:**
- Local development: Python uvicorn + Node.js dev server
- Production: Docker Compose (Neo4j only), manual deployment for FastAPI and frontend

**CI Pipeline:**
- None detected

## Environment Configuration

**Required env vars:**
- `DB_HOST` - MySQL hostname
- `DB_PORT` - MySQL port (default 3306)
- `DB_USER` - MySQL username
- `DB_PASSWORD` - MySQL password
- `DB_NAME` - MySQL database name (e.g., `tcm_rag`)
- `SECRET_KEY` - JWT signing key for authentication
- `DASHSCOPE_API_KEY` - Alibaba Qwen API key (format: `sk-...`)

**Secrets location:**
- `.env` file in `backend/` directory (not committed to git)
- Neo4j credentials hardcoded in `app/services/graph_service.py` (security concern)

## Webhooks & Callbacks

**Incoming:**
- None detected

**Outgoing:**
- None detected

## Data Flow

**Chat Request Flow:**
1. Frontend sends user message via `/api/chat` endpoint
2. Backend retrieves chat history from MySQL
3. LangGraph agent processes message through triage, entity extraction, Neo4j retrieval nodes
4. Neo4j graph service queries drug relationships and conflict detection
5. Qwen LLM generates response via DashScope API
6. Response streamed back to frontend via Server-Sent Events (SSE)
7. Chat history persisted to MySQL

**Data Initialization:**
1. `scripts/init_db_data.py` - Loads drug data into MySQL and Neo4j
2. `scripts/import_risk_data.py` - Loads drug conflict rules into Neo4j
3. `sync_mysql_to_neo4j.py` - Syncs MySQL data to Neo4j graph

---

*Integration audit: 2026-04-01*
