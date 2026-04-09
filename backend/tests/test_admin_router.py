"""管理后台路由测试：中药 CRUD + 超级用户权限校验（KNOW-04）。"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.routers.admin import create_drug, delete_drug, list_drugs, update_drug
from app.schemas.admin import DrugAdminOut, DrugCreateRequest, DrugUpdateRequest


def _make_mock_user(*, is_superuser: bool = True, role: str = "admin") -> MagicMock:
    """构造 mock 用户对象。"""
    from app.models.user import UserRole

    user = MagicMock()
    user.id = 1
    user.username = "admin"
    user.is_superuser = is_superuser
    user.role = UserRole(role)
    return user


def _make_mock_drug(**overrides) -> MagicMock:
    """构造 mock Drug ORM 对象。"""
    defaults = {
        "id": 42,
        "name": "板蓝根颗粒",
        "ingredients": "板蓝根",
        "functions": "清热解毒，凉血利咽",
        "character": "棕色颗粒",
        "specification": "每袋10g",
        "adverse_reactions": None,
        "precautions": None,
        "sync_status": "synced",
    }
    defaults.update(overrides)
    drug = MagicMock()
    for k, v in defaults.items():
        setattr(drug, k, v)
    return drug


class TestRoleGuard:
    """RBAC 角色守卫测试（require_role 替代 get_superuser）。"""

    @pytest.mark.asyncio
    async def test_non_admin_gets_403(self) -> None:
        """非 admin 角色调用 require_role(ADMIN) 时应返回 403。"""
        from fastapi import HTTPException

        from app.deps import require_role
        from app.models.user import UserRole

        dep = require_role(UserRole.ADMIN)
        mock_user = _make_mock_user(is_superuser=False, role="patient")

        with pytest.raises(HTTPException) as exc_info:
            await dep(user=mock_user)

        assert exc_info.value.status_code == 403

    @pytest.mark.asyncio
    async def test_admin_passes(self) -> None:
        """admin 角色调用 require_role(ADMIN) 时应正常返回用户。"""
        from app.deps import require_role
        from app.models.user import UserRole

        dep = require_role(UserRole.ADMIN)
        mock_user = _make_mock_user(role="admin")
        result = await dep(user=mock_user)
        assert result is mock_user


class TestCreateDrug:
    """创建中药端点测试。"""

    @pytest.mark.asyncio
    @patch("app.routers.admin.Drug")
    async def test_create_drug_returns_201(self, mock_drug_model: MagicMock) -> None:
        """创建成功时返回 DrugAdminOut 对象。"""
        mock_drug_model.get_or_none = AsyncMock(return_value=None)

        drug = _make_mock_drug()
        mock_service = MagicMock()
        mock_service.create_drug = AsyncMock(return_value=(drug, "synced"))

        data = DrugCreateRequest(
            name="板蓝根颗粒",
            ingredients="板蓝根",
            functions="清热解毒，凉血利咽",
        )
        user = _make_mock_user()

        result = await create_drug(data=data, user=user, service=mock_service)

        assert isinstance(result, DrugAdminOut)
        assert result.name == "板蓝根颗粒"
        assert result.sync_status == "synced"
        mock_service.create_drug.assert_awaited_once_with(data)

    @pytest.mark.asyncio
    @patch("app.routers.admin.Drug")
    async def test_create_duplicate_drug_returns_409(
        self, mock_drug_model: MagicMock
    ) -> None:
        """药名重复时返回 409。"""
        from fastapi import HTTPException

        mock_drug_model.get_or_none = AsyncMock(return_value=_make_mock_drug())
        mock_service = MagicMock()

        data = DrugCreateRequest(
            name="板蓝根颗粒",
            ingredients="板蓝根",
            functions="清热解毒",
        )

        with pytest.raises(HTTPException) as exc_info:
            await create_drug(data=data, user=_make_mock_user(), service=mock_service)

        assert exc_info.value.status_code == 409


class TestUpdateDrug:
    """更新中药端点测试。"""

    @pytest.mark.asyncio
    async def test_update_drug_returns_sync_status(self) -> None:
        """更新成功时返回带 sync_status 的 DrugAdminOut。"""
        drug = _make_mock_drug()
        mock_service = MagicMock()
        mock_service.update_drug = AsyncMock(return_value=(drug, "synced"))

        data = DrugUpdateRequest(functions="新功效描述")
        result = await update_drug(
            drug_id=42, data=data, user=_make_mock_user(), service=mock_service
        )

        assert isinstance(result, DrugAdminOut)
        assert result.sync_status == "synced"

    @pytest.mark.asyncio
    async def test_update_nonexistent_drug_returns_404(self) -> None:
        """更新不存在的药物时返回 404。"""
        from fastapi import HTTPException

        mock_service = MagicMock()
        mock_service.update_drug = AsyncMock(side_effect=ValueError("not found"))

        data = DrugUpdateRequest(functions="新功效")

        with pytest.raises(HTTPException) as exc_info:
            await update_drug(
                drug_id=999, data=data, user=_make_mock_user(), service=mock_service
            )

        assert exc_info.value.status_code == 404


class TestDeleteDrug:
    """删除中药端点测试。"""

    @pytest.mark.asyncio
    async def test_delete_drug_success(self) -> None:
        """删除成功时返回 sync_status。"""
        mock_service = MagicMock()
        mock_service.delete_drug = AsyncMock(return_value="synced")

        result = await delete_drug(
            drug_id=42, user=_make_mock_user(), service=mock_service
        )

        assert result["id"] == 42
        assert result["sync_status"] == "synced"

    @pytest.mark.asyncio
    async def test_delete_nonexistent_returns_404(self) -> None:
        """删除不存在的药物时返回 404。"""
        from fastapi import HTTPException

        mock_service = MagicMock()
        mock_service.delete_drug = AsyncMock(side_effect=ValueError("not found"))

        with pytest.raises(HTTPException) as exc_info:
            await delete_drug(drug_id=999, user=_make_mock_user(), service=mock_service)

        assert exc_info.value.status_code == 404


class TestListDrugs:
    """列出中药端点测试。"""

    @pytest.mark.asyncio
    @patch("app.routers.admin.Drug")
    async def test_list_drugs_pagination(self, mock_drug_model: MagicMock) -> None:
        """分页查询应返回正确的分页信息。"""
        mock_query = MagicMock()
        mock_drug_model.all.return_value = mock_query
        mock_query.count = AsyncMock(return_value=50)
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = AsyncMock(return_value=[])()

        result = await list_drugs(page=2, page_size=10, user=_make_mock_user())

        assert result["total"] == 50
        assert result["page"] == 2
        assert result["page_size"] == 10
        mock_query.offset.assert_called_once_with(10)
