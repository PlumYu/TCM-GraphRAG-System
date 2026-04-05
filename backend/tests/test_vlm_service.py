"""VLMService 单元测试。"""

from unittest.mock import MagicMock, patch

import pytest

from app.services.vlm_service import VLMService


class TestVLMServiceInit:
    """测试 VLMService 初始化行为。"""

    @patch("app.services.vlm_service.settings")
    def test_vlm_service_unavailable_when_no_api_key(
        self, mock_settings: MagicMock
    ) -> None:
        mock_settings.VLM_API_KEY = ""
        service = VLMService()
        assert service.available is False

    @patch("app.services.vlm_service.ChatOpenAI")
    @patch("app.services.vlm_service.settings")
    def test_vlm_service_available_when_api_key_set(
        self, mock_settings: MagicMock, mock_chat: MagicMock
    ) -> None:
        mock_settings.VLM_API_KEY = "sk-test"
        mock_settings.VLM_BASE_URL = "https://test.api/v1"
        mock_settings.VLM_MODEL_NAME = "test-model"
        mock_settings.VLM_PROVIDER = "test"
        service = VLMService()
        assert service.available is True
        mock_chat.assert_called_once()

    @patch("app.services.vlm_service.settings")
    @pytest.mark.asyncio
    async def test_analyze_image_raises_when_unavailable(
        self, mock_settings: MagicMock
    ) -> None:
        mock_settings.VLM_API_KEY = ""
        service = VLMService()
        with pytest.raises(RuntimeError, match="VLM service not configured"):
            await service.analyze_image(b"fake-image", "test prompt")
