# Technology Stack

**Analysis Date:** 2026-04-01

## Languages

**Primary:**
- Python 3.10+ - Backend services, data processing, LLM integration
- JavaScript/TypeScript - Frontend UI and client logic
- Cypher - Neo4j graph queries

**Secondary:**
- SQL - MySQL relational queries

## Runtime

**Environment:**
- Python 3.10+ (backend)
- Node.js 16+ (frontend)
- Docker (Neo4j containerization)

**Package Manager:**
- pip (Python) - Lockfile: `requirements.txt`
- npm (Node.js) - Lockfile: `package-lock.json`

## Frameworks

**Core:**
- FastAPI 0.128.0 - High-performance async web framework for backend API
- Vue 3 5.5.24 - Progressive frontend framework
- Vite (rolldown-vite 7.2.5) - Frontend build tool and dev server

**LLM & Agent:**
- LangChain 1.2.13 - LLM orchestration framework
- LangGraph 1.1.3 - Agentic workflow framework
- LangGraph Prebuilt 1.0.8 - Pre-built agent components
- LangGraph SDK 0.3.12 - SDK for LangGraph operations

**Testing & Utilities:**
- Typer 0.20.0 - CLI framework for scripts

## Key Dependencies

**Critical:**
- openai 2.29.0 - OpenAI API client (compatibility layer)
- dashscope - Alibaba Qwen LLM API client (primary LLM provider)
- langsmith 0.7.22 - LangChain observability and debugging

**Database & ORM:**
- SQLAlchemy 2.0.48 - Async ORM for MySQL
- aiomysql 0.3.2 - Async MySQL driver
- PyMySQL 1.1.2 - MySQL connector
- neo4j 6.1.0 - Neo4j graph database driver

**Data Processing:**
- pandas 3.0.1 - Data manipulation and analysis
- numpy 2.4.3 - Numerical computing
- scikit-learn 1.8.0 - Machine learning utilities
- scipy 1.17.1 - Scientific computing

**Text Processing:**
- jieba 0.42.1 - Chinese text tokenization
- regex 2026.2.28 - Advanced regex patterns
- python-docx 1.2.0 - Word document parsing
- lxml 6.0.2 - XML/HTML parsing

**Frontend:**
- axios 1.13.5 - HTTP client for API calls
- echarts 6.0.0 - Data visualization library
- markdown-it 14.1.1 - Markdown parser
- highlight.js 11.11.1 - Syntax highlighting
- github-markdown-css 5.9.0 - GitHub markdown styling
- vue-router 4.6.4 - Vue routing

**Utilities:**
- httpx 0.28.1 - Async HTTP client
- requests-toolbelt 1.0.0 - HTTP utilities
- tenacity 9.1.4 - Retry logic
- tiktoken 0.12.0 - Token counting for LLMs
- orjson 3.11.7 - Fast JSON serialization
- ormsgpack 1.12.2 - MessagePack serialization
- python-dateutil 2.9.0.post0 - Date utilities
- pytz 2026.1.post1 - Timezone handling
- PyYAML 6.0.3 - YAML parsing

## Configuration

**Environment:**
- `.env` file in `backend/` directory
- Required variables: `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `SECRET_KEY`, `DASHSCOPE_API_KEY`
- Configuration loaded via Pydantic `BaseSettings` in `app/core/config.py`

**Build:**
- `vite.config.js` - Frontend build configuration
- `docker-compose.yml` - Neo4j container orchestration

## Platform Requirements

**Development:**
- Docker (for Neo4j 5.15.0)
- MySQL 5.7+ (local or remote)
- Python 3.10+
- Node.js 16+

**Production:**
- Docker Compose for Neo4j deployment
- MySQL database server
- Python ASGI server (uvicorn)
- Node.js for frontend build artifacts

---

*Stack analysis: 2026-04-01*
