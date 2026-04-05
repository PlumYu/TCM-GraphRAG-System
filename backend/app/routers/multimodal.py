"""Multimodal API endpoints for image upload and processing (MULT-01, MULT-03)."""

import base64
import json
import logging
from io import BytesIO

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from PIL import Image

from app.core.config import settings
from app.deps import get_current_user
from app.models.user import User
from app.tools.registry import get_service

logger = logging.getLogger(__name__)

router = APIRouter()

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}


async def _validate_and_resize_image(file: UploadFile) -> bytes:
    """验证并调整上传图片大小。

    Args:
        file: 上传的图片文件

    Returns:
        处理后的图片字节数据

    Raises:
        HTTPException: 文件类型不支持或超过大小限制
    """
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的图片格式: {file.content_type}，仅支持 JPEG/PNG/WebP",
        )

    raw_bytes = await file.read()

    if len(raw_bytes) > settings.MAX_IMAGE_SIZE:
        max_mb = settings.MAX_IMAGE_SIZE // 1048576
        raise HTTPException(
            status_code=400,
            detail=f"图片大小超过限制 ({max_mb}MB)",
        )

    # 调整图片尺寸（Pitfall 2: VLM token 消耗与分辨率成正比）
    img = Image.open(BytesIO(raw_bytes))
    if max(img.size) > settings.IMAGE_MAX_DIMENSION:
        img.thumbnail((settings.IMAGE_MAX_DIMENSION, settings.IMAGE_MAX_DIMENSION))
        buf = BytesIO()
        img.save(buf, format="JPEG", quality=85)
        raw_bytes = buf.getvalue()

    return raw_bytes


@router.post("/identify-herb")
async def identify_herb(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
) -> dict:
    """上传中药材图片进行识别（MULT-01）。"""
    vlm_service = get_service("vlm_service")
    if not vlm_service.available:
        raise HTTPException(status_code=503, detail="图片识别服务未配置")

    raw_bytes = await _validate_and_resize_image(file)
    image_b64 = base64.b64encode(raw_bytes).decode("utf-8")

    logger.info(
        "Herb image identification request",
        extra={"user_id": current_user.id, "filename": file.filename},
    )

    from app.tools.image_tools import identify_herb_image

    result_json = await identify_herb_image.ainvoke({"image_base64": image_b64})
    return {"type": "image_result", "data": json.loads(result_json)}


@router.post("/analyze-tongue")
async def analyze_tongue(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
) -> dict:
    """上传舌头图片进行舌诊分析（MULT-03）。"""
    vlm_service = get_service("vlm_service")
    if not vlm_service.available:
        raise HTTPException(status_code=503, detail="舌诊分析服务未配置")

    raw_bytes = await _validate_and_resize_image(file)
    image_b64 = base64.b64encode(raw_bytes).decode("utf-8")

    logger.info(
        "Tongue image analysis request",
        extra={"user_id": current_user.id, "filename": file.filename},
    )

    from app.tools.image_tools import analyze_tongue_image

    result_json = await analyze_tongue_image.ainvoke({"image_base64": image_b64})
    return {"type": "tongue_result", "data": json.loads(result_json)}
