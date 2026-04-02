---
phase: 01-foundation
plan: 03
type: execute
wave: 2
depends_on:
  - 01-PLAN.md
files_modified:
  - backend/app/models/user.py
  - backend/app/models/drug.py
  - backend/app/models/history.py
  - backend/app/models/mixins.py
  - backend/app/main.py
  - backend/app/db/session.py
  - backend/app/db/base.py
  - backend/migrations/
autonomous: true
requirements:
  - FOUN-01
must_haves:
  truths:
    - "Application starts successfully with Tortoise ORM"
    - "User, Drug, ChatHistory models function identically to SQLAlchemy version"
    - "/health endpoint returns 200 after ORM migration"
  artifacts:
    - path: "backend/app/models/user.py"
      provides: "User model with Tortoise ORM"
      contains: "class User.*Model"
      pattern: "fields.IntField.*fields.CharField"
    - path: "backend/app/models/drug.py"
      provides: "Drug model with Tortoise ORM"
      contains: "class Drug.*Model"
    - path: "backend/app/models/history.py"
      provides: "ChatHistory model with Tortoise ORM"
      contains: "class ChatHistory.*Model.*ForeignKeyField"
    - path: "backend/app/main.py"
      provides: "Lifespan with Tortoise.init()"
      contains: "await Tortoise.init"
    - path: "backend/migrations/"
      provides: "Aerich migration directory"
      exists: true
  key_links:
    - from: "backend/app/main.py"
      to: "backend/app/core/config.py"
      via: "TORTOISE_ORM config"
      pattern: "Tortoise.init.*config=TORTOISE_ORM"
    - from: "backend/app/models/*.py"
      to: "backend/app/main.py"
      via: "Tortoise.init modules"
      pattern: "modules.*models.*app.models"
---

<objective>
Migrate all SQLAlchemy models (User, Drug, ChatHistory) to Tortoise ORM. Replace SQLAlchemy engine with direct Tortoise.init() in lifespan. Set up Aerich for migration management. Per user decision D-03, this is a single atomic commit switching all models.

Purpose: Native async ORM with simpler model definitions, no SQLAlchemy complexity.
Output: Tortoise ORM models, updated lifespan, Aerich configuration, removed SQLAlchemy files.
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

<!-- Reference Plan 01 for Settings and pyproject.toml -->
@.planning/phases/01-foundation/01-PLAN.md

<interfaces>
<!-- Current SQLAlchemy models to migrate -->

From backend/app/models/user.py:
```python
class User(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True, index=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False)
    gender: Mapped[str] = mapped_column(String(10), nullable=False)
    constitutions = Column(JSON, nullable=True, default=["未知"])
    chat_histories = relationship("ChatHistory", back_populates="user")
```

From backend/app/models/drug.py:
```python
class Drug(Base, TimestampMixin):
    __tablename__ = "drugs"
    id: Mapped[int] = mapped_column(primary_key=True, index=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    ingredients: Mapped[str] = mapped_column(Text, nullable=False)
    character: Mapped[str] = mapped_column(Text, nullable=True)
    specification: Mapped[str] = mapped_column(String(255), nullable=True)
    functions: Mapped[str] = mapped_column(Text, nullable=False)
    adverse_reactions: Mapped[str] = mapped_column(Text, nullable=True)
    precautions: Mapped[str] = mapped_column(Text, nullable=True)
```

From backend/app/models/history.py:
```python
class ChatHistory(Base):
    __tablename__ = "chat_history"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    session_id = Column(String(64), nullable=False, index=True, server_default="default")
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    user = relationship("User", back_populates="chat_histories")
```

From backend/app/db/session.py:
```python
engine = create_async_engine(settings.DATABASE_URL, ...)
AsyncSessionLocal = async_sessionmaker(bind=engine, ...)
async def get_db() -> AsyncSession: ...
```

From backend/app/main.py lifespan:
```python
async with engine.begin() as conn:
    await conn.run_sync(Base.metadata.create_all)
```
</interfaces>
</context>

<tasks>

<task type="auto" tdd="true">
  <name>Task 1: Create Tortoise ORM models (User, Drug, ChatHistory)</name>
  <files>backend/app/models/user.py, backend/app/models/drug.py, backend/app/models/history.py, backend/app/models/mixins.py</files>
  <read_first>
    - backend/app/models/user.py (current SQLAlchemy User model)
    - backend/app/models/drug.py (current SQLAlchemy Drug model)
    - backend/app/models/history.py (current SQLAlchemy ChatHistory model)
    - backend/app/models/mixins.py (current mixin classes)
    - .planning/phases/01-foundation/01-RESEARCH.md (Pattern 1: Tortoise model definition, Code Examples)
    - .planning/phases/01-foundation/01-CONTEXT.md (D-02: in-place table mapping, D-03: one-time replacement)
  </read_first>
  <behavior>
    - Test 1: User model has id, username, email, hashed_password, gender, constitutions fields
    - Test 2: ChatHistory has ForeignKeyField to User
    - Test 3: Drug model preserves all fields from SQLAlchemy version
    - Test 4: constitutions JSONField has default=["未知"]
  </behavior>
  <action>
    **1. Update backend/app/models/mixins.py:**
    Convert mixin classes to work with Tortoise (keep as classes, not Model subclasses):
    ```python
    """Mixin classes for Tortoise ORM models."""

    from tortoise import fields
    from datetime import datetime

    class TimestampMixin:
        """Mixin for created_at and updated_at timestamps."""
        created_at = fields.DatetimeField(auto_now_add=True, null=False)
        updated_at = fields.DatetimeField(auto_now=True, null=False)

    class SoftDeleteMixin:
        """Mixin for soft delete functionality."""
        deleted_at = fields.DatetimeField(null=True, default=None)
        
        @property
        def is_deleted(self) -> bool:
            return self.deleted_at is not None
    ```

    **2. Rewrite backend/app/models/user.py:**
    ```python
    """User model for TCM GraphRAG system."""

    from tortoise import Model, fields
    from app.models.mixins import TimestampMixin, SoftDeleteMixin

    class User(Model, TimestampMixin, SoftDeleteMixin):
        """User model for authentication and profile."""
        
        id = fields.IntField(pk=True, autoincrement=True)
        username = fields.CharField(max_length=50, unique=True, index=True, description="用户名")
        email = fields.CharField(max_length=100, unique=True, index=True, description="邮箱")
        hashed_password = fields.CharField(max_length=255, description="加密密码")
        is_active = fields.BooleanField(default=True, description="是否激活")
        is_superuser = fields.BooleanField(default=False, description="是否管理员")
        gender = fields.CharField(max_length=10, null=False, description="性别: 男/女")
        constitutions = fields.JSONField(default=["未知"], null=True, description="中医体质标签")
        
        # Reverse relation to chat histories
        chat_histories: fields.ReverseRelation["ChatHistory"]
        
        class Meta:
            table = "users"
        
        def __repr__(self):
            return f"<User(id={self.id}, username={self.username})>"
    ```

    **3. Rewrite backend/app/models/drug.py:**
    ```python
    """Drug model for TCM knowledge."""

    from tortoise import Model, fields
    from app.models.mixins import TimestampMixin

    class Drug(Model, TimestampMixin):
        """中药模型."""
        
        id = fields.IntField(pk=True, autoincrement=True)
        name = fields.CharField(max_length=255, index=True, null=False, description="药品名称")
        ingredients = fields.TextField(null=False, description="主要成分")
        character = fields.TextField(null=True, description="性状")
        specification = fields.CharField(max_length=255, null=True, description="规格")
        functions = fields.TextField(null=False, description="主治功能")
        adverse_reactions = fields.TextField(null=True, description="不良反应")
        precautions = fields.TextField(null=True, description="注意事项")
        
        class Meta:
            table = "drugs"
        
        def __repr__(self):
            return f"<Drug(name={self.name})>"
    ```

    **4. Rewrite backend/app/models/history.py:**
    ```python
    """ChatHistory model for conversation storage."""

    from tortoise import Model, fields

    class ChatHistory(Model):
        """Chat history model."""
        
        id = fields.IntField(pk=True, autoincrement=True)
        user_id = fields.IntField(null=False, index=True)
        session_id = fields.CharField(max_length=64, null=False, index=True, default="default")
        role = fields.CharField(max_length=20, null=False)  # "user" or "ai"
        content = fields.TextField(null=False)
        created_at = fields.DatetimeField(auto_now_add=True)
        
        # Foreign key to User
        user: fields.ForeignKeyRelation["User"] = fields.ForeignKeyField(
            "models.User",
            related_name="chat_histories",
            field_name="user_id"
        )
        
        class Meta:
            table = "chat_history"
        
        def __repr__(self):
            return f"<ChatHistory(id={self.id}, user_id={self.user_id}, role={self.role})>"
    ```

    **Critical mapping rules per RESEARCH.md:**
    - `Mapped[int]` → `fields.IntField(pk=True)`
    - `Mapped[str]` with `String(N)` → `fields.CharField(max_length=N)`
    - `Mapped[str]` with `Text` → `fields.TextField()`
    - `Mapped[bool]` → `fields.BooleanField()`
    - `Column(JSON)` → `fields.JSONField(default=[])`
    - `relationship()` → `fields.ReverseRelation[]` (reverse) or `fields.ForeignKeyField()` (forward)
    - `ForeignKey("users.id")` → `fields.ForeignKeyField("models.User", related_name="chat_histories")`
    - `__tablename__` → `class Meta: table = "table_name"`
  </action>
  <verify>
    <automated>cd backend && grep -E "from tortoise import Model|fields.IntField|fields.CharField|fields.ForeignKeyField" app/models/user.py app/models/drug.py app/models/history.py | wc -l | grep -q "10"</automated>
  </verify>
  <done>
    - User model uses Tortoise Model base class with fields.IntField, fields.CharField, fields.JSONField
    - User.constitutions has default=["未知"]
    - Drug model preserves all 7 fields (name, ingredients, character, specification, functions, adverse_reactions, precautions)
    - ChatHistory has fields.ForeignKeyField to models.User with related_name="chat_histories"
    - All models have class Meta with table = "existing_table_name" (no new tables created)
    - Mixins updated for Tortoise fields
  </done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Update lifespan to use Tortoise.init() and initialize Aerich</name>
  <files>backend/app/main.py, backend/migrations/, backend/app/db/session.py, backend/app/db/base.py</files>
  <read_first>
    - backend/app/main.py (current lifespan with SQLAlchemy)
    - backend/app/db/session.py (SQLAlchemy engine - to be deleted)
    - backend/app/db/base.py (SQLAlchemy Base - to be deleted)
    - backend/app/core/config.py (TORTOISE_ORM dict from Plan 01)
    - .planning/phases/01-foundation/01-RESEARCH.md (Pattern 2, 3: Tortoise init, Aerich setup)
    - .planning/phases/01-foundation/01-CONTEXT.md (D-04: use await Tortoise.init() directly)
    - .planning/STATE.md (risk: lifespan race condition - avoid register_tortoise)
  </read_first>
  <behavior>
    - Test 1: Lifespan contains `await Tortoise.init(config=TORTOISE_ORM)`
    - Test 2: Lifespan contains `await Tortoise.close_connections()` in shutdown
    - Test 3: No SQLAlchemy imports in main.py
    - Test 4: migrations/ directory exists after Aerich init
  </behavior>
  <action>
    **1. Update backend/app/main.py lifespan:**
    Replace SQLAlchemy initialization with Tortoise:

    ```python
    from contextlib import asynccontextmanager
    from fastapi import FastAPI
    from tortoise import Tortoise
    import logging
    
    from app.core.config import settings, TORTOISE_ORM
    from app.core.logging import setup_logging
    from app.routers import drugs, chat, graph, auth, user
    
    logger = logging.getLogger(__name__)
    
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Setup logging first
        setup_logging(settings.LOG_FORMAT)
        logger.info("系统启动", extra={"phase": "lifespan_start"})
        
        # Initialize Tortoise ORM directly (NOT register_tortoise - avoids race condition!)
        await Tortoise.init(config=TORTOISE_ORM)
        
        # Generate schemas only for missing tables (existing data preserved)
        await Tortoise.generate_schemas(safe=True)
        
        logger.info(
            "数据库初始化完成",
            extra={
                "db_url": settings.DATABASE_URL,
                "tables": ["users", "drugs", "chat_history"],
            }
        )
        
        yield
        
        # Cleanup: close connections
        await Tortoise.close_connections()
        logger.info("数据库连接关闭", extra={"phase": "lifespan_end"})
    
    app = FastAPI(
        title="本草·循证 API",
        description="TCM-GraphRAG-System Backend Interface",
        version="2.0.0",
        lifespan=lifespan
    )
    
    # Register routers (unchanged)
    app.include_router(auth.router, prefix="/api/auth", tags=["用户认证"])
    app.include_router(drugs.router, prefix="/api", tags=["中药查询"])
    app.include_router(chat.router, prefix="/api", tags=["AI 问答"])
    app.include_router(graph.router, prefix="/api", tags=["图谱可视化"])
    app.include_router(user.router, prefix="/api", tags=["用户管理"])
    ```

    **CRITICAL:** 
    - Remove all SQLAlchemy imports: `from sqlalchemy import text`, `from app.db.session import engine`
    - Remove `from app.db.base import Base`
    - Remove model imports that were for SQLAlchemy metadata: keep them only if routers need them
    - Use `await Tortoise.init(config=TORTOISE_ORM)` NOT `register_tortoise()` (STATE.md risk)

    **2. Delete SQLAlchemy infrastructure files:**
    - Delete backend/app/db/session.py (SQLAlchemy engine no longer needed)
    - Delete backend/app/db/base.py (declarative base no longer needed)
    - Keep backend/app/db/ directory for future Tortoise-related files if needed

    **3. Initialize Aerich for migrations:**
    ```bash
    cd backend
    # Initialize Aerich (uses TORTOISE_ORM from config.py)
    uv run aerich init --tortoise-orm app.core.config.TORTOISE_ORM
    
    # Generate initial migration from existing tables (no schema changes)
    uv run aerich init-db
    ```

    This creates:
    - backend/migrations/ directory
    - backend/migrations/models/0_init.sql (or similar)
    - pyproject.toml already has [tool.aerich] from Plan 01

    **4. Add /health endpoint for verification:**
    In main.py, add a simple health check:
    ```python
    from fastapi import Response
    
    @app.get("/health")
    async def health_check():
        """Health check endpoint to verify ORM initialization."""
        return Response(status_code=200, content="OK")
    ```
  </action>
  <verify>
    <automated>cd backend && grep -E "await Tortoise.init|await Tortoise.close_connections|TORTOISE_ORM" app/main.py | wc -l | grep -q "3"</automated>
  </verify>
  <done>
    - main.py uses Tortoise.init(config=TORTOISE_ORM) in lifespan
    - main.py uses Tortoise.close_connections() in shutdown
    - No SQLAlchemy imports in main.py
    - backend/app/db/session.py deleted
    - backend/app/db/base.py deleted
    - backend/migrations/ directory exists
    - /health endpoint returns 200
  </done>
</task>

<task type="auto" tdd="true">
  <name>Task 3: Update router database dependency injection</name>
  <files>backend/app/routers/*.py, backend/app/deps.py</files>
  <read_first>
    - backend/app/deps.py (current get_db dependency)
    - backend/app/routers/auth.py (uses get_db)
    - backend/app/routers/user.py (uses get_db)
    - backend/app/routers/chat.py (uses get_db)
    - backend/app/routers/drugs.py (uses get_db)
    - .planning/phases/01-foundation/01-RESEARCH.md (Pattern: Tortoise doesn't need explicit DI)
  </read_first>
  <behavior>
    - Test 1: grep finds NO Depends(get_db) in routers or deps.py
    - Test 2: deps.py uses await User.get_or_none() for user lookup
    - Test 3: router functions no longer have db: AsyncSession parameter
    - Test 4: all routers use direct Tortoise model methods (get, all, filter, save)
  </behavior>
  <action>
    **Note:** Tortoise ORM models can be used directly without dependency injection.
    The `get_db()` pattern from SQLAlchemy is not needed for Tortoise.

    **For each router file that currently uses `get_db`:**
    
    1. Remove the `get_db` import: `from app.db.session import get_db`
    2. Remove the `Depends(get_db)` from route parameters
    3. Replace database operations with direct Tortoise model calls:
    
    **Example transformation:**
    ```python
    # BEFORE (SQLAlchemy):
    from app.db.session import get_db
    from sqlalchemy.ext.asyncio import AsyncSession
    
    async def get_user(user_id: int, db: AsyncSession = Depends(get_db)):
        result = await db.execute(select(User).where(User.id == user_id))
        return result.scalars().first()
    
    # AFTER (Tortoise):
    async def get_user(user_id: int):
        return await User.get_or_none(id=user_id)
    ```

    **Tortoise query equivalents:**
    - `db.execute(select(User).where(User.id == 1))` → `await User.get(id=1)`
    - `db.execute(select(User))` → `await User.all()`
    - `db.execute(select(User).where(User.email == email))` → `await User.get_or_none(email=email)`
    - `db.add(user)` + `db.commit()` → `await user.save()`
    - `db.execute(delete(User).where(...))` → `await User.filter(...).delete()`

    **For deps.py specifically:**
    Remove the `get_db` function entirely. Keep other dependencies like `get_current_user`.
    Update `get_current_user` to use Tortoise queries:
    ```python
    from fastapi import Depends, HTTPException, status
    from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
    from jose import JWTError, jwt
    from app.core.config import settings
    from app.models.user import User
    
    security = HTTPBearer()
    
    async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
        token = credentials.credentials
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
            user_id: int = payload.get("sub")
            if user_id is None:
                raise HTTPException(status_code=401, detail="无效token")
        except JWTError:
            raise HTTPException(status_code=401, detail="token解析失败")
        
        user = await User.get_or_none(id=user_id)
        if user is None:
            raise HTTPException(status_code=401, detail="用户不存在")
        return user
    ```

    **Files to update:**
    - backend/app/deps.py
    - backend/app/routers/auth.py
    - backend/app/routers/user.py
    - backend/app/routers/chat.py
    - backend/app/routers/drugs.py
  </action>
  <verify>
    <automated>cd backend && grep -r "Depends(get_db)" app/routers/ app/deps.py 2>/dev/null | wc -l | grep -q "^0$"</automated>
  </verify>
  <done>
    - No `Depends(get_db)` in any router or deps.py
    - No `AsyncSession` imports in routers
    - All database operations use direct Tortoise model methods (get, all, filter, save)
    - deps.py get_current_user uses `await User.get_or_none(id=user_id)`
  </done>
</task>

</tasks>

<verification>
After all tasks complete:
1. Run `cd backend && uv run python -c "from app.models.user import User; from app.models.drug import Drug; from app.models.history import ChatHistory"` - must succeed
2. Run `grep "await Tortoise.init" backend/app/main.py` - must find it
3. Run `grep "Depends(get_db)" backend/app/routers/*.py backend/app/deps.py` - must find nothing
4. Run `ls backend/migrations/` - must exist
5. Start app: `cd backend && uv run uvicorn app.main:app --port 8000` - must start without errors
6. Health check: `curl http://localhost:8000/health` - must return 200
</verification>

<success_criteria>
- [ ] User, Drug, ChatHistory models use Tortoise Model base class
- [ ] All fields preserved from SQLAlchemy versions (no data loss)
- [ ] ChatHistory has ForeignKeyField to User with related_name
- [ ] main.py lifespan uses await Tortoise.init(config=TORTOISE_ORM)
- [ ] No SQLAlchemy imports in main.py
- [ ] backend/app/db/session.py and base.py deleted
- [ ] backend/migrations/ directory created by Aerich
- [ ] No Depends(get_db) in routers or deps.py
- [ ] /health endpoint returns 200
</success_criteria>

<output>
After completion, create `.planning/phases/01-foundation/01-03-SUMMARY.md`
</output>