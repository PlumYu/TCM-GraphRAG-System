---
phase: 01-foundation
plan: 04
type: execute
wave: 2
depends_on:
  - 01-PLAN.md
files_modified:
  - backend/app/services/llm.py
  - backend/app/agent/nodes.py
  - backend/app/services/graph_service.py
autonomous: true
requirements:
  - FOUN-02
  - FOUN-03
must_haves:
  truths:
    - "A developer can switch LLM provider by changing LLM_PROVIDER env var"
    - "No hardcoded Neo4j credentials in nodes.py or graph_service.py"
    - "All LLM calls use ChatOpenAI wrapper (no dashscope direct calls)"
  artifacts:
    - path: "backend/app/services/llm.py"
      provides: "Unified LLM service"
      contains: "class LLMService"
      exports: ["llm_service", "LLMService"]
    - path: "backend/app/agent/nodes.py"
      provides: "Neo4j from Settings"
      pattern: "settings.NEO4J_URI.*settings.NEO4J_USER"
    - path: "backend/app/services/graph_service.py"
      provides: "Neo4j from Settings"
      pattern: "settings.NEO4J_URI.*settings.NEO4J_PASSWORD"
  key_links:
    - from: "backend/app/services/llm.py"
      to: "backend/app/core/config.py"
      via: "settings.LLM_PROVIDER, settings.LLM_API_KEY"
      pattern: "ChatOpenAI.*api_key=settings.LLM_API_KEY"
    - from: "backend/app/agent/nodes.py"
      to: "backend/app/core/config.py"
      via: "settings.NEO4J_*"
      pattern: "GraphDatabase.driver.*settings.NEO4J_URI"
    - from: "backend/app/services/graph_service.py"
      to: "backend/app/core/config.py"
      via: "settings.NEO4J_*"
      pattern: "self.uri.*settings.NEO4J_URI"
---

<objective>
Create unified LLM abstraction layer using ChatOpenAI with provider switching via environment variable. Remove all hardcoded Neo4j connection parameters from nodes.py and graph_service.py, replacing them with Settings-based configuration. Per user decision D-07, clean up all dashscope direct calls.

Purpose: Single LLM interface supporting Qwen/GLM/DeepSeek, centralized Neo4j config eliminating scattered credentials.
Output: LLMService class, updated nodes.py and graph_service.py using Settings.
</objective>

<execution_context>
@$HOME/.claude/get-shit-done/workflows/execute-plan.md
@$HOME/.claude/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/PROJECT.md
@.planning/ROADMAP.md
@.planning/STATE.md
@.planning/phases/01-foundation/01-CONTEXT.md
@.planning/phases/01-foundation/01-RESEARCH.md
@.planning/codebase/CONVENTIONS.md

<!-- Reference Plan 01 for Settings -->
@.planning/phases/01-foundation/01-PLAN.md

<interfaces>
<!-- Current hardcoded params to remove -->

From backend/app/agent/nodes.py (lines 17-22):
```python
NEO4J_URI = os.getenv("NEO4J_URI", "neo4j://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "tcm_password_123")
driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
```

From backend/app/services/graph_service.py (lines 6-8):
```python
self.uri = "neo4j://localhost:7687"
self.user = "neo4j"
self.password = "tcm_password_123"
self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
```

From backend/app/services/llm.py (current dashscope calls):
```python
import dashscope
from dashscope import Generation
dashscope.api_key = settings.DASHSCOPE_API_KEY
response = Generation.call(model='qwen-turbo', messages=messages, ...)
```

From backend/app/agent/nodes.py (current ChatOpenAI - keep pattern):
```python
llm = ChatOpenAI(
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    model="qwen-plus",
    temperature=0
)
```
</interfaces>
</context>

<tasks>

<task type="auto" tdd="true">
  <name>Task 1: Create unified LLMService with ChatOpenAI wrapper</name>
  <files>backend/app/services/llm.py</files>
  <read_first>
    - backend/app/services/llm.py (current dashscope calls to replace)
    - backend/app/agent/nodes.py (current ChatOpenAI pattern to reference)
    - backend/app/core/config.py (LLM_* fields from Plan 01)
    - .planning/phases/01-foundation/01-RESEARCH.md (Pattern 4: LLM abstraction)
    - .planning/phases/01-foundation/01-CONTEXT.md (D-05: ChatOpenAI unified, D-06: .env provider, D-07: clean dashscope)
  </read_first>
  <behavior>
    - Test 1: LLMService uses ChatOpenAI with settings.LLM_API_KEY_RESOLVED
    - Test 2: LLMService.PROVIDER_CONFIGS contains qwen, glm, deepseek entries
    - Test 3: No dashscope imports in llm.py after rewrite
    - Test 4: llm_service singleton exported
  </behavior>
  <action>
    Rewrite backend/app/services/llm.py completely (per RESEARCH.md Pattern 4):

    ```python
    """Unified LLM service supporting Qwen, GLM, DeepSeek via ChatOpenAI."""
    
    import logging
    from typing import AsyncIterator, List, Dict
    from langchain_openai import ChatOpenAI
    from app.core.config import settings
    
    logger = logging.getLogger(__name__)
    
    class LLMService:
        """
        Unified LLM service supporting multiple providers.
        
        Provider switching controlled by LLM_PROVIDER environment variable.
        All providers use OpenAI-compatible interface via ChatOpenAI.
        """
        
        _instance = None
        _llm: ChatOpenAI = None
        
        # Provider configuration mapping (per RESEARCH.md Pattern 4)
        PROVIDER_CONFIGS = {
            "qwen": {
                "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
                "default_model": "qwen-plus",
            },
            "glm": {
                "base_url": "https://open.bigmodel.cn/api/paas/v4/",
                "default_model": "glm-4",
            },
            "deepseek": {
                "base_url": "https://api.deepseek.com/v1",
                "default_model": "deepseek-chat",
            },
        }
        
        def __new__(cls):
            """Singleton pattern to ensure single LLM instance."""
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialize()
            return cls._instance
        
        def _initialize(self):
            """Initialize ChatOpenAI with provider-specific configuration."""
            provider = settings.LLM_PROVIDER.lower()
            if provider not in self.PROVIDER_CONFIGS:
                logger.warning(
                    "Unknown LLM provider, falling back to qwen",
                    extra={"requested": provider, "fallback": "qwen"}
                )
                provider = "qwen"
            
            config = self.PROVIDER_CONFIGS[provider]
            
            # Allow override from settings (per CONTEXT.md discretion)
            base_url = settings.LLM_BASE_URL or config["base_url"]
            model = settings.LLM_MODEL_NAME or config["default_model"]
            api_key = settings.LLM_API_KEY_RESOLVED  # Handles backward compatibility
            
            self._llm = ChatOpenAI(
                api_key=api_key,
                base_url=base_url,
                model=model,
                temperature=0,  # Per existing nodes.py pattern
            )
            
            logger.info(
                "LLM service initialized",
                extra={
                    "provider": provider,
                    "model": model,
                    "base_url": base_url,
                }
            )
        
        def get_llm(self) -> ChatOpenAI:
            """Get the ChatOpenAI instance for direct use."""
            return self._llm
        
        async def call(self, messages: List[Dict]) -> str:
            """
            Non-streaming call.
            
            Args:
                messages: List of message dicts with role and content
            
            Returns:
                Response content string
            """
            response = await self._llm.ainvoke(messages)
            return response.content
        
        async def stream(self, messages: List[Dict]) -> AsyncIterator[str]:
            """
            Streaming call for SSE responses.
            
            Args:
                messages: List of message dicts with role and content
            
            Yields:
                Content chunks as strings
            """
            async for chunk in self._llm.astream(messages):
                yield chunk.content
    
    # Singleton instance for application-wide use
    llm_service = LLMService()
    ```

    **Key changes:**
    1. Remove all dashscope imports: `import dashscope`, `from dashscope import Generation`
    2. Remove `dashscope.api_key = settings.DASHSCOPE_API_KEY`
    3. Remove `Generation.call()` usages
    4. Remove `call_qwen_multi_turn` and `call_qwen_stream` functions (replaced by LLMService methods)
    5. Export `llm_service` singleton for use in nodes.py and routers
  </action>
  <verify>
    <automated>cd backend && grep -E "class LLMService|llm_service|PROVIDER_CONFIGS|from langchain_openai import ChatOpenAI" app/services/llm.py | wc -l | grep -q "4"</automated>
  </verify>
  <done>
    - LLMService class with PROVIDER_CONFIGS dict (qwen, glm, deepseek)
    - ChatOpenAI initialized with settings.LLM_API_KEY_RESOLVED, base_url, model
    - Provider selected by settings.LLM_PROVIDER
    - call() and stream() async methods
    - llm_service singleton exported
    - No dashscope imports (Generation.call removed)
  </done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Remove hardcoded Neo4j params from nodes.py</name>
  <files>backend/app/agent/nodes.py</files>
  <read_first>
    - backend/app/agent/nodes.py (current hardcoded Neo4j lines 17-22)
    - backend/app/core/config.py (NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD from Plan 01)
    - .planning/phases/01-foundation/01-RESEARCH.md (Pattern 6: Neo4j config centralization)
    - .planning/phases/01-foundation/01-CONTEXT.md (D-03: centralized config)
  </read_first>
  <behavior>
    - Test 1: grep finds settings.NEO4J_URI in nodes.py
    - Test 2: grep finds NO os.getenv("NEO4J_*") in nodes.py
    - Test 3: driver uses settings for auth
  </behavior>
  <action>
    **1. Remove hardcoded Neo4j variables (lines 17-19):**
    Delete these lines:
    ```python
    NEO4J_URI = os.getenv("NEO4J_URI", "neo4j://localhost:7687")
    NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
    NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "tcm_password_123")
    ```

    **2. Add Settings import:**
    ```python
    from app.core.config import settings
    ```

    **3. Update driver initialization (line 22):**
    Replace:
    ```python
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    ```
    With:
    ```python
    driver = GraphDatabase.driver(
        settings.NEO4J_URI,
        auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
    )
    ```

    **4. Remove os.getenv for Neo4j:**
    Ensure no `os.getenv("NEO4J_*")` remains in the file.

    **5. Update LLM initialization to use llm_service (optional - can stay as is for now):**
    The existing ChatOpenAI in nodes.py can optionally be replaced with llm_service.get_llm(), but this is NOT mandatory for this task. Keep current pattern if simpler:
    ```python
    # Current pattern (can keep):
    llm = ChatOpenAI(
        api_key=os.getenv("DASHSCOPE_API_KEY"),
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        model="qwen-plus",
        temperature=0
    )
    
    # OR replace with llm_service (recommended but optional):
    from app.services.llm import llm_service
    llm = llm_service.get_llm()
    ```

    For this task, focus on Neo4j cleanup. LLM unification in nodes.py can be a follow-up refinement.
  </action>
  <verify>
    <automated>cd backend && grep -E "settings.NEO4J_URI|settings.NEO4J_USER|settings.NEO4J_PASSWORD" app/agent/nodes.py | wc -l | grep -q "3"</automated>
  </verify>
  <done>
    - No NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD module-level constants in nodes.py
    - No os.getenv("NEO4J_*") in nodes.py
    - driver uses settings.NEO4J_URI, settings.NEO4J_USER, settings.NEO4J_PASSWORD
    - Import from app.core.config import settings added
  </done>
</task>

<task type="auto" tdd="true">
  <name>Task 3: Remove hardcoded Neo4j params from graph_service.py</name>
  <files>backend/app/services/graph_service.py</files>
  <read_first>
    - backend/app/services/graph_service.py (current hardcoded lines 6-8)
    - backend/app/core/config.py (NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD from Plan 01)
    - .planning/phases/01-foundation/01-RESEARCH.md (Pattern 6)
    - .planning/phases/01-foundation/01-CONTEXT.md (D-03: single Settings class)
  </read_first>
  <behavior>
    - Test 1: TCMGraphService.__init__ uses settings.NEO4J_URI
    - Test 2: grep finds NO hardcoded "neo4j://localhost:7687" in graph_service.py
    - Test 3: grep finds NO hardcoded "tcm_password_123" in graph_service.py
  </behavior>
  <action>
    **1. Add Settings import:**
    ```python
    from app.core.config import settings
    ```

    **2. Update TCMGraphService.__init__ (lines 5-9):**
    Replace:
    ```python
    def __init__(self):
        self.uri = "neo4j://localhost:7687"
        self.user = "neo4j"
        self.password = "tcm_password_123"
        self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
    ```
    With:
    ```python
    def __init__(self):
        self.uri = settings.NEO4J_URI
        self.user = settings.NEO4J_USER
        self.password = settings.NEO4J_PASSWORD
        self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
    ```

    **3. Verify no hardcoded Neo4j strings remain:**
    - No "neo4j://localhost:7687"
    - No "tcm_password_123"
    - No "neo4j" as hardcoded user

    All connection params must come from settings.
  </action>
  <verify>
    <automated>cd backend && grep -E "settings.NEO4J_URI|settings.NEO4J_USER|settings.NEO4J_PASSWORD" app/services/graph_service.py | wc -l | grep -q "3"</automated>
  </verify>
  <done>
    - TCMGraphService.__init__ uses settings.NEO4J_URI, settings.NEO4J_USER, settings.NEO4J_PASSWORD
    - No hardcoded Neo4j connection strings ("neo4j://localhost:7687", "tcm_password_123")
    - Import from app.core.config import settings added
  </done>
</task>

</tasks>

<verification>
After all tasks complete:
1. Run `grep "settings.NEO4J_URI" backend/app/agent/nodes.py backend/app/services/graph_service.py` - must find 2 occurrences
2. Run `grep "tcm_password_123" backend/app/agent/nodes.py backend/app/services/graph_service.py` - must find 0 occurrences
3. Run `grep "class LLMService" backend/app/services/llm.py` - must find it
4. Run `grep "Generation.call" backend/app/services/llm.py` - must find 0 occurrences (dashscope removed)
5. Run `grep "PROVIDER_CONFIGS" backend/app/services/llm.py` - must find the dict with qwen/glm/deepseek
</verification>

<success_criteria>
- [ ] LLMService class created with ChatOpenAI wrapper
- [ ] PROVIDER_CONFIGS dict contains qwen, glm, deepseek providers
- [ ] llm_service singleton exported
- [ ] No dashscope imports or Generation.call in llm.py
- [ ] nodes.py uses settings.NEO4J_URI, settings.NEO4J_USER, settings.NEO4J_PASSWORD
- [ ] graph_service.py uses settings.NEO4J_URI, settings.NEO4J_USER, settings.NEO4J_PASSWORD
- [ ] No hardcoded Neo4j credentials in either file
</success_criteria>

<output>
After completion, create `.planning/phases/01-foundation/01-04-SUMMARY.md`
</output>