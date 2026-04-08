"""Tests for graph expansion: get_reasoning_path and find_formulas_by_symptoms."""

import sys
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


@pytest.fixture
def graph_service():
    """Create a TCMGraphService instance with mocked async Neo4j driver."""
    mock_settings = MagicMock()
    mock_settings.NEO4J_URI = "neo4j://localhost:7687"
    mock_settings.NEO4J_USER = "neo4j"
    mock_settings.NEO4J_PASSWORD = "test"

    mock_config_module = MagicMock()
    mock_config_module.settings = mock_settings

    # Ensure fresh import by removing cached modules
    modules_to_remove = [
        k for k in sys.modules if k.startswith("app.services.graph_service")
    ]
    for mod in modules_to_remove:
        del sys.modules[mod]

    with patch.dict(sys.modules, {"app.core.config": mock_config_module}):
        from app.services.graph_service import TCMGraphService

        mock_driver = MagicMock()
        with patch.object(TCMGraphService, "__init__", lambda self: None):
            service = TCMGraphService()
            service.uri = "neo4j://localhost:7687"
            service.user = "neo4j"
            service.password = "test"
            service.driver = mock_driver
            yield service, mock_driver


def _setup_async_session(mock_driver, records):
    """Helper to set up async session mock with records."""
    mock_session = AsyncMock()

    async def async_iter():
        for r in records:
            yield r

    mock_result = MagicMock()
    mock_result.__aiter__ = lambda self: async_iter()
    mock_session.run.return_value = mock_result

    # driver.session() returns a sync object that is an async context manager
    mock_ctx = MagicMock()
    mock_ctx.__aenter__ = AsyncMock(return_value=mock_session)
    mock_ctx.__aexit__ = AsyncMock(return_value=False)
    mock_driver.session.return_value = mock_ctx

    return mock_session


class TestGetReasoningPath:
    """Tests for TCMGraphService.get_reasoning_path()."""

    @pytest.mark.asyncio
    async def test_returns_structured_dicts_for_matching_symptom(
        self, graph_service: tuple
    ) -> None:
        """get_reasoning_path('气虚') returns list of dicts with required keys."""
        service, mock_driver = graph_service

        mock_record = MagicMock()
        mock_record.__getitem__ = lambda self, key: {
            "symptom": "气短",
            "syndrome_type": "气虚证",
            "treatment_method": "补气法",
            "formula": "四君子汤",
            "drugs": ["人参", "白术", "茯苓", "甘草"],
        }[key]

        _setup_async_session(mock_driver, [mock_record])

        result = await service.get_reasoning_path("气虚")

        assert len(result) == 1
        assert result[0]["symptom"] == "气短"
        assert result[0]["syndrome_type"] == "气虚证"
        assert result[0]["treatment_method"] == "补气法"
        assert result[0]["formula"] == "四君子汤"
        assert result[0]["drugs"] == ["人参", "白术", "茯苓", "甘草"]

    @pytest.mark.asyncio
    async def test_returns_empty_list_for_nonexistent_symptom(
        self, graph_service: tuple
    ) -> None:
        """get_reasoning_path('nonexistent') returns empty list."""
        service, mock_driver = graph_service

        _setup_async_session(mock_driver, [])

        result = await service.get_reasoning_path("nonexistent")

        assert result == []


class TestFindFormulasBySymptoms:
    """Tests for TCMGraphService.find_formulas_by_symptoms()."""

    @pytest.mark.asyncio
    async def test_returns_formulas_matching_symptoms(
        self, graph_service: tuple
    ) -> None:
        """find_formulas_by_symptoms(['气虚', '乏力'], None) returns formula dicts."""
        service, mock_driver = graph_service

        mock_record = MagicMock()
        mock_record.__getitem__ = lambda self, key: {
            "formula": "四君子汤",
            "description": "补气健脾的基础方",
            "syndrome_type": "气虚证",
            "drugs": ["人参", "白术", "茯苓", "甘草"],
        }[key]

        _setup_async_session(mock_driver, [mock_record])

        result = await service.find_formulas_by_symptoms(["气虚", "乏力"], None)

        assert len(result) == 1
        assert result[0]["formula"] == "四君子汤"
        assert result[0]["description"] == "补气健脾的基础方"
        assert result[0]["syndrome_type"] == "气虚证"
        assert result[0]["drugs"] == ["人参", "白术", "茯苓", "甘草"]

    @pytest.mark.asyncio
    async def test_filters_by_constitution(self, graph_service: tuple) -> None:
        """find_formulas_by_symptoms(['气虚'], '阳虚质') passes constitution param."""
        service, mock_driver = graph_service

        mock_session = _setup_async_session(mock_driver, [])

        result = await service.find_formulas_by_symptoms(["气虚"], "阳虚质")

        assert result == []
        call_args = mock_session.run.call_args
        assert call_args.kwargs["constitution"] == "阳虚质"
        assert call_args.kwargs["symptoms"] == ["气虚"]

    @pytest.mark.asyncio
    async def test_returns_empty_list_for_empty_symptoms(
        self, graph_service: tuple
    ) -> None:
        """find_formulas_by_symptoms([], None) returns [] without querying Neo4j."""
        service, mock_driver = graph_service

        mock_session = _setup_async_session(mock_driver, [])

        result = await service.find_formulas_by_symptoms([], None)

        assert result == []
        mock_session.run.assert_not_called()
