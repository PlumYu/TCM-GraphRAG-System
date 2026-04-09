"""RBAC 权限检查测试：require_role 工厂函数 + 角色层级验证（AUTH-01, AUTH-02）。"""

from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException

from app.deps import require_role
from app.models.user import ROLE_HIERARCHY, UserRole


def _make_user(role: UserRole) -> MagicMock:
    """构造指定角色的 mock 用户。"""
    user = MagicMock()
    user.id = 1
    user.username = "test_user"
    user.role = role
    return user


class TestUserRoleEnum:
    """UserRole 枚举测试。"""

    def test_four_roles_exist(self) -> None:
        assert len(UserRole) == 4

    def test_role_values(self) -> None:
        assert UserRole.PATIENT.value == "patient"
        assert UserRole.STUDENT.value == "student"
        assert UserRole.DOCTOR.value == "doctor"
        assert UserRole.ADMIN.value == "admin"

    def test_hierarchy_ordering(self) -> None:
        assert ROLE_HIERARCHY[UserRole.PATIENT] < ROLE_HIERARCHY[UserRole.STUDENT]
        assert ROLE_HIERARCHY[UserRole.STUDENT] < ROLE_HIERARCHY[UserRole.DOCTOR]
        assert ROLE_HIERARCHY[UserRole.DOCTOR] < ROLE_HIERARCHY[UserRole.ADMIN]

    def test_role_from_string(self) -> None:
        assert UserRole("patient") == UserRole.PATIENT
        assert UserRole("admin") == UserRole.ADMIN


class TestRequireRole:
    """require_role 工厂函数测试。"""

    @pytest.mark.asyncio
    async def test_admin_passes_admin_check(self) -> None:
        dep = require_role(UserRole.ADMIN)
        user = _make_user(UserRole.ADMIN)
        result = await dep(user=user)
        assert result is user

    @pytest.mark.asyncio
    async def test_patient_fails_admin_check(self) -> None:
        dep = require_role(UserRole.ADMIN)
        user = _make_user(UserRole.PATIENT)
        with pytest.raises(HTTPException) as exc_info:
            await dep(user=user)
        assert exc_info.value.status_code == 403
        assert "admin" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_doctor_passes_doctor_check(self) -> None:
        dep = require_role(UserRole.DOCTOR)
        user = _make_user(UserRole.DOCTOR)
        result = await dep(user=user)
        assert result is user

    @pytest.mark.asyncio
    async def test_admin_passes_doctor_check(self) -> None:
        """高角色通过低角色检查（per D-05 层级包含）。"""
        dep = require_role(UserRole.DOCTOR)
        user = _make_user(UserRole.ADMIN)
        result = await dep(user=user)
        assert result is user

    @pytest.mark.asyncio
    async def test_student_fails_doctor_check(self) -> None:
        dep = require_role(UserRole.DOCTOR)
        user = _make_user(UserRole.STUDENT)
        with pytest.raises(HTTPException) as exc_info:
            await dep(user=user)
        assert exc_info.value.status_code == 403

    @pytest.mark.asyncio
    async def test_patient_passes_patient_check(self) -> None:
        dep = require_role(UserRole.PATIENT)
        user = _make_user(UserRole.PATIENT)
        result = await dep(user=user)
        assert result is user

    @pytest.mark.asyncio
    async def test_all_roles_pass_patient_check(self) -> None:
        """所有角色都应通过 patient 级别检查。"""
        dep = require_role(UserRole.PATIENT)
        for role in UserRole:
            user = _make_user(role)
            result = await dep(user=user)
            assert result is user


class TestJWTRoleClaim:
    """JWT role claim 测试。"""

    def test_token_contains_role(self) -> None:
        import jwt as pyjwt

        from app.core.security import create_access_token

        token = create_access_token("testuser", role="doctor")
        payload = pyjwt.decode(token, options={"verify_signature": False})
        assert payload["role"] == "doctor"
        assert payload["sub"] == "testuser"

    def test_token_default_role_is_patient(self) -> None:
        import jwt as pyjwt

        from app.core.security import create_access_token

        token = create_access_token("testuser")
        payload = pyjwt.decode(token, options={"verify_signature": False})
        assert payload["role"] == "patient"
