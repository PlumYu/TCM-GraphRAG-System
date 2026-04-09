# Phase 11: RBAC 角色权限体系 - Research

**Researched:** 2026-04-09
**Domain:** FastAPI RBAC + Tortoise ORM + Vue 3 前端角色感知
**Confidence:** HIGH

## Summary

Phase 11 是 v3.0 的第一个阶段，核心任务是在已有的 User 模型上新增 `role` 字段，将角色声明嵌入 JWT，建立基于层级包含的权限矩阵，并在前端实现角色感知的菜单过滤和路由守卫。

所有关键决策已锁定（D-01 到 D-11），无需架构层面的选型探索。代码改动集中在 6 个后端文件（`user.py`、`security.py`、`deps.py`、`auth.py`、`admin.py`、`documents.py`）和 3 个前端文件（`authStore.ts`、`router/index.js`、`MainLayout.vue`），加上一个 Aerich 迁移。现有代码模式（`get_superuser` 依赖链、`(str, Enum)` 枚举、localStorage 持久化）可直接复用或扩展。

**Primary recommendation:** 用 `require_role()` 工厂函数替代 `get_superuser`，基于数字层级比较（patient=0, student=1, doctor=2, admin=3）实现层级包含权限检查。角色枚举使用 `(str, Enum)` 配合 Tortoise `CharEnumField`。

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** User 模型新增 `role` CharField，枚举四值：`admin` / `doctor` / `student` / `patient`，默认 `patient`
- **D-02:** JWT payload 嵌入 `role` claim，`create_access_token` 增加 role 参数。每次请求从 token 解析角色，不再查 DB 获取角色
- **D-03:** 平滑迁移 -- Aerich 加 role 字段默认 patient，data migration 将 `is_superuser=True` 的用户设为 admin。保留 `is_superuser` 字段但不再用于业务逻辑
- **D-04:** 权限粒度为路由模块级（每个 router 整体分配角色要求）
- **D-05:** 四角色层级包含关系：`admin > doctor > student > patient`。高角色自动获得低角色的所有权限
- **D-06:** 权限分配：patient (chat/drugs/graph/user/memories/multimodal), student (同 patient), doctor (+documents), admin (+admin)
- **D-07:** 旧 JWT（无 role claim）静默降级为 patient 角色，24h TTL 自然过期后新 token 含 role。不强制重新登录
- **D-08:** 旧 JWT 用户首次访问时，deps.py 从 DB 查 role 字段（迁移后默认 patient），前端通过 /user/profile 获取角色信息，透明处理
- **D-09:** 登录响应返回 role 字段，authStore 存储 role 到 localStorage，提供 `userRole` getter
- **D-10:** MainLayout 侧边栏菜单根据角色层级动态显示/隐藏菜单项（v-if 判断角色层级）
- **D-11:** 路由 meta 加 `requiredRole` 字段，`router.beforeEach` 守卫检查用户角色是否满足层级要求。无权限时重定向首页

### Claude's Discretion
- 权限检查依赖函数的具体实现方式（装饰器 vs 依赖注入工厂函数）
- 角色枚举值的 Python 实现形式（StrEnum vs 字符串常量）
- 前端角色层级比较函数的具体实现

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| AUTH-01 | 用户注册默认为患者角色，支持管理员/医师/学生/患者四种角色 | UserRole 枚举 + CharEnumField(default=PATIENT) + 注册端点无 role 参数（始终 patient） |
| AUTH-02 | 不同角色有不同的功能访问权限（权限矩阵） | require_role() 工厂函数 + 路由级 Depends 注入 + 层级数字比较 |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- **技术栈**: Python 3.11+ / FastAPI / Tortoise ORM / Vue 3 -- 不引入新框架
- **依赖管理**: `uv` + `pyproject.toml`
- **格式化**: `ruff format`; Lint: `ruff check`
- **类型系统**: 严格类型，禁止 `Any`，函数参数和返回值必须标注
- **测试**: pytest，每个阶段必须有对应测试
- **错误处理**: 显式抛出具体类型错误，不静默忽略
- **代码风格**: `(str, Enum)` 模式用于枚举（已有先例：SSEEventType, ModelTier）
- **Git**: 原子提交，不自动 push
- **安全红线**: 不硬编码密钥、不删除 migration 文件

## Standard Stack

### Core

此阶段不引入新依赖，完全基于现有技术栈。

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| FastAPI | >= 0.119.0 | Web 框架 + Depends 依赖注入 | 已有，权限检查通过 Depends 工厂注入 |
| Tortoise ORM | >= 0.25.4 | User 模型 + CharEnumField | 已有，原生支持枚举字段 |
| PyJWT (jwt) | 已安装 | JWT 生成/解析 + role claim | 已有，扩展 payload 即可 |
| Aerich | >= 0.9.2 | 数据库迁移 | 已有，生成 ALTER TABLE 迁移 |
| Vue 3 | 3.5.24 | 前端框架 | 已有 |
| Vue Router | 4.6.4 | 路由 + meta + beforeEach 守卫 | 已有 |
| Pinia | 3.0.4 | authStore 状态管理 | 已有 |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `CharEnumField` | `CharField` + 手动验证 | CharEnumField 提供 ORM 层自动验证，减少手动校验代码 |
| 工厂函数 `require_role()` | 类 `RoleChecker.__call__` | 项目已有函数式依赖模式（`get_superuser`），工厂函数更一致 |
| `(str, Enum)` | `StrEnum` (Python 3.11+) | 项目已有 `(str, Enum)` 先例（SSEEventType, ModelTier），保持一致 |

## Architecture Patterns

### 角色枚举 + 层级数值

```python
# Source: 项目约定 (str, Enum) + CONTEXT.md D-05 层级设计
from enum import Enum

class UserRole(str, Enum):
    """用户角色枚举，数值越大权限越高。"""
    PATIENT = "patient"
    STUDENT = "student"
    DOCTOR = "doctor"
    ADMIN = "admin"

# 层级映射：用于权限比较
ROLE_HIERARCHY: dict[UserRole, int] = {
    UserRole.PATIENT: 0,
    UserRole.STUDENT: 1,
    UserRole.DOCTOR: 2,
    UserRole.ADMIN: 3,
}
```

**Position:** 角色枚举定义在 `backend/app/models/user.py` 中（与 User 模型同文件），因为枚举与模型强关联。`ROLE_HIERARCHY` 同模块导出，供 `deps.py` 和前端共用逻辑。

### require_role() 工厂函数

```python
# Source: FastAPI Depends factory pattern + 现有 get_superuser 模式
from fastapi import Depends, HTTPException, status
from app.models.user import User, UserRole, ROLE_HIERARCHY

def require_role(minimum_role: UserRole):
    """工厂函数：返回检查用户角色层级的 FastAPI 依赖。"""
    async def _check_role(
        user: User = Depends(get_current_user),
    ) -> User:
        user_level = ROLE_HIERARCHY.get(user.role, 0)
        required_level = ROLE_HIERARCHY[minimum_role]
        if user_level < required_level:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires {minimum_role.value} role or higher",
            )
        return user
    return _check_role
```

**Usage in routers:**
```python
# admin.py -- 替换 get_superuser
@router.post("/drugs", dependencies=[Depends(require_role(UserRole.ADMIN))])

# documents.py -- 新增守卫
@router.post("/upload", dependencies=[Depends(require_role(UserRole.DOCTOR))])
```

**Backward compat:** `get_superuser` 保留但标记 deprecated，内部改为调用 `require_role(UserRole.ADMIN)` 返回的依赖，或直接移除并替换所有调用点。鉴于 admin.py 是唯一使用者，直接替换更干净。

### JWT 扩展

```python
# security.py -- create_access_token 扩展
def create_access_token(
    subject: str,
    role: str = "patient",
    expires_delta: timedelta | None = None,
) -> str:
    expire = datetime.now(_UTC) + (
        expires_delta or timedelta(hours=settings.ACCESS_TOKEN_EXPIRE_HOURS)
    )
    to_encode = {"exp": expire, "sub": str(subject), "role": role}
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)
```

### 旧 JWT 兼容（D-07/D-08）

```python
# deps.py -- get_current_user 扩展
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> User:
    # ... existing token decode ...
    role_claim: str | None = payload.get("role")

    user = await User.get_or_none(username=username)
    if user is None:
        raise credentials_exception

    # D-07: 旧 JWT 无 role claim 时，从 DB 获取角色（迁移后默认 patient）
    if role_claim is None:
        user._role_from_token = user.role  # 从 DB 取
    else:
        user._role_from_token = role_claim  # 从 token 取（不查 DB）

    return user
```

**注意:** 上述 `_role_from_token` 方案有一个权衡。D-02 说"每次请求从 token 解析角色，不再查 DB"，但 `get_current_user` 已经在查 DB（`User.get_or_none`）。因此更简洁的方案是：直接用 `user.role`（DB 字段），无需额外属性。token 中的 role claim 仅作为优化缓存使用，旧 token 降级时直接读 DB 的 role 字段即可。

**推荐实现:** 不引入 `_role_from_token` 属性。`user.role` 就是权威来源。token 中的 `role` claim 只用于将来可能的"纯 token 鉴权"优化（本期不做）。

### 前端角色层级比较

```typescript
// authStore.ts 或 utils/role.ts
const ROLE_LEVELS: Record<string, number> = {
  patient: 0,
  student: 1,
  doctor: 2,
  admin: 3,
}

function hasRole(userRole: string, requiredRole: string): boolean {
  return (ROLE_LEVELS[userRole] ?? 0) >= (ROLE_LEVELS[requiredRole] ?? 0)
}
```

### 前端路由 meta + 守卫

```javascript
// router/index.js
const routes = [
  // ...
  {
    path: "/",
    component: MainLayout,
    redirect: "/home",
    children: [
      { path: "home", component: Home },
      { path: "chat", component: Chat },
      // ...
      { path: "documents", component: Documents, meta: { requiredRole: "doctor" } },
      { path: "admin", component: Admin, meta: { requiredRole: "admin" } },
    ],
  },
]

router.beforeEach((to, from, next) => {
  const token = localStorage.getItem("token")
  if (to.path === "/login" || to.path === "/register") return next()
  if (!token) return next("/login")

  const requiredRole = to.meta?.requiredRole
  if (requiredRole) {
    const userRole = localStorage.getItem("role") || "patient"
    if (!hasRole(userRole, requiredRole)) return next("/home")
  }
  next()
})
```

### MainLayout 侧边栏菜单过滤

```vue
<!-- MainLayout.vue -- 菜单项用 v-if + hasRole 过滤 -->
<router-link v-if="hasRole(userRole, 'doctor')" to="/documents" ...>
  文档管理
</router-link>
<router-link v-if="hasRole(userRole, 'admin')" to="/admin" ...>
  管理后台
</router-link>
```

### Anti-Patterns to Avoid

- **在每个路由函数内部手动检查角色:** 使用 Depends 注入将权限检查从业务逻辑中解耦，不在函数体内写 `if user.role != "admin"` 判断。
- **前端 localStorage 作为权限真正依据:** 前端角色仅控制 UI 展示，后端 Depends 是权限守门人。任何人可以篡改 localStorage。
- **在 JWT 中存储完整权限列表:** 只存 role 字符串，权限矩阵在后端代码中定义。避免 token 膨胀和同步问题。

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| 枚举字段验证 | CharField + 手动 if/match 校验 | Tortoise `CharEnumField` | ORM 层自动拒绝非法值，减少一整层验证代码 |
| 依赖注入权限检查 | 装饰器 + 手动 request 解析 | FastAPI `Depends(require_role(...))` | FastAPI 原生 DI 链，自动处理依赖解析、错误响应、OpenAPI 文档生成 |
| 前端路由守卫 | 每个组件 onMounted 里检查 | Vue Router `beforeEach` + `meta.requiredRole` | 集中式守卫，一处定义一处维护 |

## Common Pitfalls

### Pitfall 1: Aerich 迁移中 CharEnumField 的 max_length
**What goes wrong:** `CharEnumField` 不显式设置 `max_length` 时，Aerich 可能生成不确定的列宽度。
**Why it happens:** Tortoise 会根据枚举值自动推算 max_length，但 Aerich 的 diff 机制可能不稳定。
**How to avoid:** 显式声明 `max_length=10`（"patient" 最长 7 字符，留余量）。
**Warning signs:** `aerich migrate` 生成的 SQL 中列宽度不符预期。

### Pitfall 2: 旧 JWT 解析时 role 为 None 导致 require_role 崩溃
**What goes wrong:** 旧 token 无 role claim，`payload.get("role")` 返回 None，传入层级比较报错。
**Why it happens:** D-07 要求静默降级，但代码路径未覆盖 None 情况。
**How to avoid:** `get_current_user` 中对 `role_claim is None` 做显式处理，降级为 `UserRole.PATIENT`。在 `ROLE_HIERARCHY.get()` 中提供默认值 0。
**Warning signs:** 旧用户登录后 403 或 500 错误。

### Pitfall 3: 前端 localStorage 中 role 未清理导致权限残留
**What goes wrong:** 用户 A 登出后用户 B 登录，如果登录响应处理不当，可能残留 A 的 role。
**Why it happens:** `logout()` 函数未清除 `role` key，或 `login()` 未覆盖写入 role。
**How to avoid:** `logout()` 中增加 `localStorage.removeItem('role')`；`login()` 中从响应取 role 并写入 localStorage。
**Warning signs:** 低权限用户看到高权限菜单项。

### Pitfall 4: documents.py 现有端点用 get_current_user，加 require_role 后破坏非 doctor 用户
**What goes wrong:** documents.py 当前所有端点使用 `get_current_user`（任何登录用户可访问）。加 `require_role(DOCTOR)` 后 patient/student 无法上传文档。
**Why it happens:** D-06 明确 documents 只给 doctor+，但可能有现有 patient 用户已上传文档的场景。
**How to avoid:** 按 D-06 权限矩阵整体给 documents router 加 doctor 守卫。现有数据不受影响（已上传的文档仍在 DB 中），只是 patient 不能再新增/查看。
**Warning signs:** 用户投诉文档管理页面消失或 403。

### Pitfall 5: data migration 中 is_superuser 到 admin 映射遗漏
**What goes wrong:** Aerich `aerich migrate` 只生成 schema 迁移（ADD COLUMN），不执行 data migration。
**Why it happens:** D-03 要求将 `is_superuser=True` 的用户设为 admin，这需要额外的 `UPDATE` SQL。
**How to avoid:** 在 Aerich 迁移文件的 `upgrade()` 函数中手动追加 `UPDATE users SET role='admin' WHERE is_superuser=1;`。或者写独立的 data migration 脚本。
**Warning signs:** 现有管理员登录后变成 patient 角色。

### Pitfall 6: Token 响应 schema 变更可能破坏前端解析
**What goes wrong:** 登录响应的 `Token` schema 新增 `role` 字段，旧版前端代码可能不识别。
**Why it happens:** 前端直接解构 `res.access_token` 和 `res.username`，新增字段不会破坏，但也不会自动使用。
**How to avoid:** 前端 Login.vue 和 Register.vue 的登录回调中增加 `localStorage.setItem("role", res.role)`。

## Code Examples

### 1. User 模型扩展 (backend/app/models/user.py)

```python
# 角色枚举 -- 遵循项目已有 (str, Enum) 模式
from enum import Enum
from tortoise import Model, fields
from app.models.mixins import SoftDeleteMixin, TimestampMixin


class UserRole(str, Enum):
    """用户角色枚举。层级: patient < student < doctor < admin。"""
    PATIENT = "patient"
    STUDENT = "student"
    DOCTOR = "doctor"
    ADMIN = "admin"


# 角色层级映射，用于权限比较
ROLE_HIERARCHY: dict[UserRole, int] = {
    UserRole.PATIENT: 0,
    UserRole.STUDENT: 1,
    UserRole.DOCTOR: 2,
    UserRole.ADMIN: 3,
}


class User(Model, TimestampMixin, SoftDeleteMixin):
    """用户模型。"""
    id = fields.IntField(primary_key=True, autoincrement=True)
    username = fields.CharField(max_length=50, unique=True, db_index=True)
    email = fields.CharField(max_length=100, unique=True, db_index=True)
    hashed_password = fields.CharField(max_length=255)
    is_active = fields.BooleanField(default=True)
    is_superuser = fields.BooleanField(default=False)  # D-03: 保留但不再用于业务逻辑
    gender = fields.CharField(max_length=10, null=False)
    constitutions = fields.JSONField(default=["未知"], null=True)
    # D-01: 角色字段
    role = fields.CharEnumField(UserRole, default=UserRole.PATIENT, max_length=10)

    class Meta:
        table = "users"
```

### 2. require_role 工厂函数 (backend/app/deps.py)

```python
def require_role(minimum_role: UserRole):
    """返回检查用户角色是否达到最低要求的 FastAPI 依赖。"""
    async def _role_dependency(
        user: User = Depends(get_current_user),
    ) -> User:
        user_level = ROLE_HIERARCHY.get(user.role, 0)
        required_level = ROLE_HIERARCHY[minimum_role]
        if user_level < required_level:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires {minimum_role.value} role or higher",
            )
        return user
    return _role_dependency
```

### 3. 登录响应扩展 (backend/app/routers/auth.py)

```python
class Token(BaseModel):
    """Token 响应数据。"""
    access_token: str
    token_type: str
    username: str
    role: str  # D-09: 新增

# 登录端点
@router.post("/login", response_model=Token)
async def login(user_data: UserLogin):
    user = await User.get_or_none(username=user_data.username)
    if not user or not verify_password(user_data.password, user.hashed_password):
        raise HTTPException(...)
    access_token = create_access_token(subject=user.username, role=user.role.value)
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "username": user.username,
        "role": user.role.value,  # D-09
    }
```

### 4. Aerich 迁移 SQL 预期

```sql
-- Schema migration (auto-generated by aerich)
ALTER TABLE `users` ADD COLUMN `role` VARCHAR(10) NOT NULL DEFAULT 'patient';

-- Data migration (手动追加到 upgrade 函数)
UPDATE `users` SET `role` = 'admin' WHERE `is_superuser` = 1;
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `is_superuser` bool 字段 | `role` CharEnumField | Phase 11 | 从二值权限升级为四级角色体系 |
| `get_superuser` 依赖 | `require_role(UserRole.X)` 工厂 | Phase 11 | 参数化权限检查，一个函数覆盖所有角色需求 |
| 前端 `isSuperuser` API 检查 | `userRole` + `hasRole()` 层级比较 | Phase 11 | 统一前端权限判断逻辑 |

**Deprecated/outdated after Phase 11:**
- `deps.py::get_superuser` -- 替换为 `require_role(UserRole.ADMIN)`
- `MainLayout.vue::isSuperuser` -- 替换为 `hasRole(userRole, 'admin')`
- `/user/profile` 返回的 `is_superuser` -- 保留但新增 `role` 字段

## Open Questions

1. **documents router 粒度：整个 router 还是个别端点？**
   - What we know: D-04 说权限粒度为"路由模块级"，D-06 说 doctor 有 documents 权限
   - What's unclear: 是给整个 `/api/documents` prefix 加守卫（`include_router(..., dependencies=[Depends(require_role(DOCTOR))])`），还是每个端点单独加？
   - Recommendation: 用 `include_router` 的 `dependencies` 参数一次性给整个 router 加守卫，最符合 D-04 "路由模块级" 的定义。在 `main.py` 中修改 `app.include_router(documents.router, prefix="/api/documents", dependencies=[Depends(require_role(UserRole.DOCTOR))])`.

2. **user.role 类型：CharEnumField 返回的是 UserRole 枚举实例还是字符串？**
   - What we know: Tortoise `CharEnumField` 在 Python 侧返回枚举实例，DB 存字符串
   - What's unclear: JWT payload 需要字符串，需要显式调用 `.value`
   - Recommendation: JWT 生成时用 `user.role.value`（str），解析时 `UserRole(payload["role"])` 转回枚举。对旧 JWT 做 try/except 保护。

## Environment Availability

此阶段无外部依赖变更，所有工具和服务均已存在于项目中。

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Aerich | 数据库迁移 | Pending verify | >= 0.9.2 (in dev deps) | 手写 SQL 迁移脚本 |
| MySQL | 用户表 ALTER | Assumed (docker-compose) | -- | -- |

**Missing dependencies:** None -- 此阶段纯代码修改 + 迁移，无新依赖。

## Sources

### Primary (HIGH confidence)
- **项目源码** -- 直接读取了所有 canonical reference 文件（security.py, deps.py, user.py, auth.py, admin.py, documents.py, main.py, authStore.ts, router/index.js, MainLayout.vue, conftest.py, test_admin_router.py, migration init 文件）
- **CONTEXT.md** -- 11 条锁定决策 (D-01 ~ D-11) 直接来自用户讨论
- **Tortoise ORM docs** -- CharEnumField 支持 (str, Enum) 枚举，自动验证，需显式 max_length

### Secondary (MEDIUM confidence)
- [FastAPI RBAC dependency factory pattern](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFlxJ-z5dbScUkR-21dX86dKjQNW3Zk_0k6-UTJfA_o0GbnWYiag2yrxSKpvmc3JQGKwZUe53D0-h9h7oe37xs8XrQuRN5KEIXPupJDqnC2zVyAW-2MzvUZTOyVlxlqYgPKORI8dtkENaW0oLvOjoVZbQ-A4uz6ZCyBMCu191fq8HOyMKNiKO9P) -- WebSearch 确认闭包工厂模式是 FastAPI RBAC 标准做法
- [Tortoise ORM CharEnumField](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGXEJKBnaZEXzOfN5mE7QCHJNhrFXvaeKtnQKiQyBH7ZhwvdCSABnto3_NdTfyzRDRVG8QYz00xvco4giTrKfkGq8p9iRIzw_D4C49inSLNgcrvIM9fMyRBDZKS4x0=) -- 确认 CharEnumField 是 Tortoise 推荐的枚举字段方案

### Tertiary (LOW confidence)
- Aerich + CharEnumField max_length 交互 -- 基于 WebSearch 多源交叉验证，建议显式设置 max_length 避免迁移不确定性

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- 无新依赖，所有组件已在项目中使用
- Architecture: HIGH -- 所有决策已锁定，代码模式有清晰先例（get_superuser -> require_role 扩展）
- Pitfalls: HIGH -- 基于源码审查识别了 6 个具体风险点，每个都有对应防护措施

**Research date:** 2026-04-09
**Valid until:** 2026-05-09 (stable domain, no fast-moving dependencies)
