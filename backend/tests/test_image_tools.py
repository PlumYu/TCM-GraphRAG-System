"""Image tools 单元测试。"""

import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.tools.image_tools import (
    _parse_json_from_text,
    analyze_tongue_image,
    identify_herb_image,
)


class TestParseJsonFromText:
    """测试 _parse_json_from_text 辅助函数。"""

    def test_parse_json_from_text_valid_json(self) -> None:
        text = '根据图片分析：{"herb_name": "枸杞", "confidence": 0.9} 以上为结果'
        result = _parse_json_from_text(text)
        assert result == {"herb_name": "枸杞", "confidence": 0.9}

    def test_parse_json_from_text_invalid_returns_empty(self) -> None:
        result = _parse_json_from_text("no json here at all")
        assert result == {}

    def test_parse_json_from_text_malformed_json_returns_empty(self) -> None:
        result = _parse_json_from_text("{not: valid json}")
        assert result == {}


class TestIdentifyHerbImage:
    """测试 identify_herb_image 工具。"""

    @pytest.mark.asyncio
    async def test_identify_herb_image_vlm_unavailable(
        self, mock_service_registry: dict
    ) -> None:
        mock_vlm = MagicMock()
        mock_vlm.available = False
        mock_service_registry["vlm_service"] = mock_vlm
        from app.tools.registry import register_services

        register_services({"vlm_service": mock_vlm})

        result_json = await identify_herb_image.ainvoke({"image_base64": "AAAA"})
        result = json.loads(result_json)
        assert result["identified"] is False
        assert "未配置" in result["disclaimer"]

    @pytest.mark.asyncio
    async def test_identify_herb_image_low_confidence(
        self, mock_service_registry: dict
    ) -> None:
        mock_vlm = MagicMock()
        mock_vlm.available = True
        mock_vlm.analyze_image = AsyncMock(
            return_value='{"herb_name": "某药材", "confidence": 0.3}'
        )
        from app.tools.registry import register_services

        register_services({"vlm_service": mock_vlm})

        result_json = await identify_herb_image.ainvoke({"image_base64": "AAAA"})
        result = json.loads(result_json)
        assert result["identified"] is False
        assert "无法确认药材品种" in result["disclaimer"]

    @pytest.mark.asyncio
    async def test_identify_herb_image_success(
        self, mock_service_registry: dict
    ) -> None:
        mock_vlm = MagicMock()
        mock_vlm.available = True
        mock_vlm.analyze_image = AsyncMock(
            return_value='{"herb_name": "枸杞", "confidence": 0.92}'
        )
        mock_graph = MagicMock()
        mock_graph.get_drug_details.return_value = {
            "neo4j_id": 42,
            "name": "枸杞",
            "nature": "平",
            "flavor": "甘",
            "meridian_tropism": "肝、肾经",
            "efficacy": "滋补肝肾，益精明目",
        }
        from app.tools.registry import register_services

        register_services(
            {
                "vlm_service": mock_vlm,
                "graph_service": mock_graph,
            }
        )

        result_json = await identify_herb_image.ainvoke({"image_base64": "AAAA"})
        result = json.loads(result_json)
        assert result["identified"] is True
        assert result["herb_name"] == "枸杞"
        assert result["confidence"] == 0.92
        assert result["properties"]["nature"] == "平"
        assert result["neo4j_id"] == 42
        assert result["source"] == "vlm"


class TestAnalyzeTongueImage:
    """测试 analyze_tongue_image 工具。"""

    @pytest.mark.asyncio
    async def test_analyze_tongue_image_vlm_unavailable(
        self, mock_service_registry: dict
    ) -> None:
        mock_vlm = MagicMock()
        mock_vlm.available = False
        from app.tools.registry import register_services

        register_services({"vlm_service": mock_vlm})

        result_json = await analyze_tongue_image.ainvoke({"image_base64": "AAAA"})
        result = json.loads(result_json)
        assert result["features"]["tongue_color"] == ""
        assert result["disclaimer"] == "仅供参考，不作为诊断依据"

    @pytest.mark.asyncio
    async def test_analyze_tongue_image_success(
        self, mock_service_registry: dict
    ) -> None:
        vlm_response = json.dumps(
            {
                "tongue_color": "淡红",
                "coating": "薄白",
                "tooth_marks": "轻微",
                "shape": "正常",
                "syndromes": ["脾虚湿盛", "气血两虚"],
            }
        )
        mock_vlm = MagicMock()
        mock_vlm.available = True
        mock_vlm.analyze_image = AsyncMock(return_value=vlm_response)
        from app.tools.registry import register_services

        register_services({"vlm_service": mock_vlm})

        result_json = await analyze_tongue_image.ainvoke({"image_base64": "AAAA"})
        result = json.loads(result_json)
        assert result["features"]["tongue_color"] == "淡红"
        assert result["features"]["coating"] == "薄白"
        assert "脾虚湿盛" in result["syndromes"]
        assert result["disclaimer"] == "仅供参考，不作为诊断依据"
        assert result["source"] == "vlm"
