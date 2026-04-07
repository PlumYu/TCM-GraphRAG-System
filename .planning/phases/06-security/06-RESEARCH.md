# Phase 6: 安全加固与依赖升级 - Research

**Researched:** 2026-04-07
**Domain:** Security hardening + dependency upgrade (FastAPI CORS, Pydantic validation, PyJWT, Docker MySQL 8.4)
**Confidence:** HIGH

## Summary

Phase 6 涵盖 6 个独立、低耦合的安全修复和依赖升级任务。每个任务的修改范围都很小（1-3 个文件），技术风险主要集中在两个点：(1) JWT 库替换（python-jose -> PyJWT）需要同步修改两个文件的 import 和异常处理，以及更新现有测试；(2) MySQL 5.7 -> 8.4 升级时，CONTEXT.md 中 D-13 提到的 `--default-authentication-plugin` 参数在 MySQL 8.4 中已被移除，必须改用 `--mysql-native-password=ON`。

其余任务（CORS 白名单、密码长度校验、端口绑定、硬编码密码移除）都是直接的配置或校验修改，无 API 兼容性风险。已验证 PyJWT 2.10.1 本地已安装，与 python-jose 3.5.0 生成的 JWT token 完全兼容（cross-decode 测试通过），不影响现有用户的 token。

**Primary recommendation:** 按独立性分组执行：先做无依赖的配置修改（CORS、端口绑定、密码移除），再做需要代码+依赖联动的 JWT 迁移和密码校验，最后做 MySQL 升级。

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** `CORS_ORIGINS` 环境变量使用逗号分隔字符串格式（如 `CORS_ORIGINS=http://localhost:5173,http://localhost:3000`），config.py 中解析为 list。
- **D-02:** 未配置 `CORS_ORIGINS` 时默认值为 `http://localhost:5173`（开发开箱即用）。
- **D-03:** 保留 `allow_credentials=True`（当前 JWT 走 Authorization header，无实际影响但保留兼容性）。
- **D-04:** 仅校验最小长度 8 位，不加复杂度规则（大小写/数字/特殊字符）。后端使用 Pydantic `Field(min_length=8)`。
- **D-05:** 前后端都加校验 -- 后端 422 返回明确错误信息，前端注册页实时提示密码太短。
- **D-06:** docker-compose.yml 所有数据库端口从 `PORT:PORT` 改为 `127.0.0.1:PORT:PORT`，外部网络无法直连。
- **D-07:** `python-jose` 替换为 `PyJWT`：修改 `security.py`（encode/decode）和 `deps.py`（decode + JWTError）。保持 HS256 算法不变。
- **D-08:** 同时将 token 过期时间从硬编码 24h 改为可配置的 `ACCESS_TOKEN_EXPIRE_HOURS` 环境变量（默认 24）。
- **D-09:** `python-jose[cryptography]` 从 pyproject.toml 移除，替换为 `PyJWT`。
- **D-10:** `config.py` 中 `NEO4J_PASSWORD` 移除默认值 `"tcm_password_123"`，改为必填字段。缺失时 pydantic-settings 抛 `ValidationError`。
- **D-11:** docker-compose.yml 中的密码保持不变（示例文件，不是生产配置）。
- **D-12:** docker-compose.yml 中 `image: mysql:5.7` 改为 `image: mysql:8.4`。
- **D-13:** 加 `--default-authentication-plugin=mysql_native_password` 到 MySQL command -- **研究发现此参数在 MySQL 8.4 中已被移除，必须替换为 `--mysql-native-password=ON`**。
- **D-14:** 不写数据迁移文档，开发环境数据可通过 `init_db_data.py` 脚本重建。

### Claude's Discretion
- CORS 解析的具体实现方式（Settings 类中 validator 还是 property）
- 前端密码校验的 UI 交互细节（内联提示 vs Element Plus 表单规则）
- PyJWT encode/decode API 适配的具体代码写法
- pyproject.toml 中 PyJWT 的版本约束选择

### Deferred Ideas (OUT OF SCOPE)
- **Refresh Token 机制** -- 用户提出但属于新认证能力，需要新端点、token 存储策略（Redis/DB）、前端刷新逻辑，建议独立 phase 实现
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| SEC-01 | CORS `allow_origins` 从 `*` 改为环境变量配置的白名单 | config.py 加 `CORS_ORIGINS` 字段 + property 解析，main.py 引用解析后的 list。已验证 pydantic-settings 读取逗号分隔字符串并通过 property 拆分为 list 的方案可行 |
| SEC-02 | 注册接口添加密码强度校验（最少 8 位） | 后端 `UserCreate.password` 加 `Field(min_length=8)`，Pydantic 自动返回 422 + 详细错误。前端 Register.vue `form.password.length < 6` 改为 `< 8` |
| SEC-03 | Docker Compose 数据库端口绑定 `127.0.0.1` | docker-compose.yml 4 个 ports 条目加 `127.0.0.1:` 前缀，纯 YAML 修改 |
| SEC-04 | `python-jose` 替换为 `PyJWT` | 两个文件：`security.py`（`from jose import jwt` -> `import jwt`），`deps.py`（`from jose import JWTError, jwt` -> `import jwt` + `from jwt import InvalidTokenError`）。API 签名完全兼容，异常类需更换（`JWTError` -> `InvalidTokenError`） |
| SEC-05 | 移除 config.py 中硬编码默认密码 | `NEO4J_PASSWORD: str = "tcm_password_123"` 改为 `NEO4J_PASSWORD: str`（无默认值）。已验证 .env 文件中已有 `NEO4J_PASSWORD` 配置 |
| DEP-01 | Docker Compose MySQL 从 5.7 升级到 8.4 | `image: mysql:5.7` -> `image: mysql:8.4`，command 加 `--mysql-native-password=ON`。**注意：D-13 中的 `--default-authentication-plugin` 在 8.4 中已被移除** |
</phase_requirements>

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| PyJWT | >=2.9.0 (latest: 2.12.1, installed: 2.10.1) | JWT encode/decode | 替换已不维护的 python-jose；FastAPI 官方教程在 2024+ 推荐 PyJWT |
| pydantic | >=2.0.0 (already in project) | Field(min_length=8) 密码校验 | 项目已用 Pydantic v2，`Field` 约束直接提供 422 响应 |
| pydantic-settings | >=2.0.0 (already in project) | CORS_ORIGINS 环境变量读取 | 项目已用，新字段只需声明 |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| PyJWT | joserfc | joserfc 是更现代的 JOSE 实现，但 PyJWT 生态更大、FastAPI 社区更熟悉，且 CONTEXT.md 已锁定 PyJWT |
| Pydantic Field(min_length) | 手动 if/raise | 不需要 -- Pydantic 内置验证自动返回标准 422 格式 |

## Architecture Patterns

### Pattern 1: CORS 白名单（config.py property 模式）

**What:** 在 Settings 类中用 `str` 字段存储逗号分隔值，通过 `@property` 解析为 `list[str]`。
**When to use:** 环境变量天然是字符串，需要解析为列表时。
**Why property over validator:** 项目 Settings 类已有 `DATABASE_URL` 和 `LLM_API_KEY_RESOLVED` 两个 property 先例。保持一致性优于引入 `@field_validator`。

```python
# config.py
class Settings(BaseSettings):
    CORS_ORIGINS: str = "http://localhost:5173"  # D-02: 开发默认值
    
    @property
    def cors_origins_list(self) -> list[str]:
        """解析 CORS_ORIGINS 为列表。"""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

# main.py
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,  # 替换 ["*"]
    allow_credentials=True,  # D-03
    allow_methods=["*"],
    allow_headers=["*"],
)
```

**Verified:** 已用实际代码测试，逗号分隔字符串正确解析为列表，包括带空格的情况。

### Pattern 2: JWT 库替换（python-jose -> PyJWT）

**What:** 修改 import 路径和异常类名，API 签名保持不变。
**Key difference:** `jose.JWTError` 对应 `jwt.InvalidTokenError`（或更宽的 `jwt.PyJWTError`）。

```python
# security.py BEFORE:
from jose import jwt
encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)

# security.py AFTER:
import jwt
encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)

# deps.py BEFORE:
from jose import JWTError, jwt
except JWTError:

# deps.py AFTER:
import jwt
from jwt import InvalidTokenError
except InvalidTokenError:
```

**Verified:** 本地测试确认：
1. `jwt.encode()` 参数签名与 `jose.jwt.encode()` 完全一致（payload, key, algorithm）
2. `jwt.decode()` 参数签名与 `jose.jwt.decode()` 完全一致（token, key, algorithms=[...])
3. 两个库生成的 token 可以互相 decode（跨库兼容）
4. 返回类型都是 `str`（PyJWT 2.x 开始）

**Exception mapping:**

| python-jose | PyJWT | 用途 |
|-------------|-------|------|
| `jose.JWTError` | `jwt.InvalidTokenError` | 通用 JWT 异常（推荐：涵盖 decode/expired/signature） |
| `jose.ExpiredSignatureError` | `jwt.ExpiredSignatureError` | Token 过期 |
| `jose.JWTClaimsError` | `jwt.MissingRequiredClaimError` | Claims 校验失败 |

### Pattern 3: 密码长度校验（Pydantic Field）

```python
# auth.py
from pydantic import BaseModel, EmailStr, Field

class UserCreate(BaseModel):
    username: str
    password: str = Field(min_length=8)  # SEC-02: 最少 8 位
    email: EmailStr
    gender: str
```

Pydantic 自动返回 422 响应体：
```json
{
  "detail": [{
    "type": "string_too_short",
    "loc": ["body", "password"],
    "msg": "String should have at least 8 characters",
    "input": "short"
  }]
}
```

### Anti-Patterns to Avoid

- **CORS wildcard in production:** `allow_origins=["*"]` 允许任意域跨域请求，配合 `allow_credentials=True` 时浏览器会拒绝（CORS 规范不允许 `*` + credentials 组合），但单独使用仍是安全隐患。
- **手动密码长度检查:** 不要在路由函数里写 `if len(password) < 8: raise HTTPException(422, ...)`。Pydantic `Field(min_length=8)` 更简洁且返回标准验证错误格式。
- **catch-all JWTError 范围过大:** PyJWT 的 `PyJWTError` 是最顶层异常，包括 `InvalidKeyError` 等编程错误。推荐用 `InvalidTokenError`（涵盖 `DecodeError` + `ExpiredSignatureError`），不捕获编程错误。

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| JWT token encode/decode | 手动 base64 + HMAC | `jwt.encode()` / `jwt.decode()` | JWT 标准有复杂的 header/claims 规范，手写容易出安全漏洞 |
| 密码长度校验 | 路由函数里 if/raise | `Field(min_length=8)` | Pydantic 自动处理，返回标准 422 格式 |
| CORS 配置 | 手写 middleware | FastAPI `CORSMiddleware` | 内置处理 preflight、headers、credentials 等复杂逻辑 |

## Common Pitfalls

### Pitfall 1: MySQL 8.4 `--default-authentication-plugin` 已移除
**What goes wrong:** 使用 `--default-authentication-plugin=mysql_native_password` 启动 MySQL 8.4 容器时，MySQL 报 "unknown variable" 错误，容器无法启动。
**Why it happens:** MySQL 8.4 移除了 `default-authentication-plugin` 系统变量，替换为 `--mysql-native-password=ON`。
**How to avoid:** docker-compose.yml 的 MySQL command 使用 `--mysql-native-password=ON` 而非 D-13 中提到的旧参数。
**Warning signs:** 容器启动后立即退出，`docker logs tcm_mysql` 显示 "unknown variable"。
**Confidence:** HIGH -- MySQL 官方文档和多个来源确认。

### Pitfall 2: PyJWT 异常类名不同
**What goes wrong:** 代码仍 `except JWTError:` 但 PyJWT 没有 `JWTError` 类，导致 NameError。
**Why it happens:** python-jose 用 `JWTError`，PyJWT 用 `InvalidTokenError` / `PyJWTError`。
**How to avoid:** deps.py 中 `from jwt import InvalidTokenError`，替换 `except JWTError:` 为 `except InvalidTokenError:`。
**Warning signs:** 测试时 JWT 解码失败返回 500 而非 401。

### Pitfall 3: conftest.py 和 test_config.py 中的硬编码 NEO4J_PASSWORD
**What goes wrong:** 移除 config.py 中 `NEO4J_PASSWORD` 默认值后，`test_settings_neo4j_defaults()` 测试失败（因为它断言默认值为 `"tcm_password_123"`）。`conftest.py` 中的 `test_settings` fixture 显式传了 `NEO4J_PASSWORD` 所以不受影响。
**Why it happens:** `test_config.py::test_settings_neo4j_defaults()` 用无参数的 `Settings()` 构造，依赖默认值。
**How to avoid:** 更新 `test_settings_neo4j_defaults()` 测试：要么删除该断言，要么改为验证缺少 `NEO4J_PASSWORD` 时抛出 `ValidationError`。

### Pitfall 4: 前端密码长度阈值不一致
**What goes wrong:** 后端校验 `min_length=8`，前端 Register.vue 当前校验 `< 6`，若只改后端不改前端，用户在前端通过 6-7 位密码提交后被后端 422 拒绝，体验不一致。
**Why it happens:** 前后端校验规则未同步。
**How to avoid:** 前端 `form.password.length < 6` 改为 `form.password.length < 8`，同时更新提示文案。

### Pitfall 5: passlib[bcrypt] 依赖残留
**What goes wrong:** `pyproject.toml` 仍列出 `passlib[bcrypt]>=1.7.4`，但代码中无任何 `import passlib`（只直接用 `import bcrypt`）。
**Why it happens:** 历史遗留，曾经用 passlib 包装 bcrypt，后来改为直接用 bcrypt 但忘了清理 pyproject.toml。
**How to avoid:** 不在本 phase 处理（超出 SEC/DEP 需求范围），但计划者可选择在 D-09 修改 pyproject.toml 时顺便移除 passlib。

### Pitfall 6: MySQL 数据目录不兼容
**What goes wrong:** MySQL 5.7 的数据目录 `./mysql_data` 直接挂载到 MySQL 8.4 容器，可能因数据格式差异导致启动失败。
**Why it happens:** MySQL 大版本升级不保证二进制数据文件格式向后兼容（尤其 5.7 -> 8.4 跨了两个大版本）。
**How to avoid:** D-14 已确认开发环境数据可重建。升级前删除旧 `./mysql_data` 目录，启动新容器后用 `init_db_data.py` 重建数据。

## Code Examples

### SEC-01: CORS 配置修改

```python
# config.py - 新增字段和 property
class Settings(BaseSettings):
    # ... 现有字段 ...
    
    # CORS 白名单（SEC-01, D-01, D-02）
    CORS_ORIGINS: str = "http://localhost:5173"

    @property
    def cors_origins_list(self) -> list[str]:
        """解析 CORS_ORIGINS 逗号分隔字符串为列表。"""
        return [
            origin.strip()
            for origin in self.CORS_ORIGINS.split(",")
            if origin.strip()
        ]
```

```python
# main.py - 使用解析后的列表
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### SEC-04: JWT 库迁移

```python
# security.py
import jwt  # 替换 from jose import jwt

from app.core.config import settings

ALGORITHM = "HS256"
_UTC = timezone.utc

def create_access_token(
    subject: Union[str, Any], expires_delta: timedelta | None = None
) -> str:
    if expires_delta:
        expire = datetime.now(_UTC) + expires_delta
    else:
        expire = datetime.now(_UTC) + timedelta(hours=settings.ACCESS_TOKEN_EXPIRE_HOURS)
    
    to_encode = {"exp": expire, "sub": str(subject)}
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt
```

```python
# deps.py
import jwt  # 替换 from jose import JWTError, jwt
from jwt import InvalidTokenError  # 替换 JWTError

async def get_current_user(...) -> User:
    # ...
    try:
        payload = jwt.decode(
            credentials.credentials, settings.SECRET_KEY, algorithms=[ALGORITHM]
        )
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except InvalidTokenError:  # 替换 JWTError
        raise credentials_exception
```

### SEC-02: 密码校验

```python
# auth.py
from pydantic import BaseModel, EmailStr, Field

class UserCreate(BaseModel):
    username: str
    password: str = Field(min_length=8)  # SEC-02, D-04
    email: EmailStr
    gender: str
```

```vue
<!-- Register.vue - 前端校验同步 -->
<script setup>
// 将 form.password.length < 6 改为 < 8
if (form.password.length < 8) {
  return Message.warning("为了您的账号安全，密码长度至少需要 8 位");
}
</script>
```

### SEC-03: 端口绑定

```yaml
# docker-compose.yml
services:
  mysql:
    ports:
      - "127.0.0.1:3306:3306"    # 原 "3306:3306"
  neo4j:
    ports:
      - "127.0.0.1:7474:7474"    # 原 "7474:7474"
      - "127.0.0.1:7687:7687"    # 原 "7687:7687"
  qdrant:
    ports:
      - "127.0.0.1:6333:6333"    # 原 "6333:6333"
      - "127.0.0.1:6334:6334"    # 原 "6334:6334"
  redis:
    ports:
      - "127.0.0.1:6379:6379"    # 原 "6379:6379"
```

### DEP-01: MySQL 升级

```yaml
# docker-compose.yml
services:
  mysql:
    image: mysql:8.4              # 原 mysql:5.7
    command: >-
      --character-set-server=utf8mb4
      --collation-server=utf8mb4_unicode_ci
      --mysql-native-password=ON  # 替换 D-13 的旧参数
```

### D-08: Token 过期时间可配置

```python
# config.py
class Settings(BaseSettings):
    # JWT 配置（D-08）
    ACCESS_TOKEN_EXPIRE_HOURS: int = 24
```

### SEC-05 + 测试修复

```python
# config.py - 移除默认值
NEO4J_PASSWORD: str  # 原 NEO4J_PASSWORD: str = "tcm_password_123"

# test_config.py - 更新测试
def test_settings_neo4j_password_required():
    """验证 NEO4J_PASSWORD 为必填字段。"""
    import os
    from pydantic import ValidationError
    
    # 确保环境变量中没有 NEO4J_PASSWORD
    env_backup = os.environ.pop("NEO4J_PASSWORD", None)
    try:
        with pytest.raises(ValidationError):
            Settings(
                DB_HOST="localhost", DB_PORT=3306,
                DB_USER="root", DB_PASSWORD="root",
                DB_NAME="test", SECRET_KEY="key",
                LLM_API_KEY="sk-test",
            )
    finally:
        if env_backup:
            os.environ["NEO4J_PASSWORD"] = env_backup
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| python-jose (last release 2021) | PyJWT (active, latest 2.12.1) | python-jose 自 2021 年停止维护 | FastAPI 社区已迁移到 PyJWT，消除潜在安全漏洞 |
| MySQL 5.7 (EOL: 2023-10) | MySQL 8.4 LTS (支持到 2032) | MySQL 5.7 已结束支持生命周期 | 获得安全补丁和性能改进 |
| `default-authentication-plugin` | `--mysql-native-password=ON` | MySQL 8.4 (2024-04) | 旧参数已被移除，使用会导致启动失败 |

**Deprecated/outdated:**
- `python-jose`: 最后发布 3.5.0 (2021)，不再维护，已知有未修复的安全问题
- `default-authentication-plugin`: MySQL 8.0 中弃用，8.4 中移除
- MySQL 5.7: 2023-10 月结束官方支持

## Open Questions

1. **D-13 参数名称与实际不符**
   - What we know: CONTEXT.md D-13 指定 `--default-authentication-plugin=mysql_native_password`，但该参数在 MySQL 8.4 中已被移除
   - What's unclear: 用户是否意识到这个差异
   - Recommendation: 使用正确的参数 `--mysql-native-password=ON`，在计划中标注与 D-13 的偏差理由

2. **passlib[bcrypt] 是否在本 phase 移除**
   - What we know: 代码中完全没有 `import passlib`，只直接用 `import bcrypt`。`passlib[bcrypt]` 是冗余依赖
   - What's unclear: 是否应在 D-09 修改 pyproject.toml 时顺便清理
   - Recommendation: 可在修改 pyproject.toml 时顺手移除，但不作为核心需求

## Impact Analysis

### Files to Modify

| File | Requirements | Changes |
|------|-------------|---------|
| `backend/app/core/config.py` | SEC-01, SEC-05, D-08 | 加 `CORS_ORIGINS` + property，加 `ACCESS_TOKEN_EXPIRE_HOURS`，移除 `NEO4J_PASSWORD` 默认值 |
| `backend/app/core/security.py` | SEC-04 | `from jose import jwt` -> `import jwt`，过期时间引用 settings |
| `backend/app/deps.py` | SEC-04 | `from jose import JWTError, jwt` -> `import jwt` + `from jwt import InvalidTokenError` |
| `backend/app/main.py` | SEC-01 | `allow_origins=["*"]` -> `allow_origins=settings.cors_origins_list` |
| `backend/app/routers/auth.py` | SEC-02 | `password: str` -> `password: str = Field(min_length=8)` |
| `frontend/src/views/Register.vue` | SEC-02 | `password.length < 6` -> `< 8`，更新提示文案 |
| `docker-compose.yml` | SEC-03, DEP-01 | 端口绑定 `127.0.0.1:`，MySQL 镜像 + command |
| `backend/pyproject.toml` | SEC-04 | 移除 `python-jose[cryptography]`，加 `PyJWT` |
| `backend/tests/test_config.py` | SEC-05 | 更新 NEO4J_PASSWORD 测试 |

### Files NOT Modified

| File | Reason |
|------|--------|
| `backend/.env` | 已有 `NEO4J_PASSWORD`，新增 `CORS_ORIGINS` 和 `ACCESS_TOKEN_EXPIRE_HOURS` 是可选的 |
| `backend/app/models/` | 无 ORM 变更 |
| `backend/app/agent/` | Agent 不涉及安全修改 |
| `backend/app/services/` | 服务层不受影响 |

## Sources

### Primary (HIGH confidence)
- PyJWT 2.10.1 本地安装 -- `python -c "import jwt; help(jwt.encode)"` 直接验证 API 签名
- python-jose/PyJWT cross-decode 本地测试 -- 两个库生成的 token 完全互通
- Pydantic `Field(min_length=8)` 本地测试 -- 验证返回标准 422 错误格式
- pydantic-settings CORS 解析本地测试 -- 验证逗号分隔字符串解析为列表
- 项目源码直读（config.py, security.py, deps.py, auth.py, main.py, docker-compose.yml, pyproject.toml, conftest.py, test_config.py）

### Secondary (MEDIUM confidence)
- MySQL 8.4 `--mysql-native-password=ON` 参数 -- 多个 Web 来源和 MySQL 官方文档一致确认 `default-authentication-plugin` 在 8.4 中已移除
- PyJWT latest version 2.12.1 -- pip index 直接验证

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - 所有库版本和 API 均通过本地测试验证
- Architecture: HIGH - 修改范围明确，每个需求对应 1-3 个文件，无架构级变更
- Pitfalls: HIGH - MySQL 8.4 参数问题和测试兼容性问题均通过实际研究发现并验证

**Research date:** 2026-04-07
**Valid until:** 2026-05-07 (stable domain, low change frequency)
