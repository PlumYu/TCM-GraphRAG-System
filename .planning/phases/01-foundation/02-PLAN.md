---
phase: 01-foundation
plan: 02
type: execute
wave: 2
depends_on:
  - 01-PLAN.md
files_modified:
  - backend/app/core/logging.py
  - backend/app/main.py
  - backend/app/agent/nodes.py
  - backend/app/services/graph_service.py
  - backend/app/services/llm.py
  - backend/app/routers/chat.py
  - backend/app/routers/drugs.py
autonomous: true
requirements:
  - FOUN-05
must_haves:
  truths:
    - "Application logs emit structured JSON in production mode (LOG_FORMAT=json)"
    - "All print statements replaced with logger.info/error calls"
    - "Logs include extra fields like request_id, user_id, phase, node"
  artifacts:
    - path: "backend/app/core/logging.py"
      provides: "Logging configuration module"
      exports: ["setup_logging", "get_logger"]
      min_lines: 30
    - path: "backend/app/main.py"
      provides: "Application startup with logging"
      pattern: "logger.info.*系统启动"
  key_links:
    - from: "backend/app/core/logging.py"
      to: "backend/app/core/config.py"
      via: "settings.LOG_FORMAT"
      pattern: "setup_logging.*settings.LOG_FORMAT"
    - from: "backend/app/main.py"
      to: "backend/app/core/logging.py"
      via: "lifespan startup"
      pattern: "setup_logging.*settings.LOG_FORMAT"
---

<objective>
Replace all print statements with structured logging using stdlib logging module with extra fields. Implement dual-mode output (text for development, JSON for production) controlled by LOG_FORMAT environment variable.

Purpose: Production-ready logging with structured fields for debugging, monitoring, and audit trails.
Output: logging.py module, all core files converted to logger calls.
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
<!-- Print statements to replace (from RESEARCH.md appendix) -->

From backend/app/main.py (lines 27-32):
```python
print("🌱 系统启动，正在初始化数据库表结构...")
print("✅ 表结构校验完成！")
print("👋 系统关闭，正在断开数据库...")
```

From backend/app/agent/nodes.py:
```python
print(f"--- [Agent Node] 分诊大夫 --- 正在识别意图: {question}")
print(f"   -> 意图判定: {'[闲聊]' if decision.is_chat else '[医疗]'}")
print(f"--- [Agent Node] 提取实体 --- 正在分析: {question}")
print(f"--- [Agent Node] 图谱检索 --- 匹配实体: {entities}")
```

From backend/app/services/graph_service.py:
```python
print(f"❌ 图谱查询出错: {e}")
print(f"❌ 可视化图谱查询出错: {e}")
print(f"❌ 风控雷达异常: {str(e)}")
```

From backend/app/services/llm.py:
```python
# Uses dashscope, will be replaced in Plan 04
```

From backend/app/routers/chat.py:
```python
# Multiple print statements for stream status
```
</interfaces>
</context>

<tasks>

<task type="auto" tdd="true">
  <name>Task 1: Create structured logging configuration module</name>
  <files>backend/app/core/logging.py</files>
  <read_first>
    - .planning/phases/01-foundation/01-RESEARCH.md (Pattern 5: logging setup)
    - .planning/phases/01-foundation/01-CONTEXT.md (D-08: stdlib logging + extra fields, D-09: dual mode)
  </read_first>
  <behavior>
    - Test 1: setup_logging("text") creates text-formatted log output
    - Test 2: setup_logging("json") creates JSON-formatted log output with timestamp, level, logger, message fields
    - Test 3: logger.info("test", extra={"key": "value"}) includes key in JSON output
  </behavior>
  <action>
    Create backend/app/core/logging.py with the following structure (per RESEARCH.md Pattern 5):

    ```python
    """Structured logging configuration for TCM-GraphRAG backend."""
    
    import logging
    import sys
    from pythonjsonlogger import jsonlogger
    from typing import Any, Dict
    
    class CustomJsonFormatter(jsonlogger.JsonFormatter):
        """Custom JSON formatter that handles extra fields properly."""
        
        def add_fields(
            self,
            log_record: Dict[str, Any],
            record: logging.LogRecord,
            message_dict: Dict[str, Any]
        ) -> None:
            super().add_fields(log_record, record, message_dict)
            # Rename standard fields for consistency
            log_record["timestamp"] = record.created
            log_record["level"] = record.levelname
            log_record["logger"] = record.name
    
    def setup_logging(log_format: str = "text") -> None:
        """
        Configure logging with text or JSON format.
        
        Args:
            log_format: "text" for development (human-readable),
                       "json" for production (structured)
        """
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.INFO)
        root_logger.handlers.clear()
        
        handler = logging.StreamHandler(sys.stdout)
        
        if log_format == "json":
            formatter = CustomJsonFormatter(
                "%(timestamp)s %(level)s %(logger)s %(message)s"
            )
        else:
            formatter = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S"
            )
        
        handler.setFormatter(formatter)
        root_logger.addHandler(handler)
    
    def get_logger(name: str) -> logging.Logger:
        """
        Get a logger instance with the given name.
        
        Args:
            name: Logger name (typically __name__ of the module)
        
        Returns:
            Configured logger instance
        """
        return logging.getLogger(name)
    ```
  </action>
  <verify>
    <automated>cd backend && grep -E "def setup_logging|class CustomJsonFormatter|def get_logger" app/core/logging.py | wc -l | grep -q "3"</automated>
  </verify>
  <done>
    - File backend/app/core/logging.py exists
    - CustomJsonFormatter class handles extra fields
    - setup_logging() accepts "text" or "json" parameter
    - get_logger() helper function exported
  </done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Replace print statements with logger calls in core files</name>
  <files>backend/app/main.py, backend/app/agent/nodes.py, backend/app/services/graph_service.py, backend/app/routers/chat.py, backend/app/routers/drugs.py</files>
  <read_first>
    - backend/app/main.py (current print statements)
    - backend/app/agent/nodes.py (current print statements)
    - backend/app/services/graph_service.py (current print statements)
    - backend/app/routers/chat.py (current print statements)
    - backend/app/routers/drugs.py (current print statements)
    - backend/app/core/logging.py (created in Task 1)
    - .planning/phases/01-foundation/01-CONTEXT.md (D-10: replace 20+ print statements)
  </read_first>
  <behavior>
    - Test 1: grep finds no print statements in main.py, nodes.py, graph_service.py
    - Test 2: grep finds logger imports in each file
    - Test 3: logger calls use extra={} for structured fields
  </behavior>
  <action>
    Replace all print statements with logger calls in the following files:

    **1. backend/app/main.py:**
    - Add import: `import logging` and `from app.core.logging import setup_logging`
    - At lifespan start: `setup_logging(settings.LOG_FORMAT)`
    - Replace `print("🌱 系统启动...")` → `logger.info("系统启动", extra={"phase": "lifespan_start"})`
    - Replace `print("✅ 表结构校验完成！")` → `logger.info("数据库初始化完成", extra={"phase": "lifespan_init"})`
    - Replace `print("👋 系统关闭...")` → `logger.info("系统关闭", extra={"phase": "lifespan_end"})`
    - Add `logger = logging.getLogger(__name__)` at module level

    **2. backend/app/agent/nodes.py:**
    - Add import: `import logging`
    - Add `logger = logging.getLogger(__name__)`
    - In triage_node:
      - `print(f"--- [Agent Node] 分诊大夫...")` → `logger.info("分诊大夫识别意图", extra={"node": "triage", "question": question})`
      - `print(f"   -> 意图判定...")` → `logger.info("意图判定完成", extra={"node": "triage", "is_chat": decision.is_chat})`
    - In extract_entities:
      - `print(f"--- [Agent Node] 提取实体...")` → `logger.info("提取实体", extra={"node": "extract", "question": question})`
    - In retrieve_from_neo4j:
      - `print(f"--- [Agent Node] 图谱检索...")` → `logger.info("图谱检索", extra={"node": "retrieve", "entities": entities})`

    **3. backend/app/services/graph_service.py:**
    - Add import: `import logging`
    - Add `logger = logging.getLogger(__name__)`
    - Replace all `print(f"❌ 图谱查询出错: {e}")` → `logger.error("图谱查询出错", extra={"error": str(e)})`
    - Replace `print(f"❌ 可视化图谱查询出错: {e}")` → `logger.error("可视化图谱查询出错", extra={"error": str(e)})`
    - Replace `print(f"❌ 风控雷达异常: {str(e)}")` → `logger.error("风控雷达异常", extra={"error": str(e)})`

    **4. backend/app/routers/chat.py:**
    - Add import: `import logging`
    - Add `logger = logging.getLogger(__name__)`
    - Replace all debug print statements with appropriate logger calls:
      - Stream start: `logger.info("开始流式响应", extra={"user_id": user_id, "session_id": session_id})`
      - Stream end: `logger.info("流式响应完成", extra={"user_id": user_id})`

    **5. backend/app/routers/drugs.py:**
    - Add import: `import logging`
    - Add `logger = logging.getLogger(__name__)`
    - Replace `print(f"🔍 原始分词: {cut_words}")` → `logger.info("搜索关键词分词", extra={"keywords": keywords, "cut_words": cut_words})`

    **Important rules:**
    - NEVER use emoji in log messages (remove from all replacements)
    - Use extra={} dict for contextual fields (user_id, node, question, error, etc.)
    - Use logger.info for normal operations, logger.error for exceptions
    - Keep Chinese messages (domain context)
  </action>
  <verify>
    <automated>cd backend && grep -r "print(" app/main.py app/agent/nodes.py app/services/graph_service.py app/routers/chat.py app/routers/drugs.py 2>/dev/null | grep -v "^#" | wc -l | grep -q "^0$"</automated>
  </verify>
  <done>
    - No print() calls in main.py, nodes.py, graph_service.py, chat.py, drugs.py (except comments)
    - All files have `import logging` and `logger = logging.getLogger(__name__)`
    - main.py calls setup_logging(settings.LOG_FORMAT) in lifespan
    - All log calls use extra={} for structured fields
    - No emoji prefixes in log messages
  </done>
</task>

</tasks>

<verification>
After both tasks complete:
1. Run `grep -r "print(" backend/app/main.py backend/app/agent/nodes.py backend/app/services/graph_service.py` - must find no print statements
2. Run `grep "setup_logging" backend/app/main.py` - must find the call
3. Run `grep "logger = logging.getLogger" backend/app/agent/nodes.py` - must find the declaration
4. Verify logging.py exports setup_logging and get_logger
</verification>

<success_criteria>
- [ ] logging.py module created with CustomJsonFormatter
- [ ] setup_logging() accepts text/json parameter
- [ ] All print statements replaced in main.py, nodes.py, graph_service.py, chat.py, drugs.py
- [ ] Logger calls use extra={} fields (node, question, error, user_id, phase)
- [ ] No emoji prefixes in log messages
- [ ] main.py calls setup_logging(settings.LOG_FORMAT) at startup
</success_criteria>

<output>
After completion, create `.planning/phases/01-foundation/01-02-SUMMARY.md`
</output>