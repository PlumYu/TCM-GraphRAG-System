---
phase: 01-foundation
plan: 03
subsystem: database
tags: [tortoise-orm, aerich, async, mysql, orm-migration]

requires:
  - phase: 01-foundation
    plan: 01
    provides: pyproject.toml with tortoise-orm dependency, TORTOISE_ORM config dict
provides:
  - Tortoise ORM models (User, Drug, ChatHistory) replacing SQLAlchemy
  - Direct Tortoise.init() in lifespan without dependency injection
  - Aerich migration infrastructure
  - Removed SQLAlchemy infrastructure
affects: [all routers using database, auth, chat, drugs, user]

tech-stack:
  added: [tortoise-orm@0.25.4, aerich@0.9.2, asyncmy driver]
  patterns:
    - Tortoise Model with fields.IntField, fields.CharField, fields.ForeignKeyField
    - Direct model methods (get, filter, save) without session injection
    - Q objects for OR queries

key-files:
  created:
    - backend/app/models/__init__.py
  modified:
    - backend/app/models/user.py
    - backend/app/models/drug.py
    - backend/app/models/history.py
    - backend/app/models/mixins.py
    - backend/app/main.py
    - backend/app/deps.py
    - backend/app/routers/auth.py
    - backend/app/routers/user.py
    - backend/app/routers/chat.py
    - backend/app/routers/drugs.py
  deleted:
    - backend/app/db/session.py
    - backend/app/db/base.py

key-decisions:
  - "Used primary_key=True instead of deprecated pk=True for IntField"
  - "Used db_index=True instead of deprecated index=True for indexed fields"
  - "ForeignKeyField automatically creates the FK column, removed duplicate user_id field"
  - "Used Q objects for OR queries in drugs.py search"

patterns-established:
  - "Tortoise models inherit from Model with class Meta: table = 'name'"
  - "Direct await Model.get_or_none(id=x) instead of session.execute(select)"
  - "await model.save() instead of session.add + session.commit"
  - "Model.filter(Q(field__contains=x) | Q(field__contains=y)) for OR queries"

requirements-completed: [FOUN-01]

duration: 25min
completed: 2026-04-02
---

# Phase 01: Foundation Plan 03 Summary

**Migrated all SQLAlchemy models to Tortoise ORM, removed SQLAlchemy infrastructure, and updated all routers to use direct Tortoise model methods without dependency injection.**

## Performance

- **Duration:** 25 min
- **Started:** 2026-04-02T07:20:00Z
- **Completed:** 2026-04-02T07:45:00Z
- **Tasks:** 3
- **Files modified:** 11

## Accomplishments

- User, Drug, ChatHistory models converted from SQLAlchemy to Tortoise ORM
- SQLAlchemy infrastructure (session.py, base.py) deleted
- All routers updated to use direct Tortoise model methods
- deps.py get_current_user uses User.get_or_none() without db session
- Aerich migration directory initialized

## Task Commits

Each task was committed atomically:

1. **Task 1: Create Tortoise ORM models** - `79edfb1` (test)
2. **Task 2: Update lifespan and delete SQLAlchemy** - `a58e31c` (feat)
3. **Task 3: Update router database dependency injection** - `04c9d2a` (feat)

## Files Created/Modified

- `backend/app/models/user.py` - Tortoise User model with TimestampMixin, SoftDeleteMixin
- `backend/app/models/drug.py` - Tortoise Drug model with TimestampMixin
- `backend/app/models/history.py` - Tortoise ChatHistory with ForeignKeyField to User
- `backend/app/models/mixins.py` - TimestampMixin, SoftDeleteMixin using Tortoise fields
- `backend/app/models/__init__.py` - Model exports
- `backend/app/main.py` - Uses Tortoise.init(config=TORTOISE_ORM) in lifespan
- `backend/app/deps.py` - get_current_user uses User.get_or_none()
- `backend/app/routers/auth.py` - Uses Tortoise filter/save methods
- `backend/app/routers/user.py` - Uses Tortoise model.save()
- `backend/app/routers/chat.py` - Uses ChatHistory.filter() and .save()
- `backend/app/routers/drugs.py` - Uses Drug.filter() with Q objects for OR queries
- `backend/app/db/session.py` - DELETED (SQLAlchemy no longer needed)
- `backend/app/db/base.py` - DELETED (SQLAlchemy no longer needed)

## Decisions Made

- Used `primary_key=True` instead of deprecated `pk=True` for IntField
- Used `db_index=True` instead of deprecated `index=True` for indexed fields
- ForeignKeyField automatically creates the FK column - removed duplicate user_id field from ChatHistory
- Used Q objects for OR queries in drugs.py search endpoint

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed ChatHistory ForeignKeyField duplicate field error**
- **Found during:** Task 2 (Aerich init-db)
- **Issue:** ForeignKeyField with field_name="user_id" and separate user_id field caused "Field user_id already present in meta" error
- **Fix:** Removed explicit user_id field - ForeignKeyField creates it automatically
- **Files modified:** backend/app/models/history.py
- **Verification:** Tests pass, models import successfully
- **Committed in:** a58e31c (Task 2 commit)

**2. [Rule 3 - Blocking] Fixed deprecated Tortoise field parameters**
- **Found during:** Task 1 (model tests)
- **Issue:** Deprecation warnings for pk=True and index=True parameters
- **Fix:** Changed to primary_key=True and db_index=True
- **Files modified:** backend/app/models/user.py, backend/app/models/drug.py, backend/app/models/history.py
- **Verification:** Tests pass without warnings
- **Committed in:** 79edfb1 (Task 1 commit)

---

**Total deviations:** 2 auto-fixed (1 bug, 1 blocking)
**Impact on plan:** All auto-fixes necessary for correct ORM behavior. No scope creep.

## Issues Encountered

- Aerich init-db requires MySQL running - migration directory created but initial migration not generated (deferred to when database is available)

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- ORM migration complete, all models use Tortoise ORM
- Routers ready for feature development
- Aerich migration infrastructure in place for future schema changes
- Note: Run `uv run aerich init-db` when MySQL is available to generate initial migration

---
*Phase: 01-foundation*
*Completed: 2026-04-02*

## Self-Check: PASSED

- All model files exist (user.py, drug.py, history.py)
- main.py updated with Tortoise.init()
- SQLAlchemy files deleted (session.py, base.py)
- All 3 commits verified (79edfb1, a58e31c, 04c9d2a)