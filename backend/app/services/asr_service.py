"""Backend ASR fallback service for voice input (MULT-02, D-18).

Optional service — only loaded when ASR_ENABLED=True.
Uses FunASR (paraformer-zh) for Chinese speech-to-text on CPU.
"""

import logging
import tempfile
from pathlib import Path

from app.core.config import settings

logger = logging.getLogger(__name__)


class ASRService:
    """Automatic Speech Recognition service using FunASR."""

    def __init__(self) -> None:
        self._model = None
        if not settings.ASR_ENABLED:
            logger.info("ASR service disabled (ASR_ENABLED=False)")
            return

        try:
            from funasr import AutoModel

            self._model = AutoModel(
                model=settings.ASR_MODEL,
                device="cpu",
            )
            logger.info(
                "ASR service initialized",
                extra={"model": settings.ASR_MODEL, "device": "cpu"},
            )
        except ImportError:
            logger.warning(
                "FunASR not installed, ASR fallback unavailable. "
                "Install with: uv add funasr modelscope"
            )
        except Exception as e:
            logger.error(
                "ASR model loading failed",
                extra={"error": str(e), "model": settings.ASR_MODEL},
            )

    @property
    def available(self) -> bool:
        """ASR 服务是否可用。"""
        return self._model is not None

    async def transcribe(self, audio_bytes: bytes) -> str:
        """Transcribe audio bytes to text.

        Args:
            audio_bytes: Raw audio data (WebM, WAV, etc.)

        Returns:
            Transcribed text string.

        Raises:
            RuntimeError: ASR service not available.
        """
        if self._model is None:
            raise RuntimeError("ASR service not available")

        with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tmp:
            tmp.write(audio_bytes)
            tmp_path = Path(tmp.name)

        try:
            import asyncio

            result = await asyncio.to_thread(self._model.generate, input=str(tmp_path))

            if result and len(result) > 0 and "text" in result[0]:
                text = result[0]["text"]
                logger.info(
                    "ASR transcription complete",
                    extra={"text_length": len(text)},
                )
                return str(text)
            return ""
        finally:
            tmp_path.unlink(missing_ok=True)
