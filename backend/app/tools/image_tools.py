"""Image analysis tools for herb identification and tongue diagnosis."""

import base64
import json
import logging
import re

from langchain_core.tools import tool

from app.tools.registry import get_service
from app.tools.responses import (
    HerbIdentificationResponse,
    HerbProperty,
    SourceCitation,
    TongueDiagnosisResponse,
    TongueFeature,
)

logger = logging.getLogger(__name__)


def _parse_json_from_text(text: str) -> dict:
    """从 VLM 响应文本中提取 JSON 对象。

    VLM 可能返回带有额外说明文字的 JSON，用正则提取第一个 {} 块。
    """
    match = re.search(r"\{[^{}]*\}", text, re.DOTALL)
    if not match:
        return {}
    try:
        return json.loads(match.group())
    except json.JSONDecodeError:
        return {}


@tool
async def identify_herb_image(image_base64: str) -> str:
    """识别中药材图片并返回其性味归经和功效信息。

    Args:
        image_base64: Base64编码的中药材图片数据
    """
    try:
        vlm_service = get_service("vlm_service")
        if not vlm_service.available:
            response = HerbIdentificationResponse(
                herb_name="",
                identified=False,
                disclaimer="图片识别服务未配置",
            )
            return response.model_dump_json()

        image_bytes = base64.b64decode(image_base64)

        prompt = (
            "请识别图片中的中药材。请严格按以下JSON格式返回：\n"
            '{"herb_name": "药材名称", "confidence": 0.85}\n'
            '如果无法识别，返回：{"herb_name": "无法识别", "confidence": 0.0}\n'
            "只返回JSON，不要其他文字。"
        )
        vlm_result = await vlm_service.analyze_image(image_bytes, prompt)

        parsed = _parse_json_from_text(vlm_result)
        herb_name = parsed.get("herb_name", "无法识别")
        confidence = float(parsed.get("confidence", 0.0))

        # 低置信度或无法识别：返回免责声明 (D-15)
        if herb_name == "无法识别" or confidence < 0.5:
            response = HerbIdentificationResponse(
                herb_name=herb_name,
                confidence=confidence,
                identified=False,
                disclaimer="无法确认药材品种，请咨询专业药师",
            )
            return response.model_dump_json()

        # 高置信度：查询知识图谱获取药材属性
        graph_service = get_service("graph_service")
        drug_detail = await graph_service.get_drug_details(herb_name)

        properties = HerbProperty()
        neo4j_id = -1
        citations: list[SourceCitation] = []

        if drug_detail:
            neo4j_id = drug_detail.get("neo4j_id", -1)
            # 从图谱结果构建属性（图谱当前返回 ingredients/symptoms）
            properties = HerbProperty(
                nature=drug_detail.get("nature", ""),
                flavor=drug_detail.get("flavor", ""),
                meridian_tropism=drug_detail.get("meridian_tropism", ""),
                efficacy=drug_detail.get("efficacy", ""),
            )
            citations.append(
                SourceCitation(
                    source_type="graph",
                    source_name="知识图谱",
                    entry_name=herb_name,
                    neo4j_id=neo4j_id,
                )
            )

        response = HerbIdentificationResponse(
            herb_name=herb_name,
            confidence=confidence,
            identified=True,
            properties=properties,
            neo4j_id=neo4j_id,
            citations=citations,
        )
        return response.model_dump_json()

    except Exception as e:
        logger.error(
            "Herb image identification failed",
            extra={"error": str(e)},
        )
        response = HerbIdentificationResponse(
            herb_name="",
            identified=False,
            disclaimer="图片识别失败，请稍后重试",
        )
        return response.model_dump_json()


@tool
async def analyze_tongue_image(image_base64: str) -> str:
    """分析舌诊图片，提取舌象特征并映射到中医证型。

    Args:
        image_base64: Base64编码的舌头图片数据
    """
    try:
        vlm_service = get_service("vlm_service")
        if not vlm_service.available:
            response = TongueDiagnosisResponse()
            return response.model_dump_json()

        image_bytes = base64.b64decode(image_base64)

        prompt = (
            "请分析图片中的舌象，按以下JSON格式返回舌诊结果：\n"
            "{\n"
            '    "tongue_color": "舌色（如淡红、红、暗红、淡白、紫暗）",\n'
            '    "coating": "舌苔（如薄白、厚腻、黄苔、无苔）",\n'
            '    "tooth_marks": "齿痕（如有/无/轻微）",\n'
            '    "shape": "舌形（如正常/胖大/瘦薄/有裂纹）",\n'
            '    "syndromes": ["可能的中医证型1", "可能的中医证型2"]\n'
            "}\n"
            "只返回JSON，不要其他文字。"
        )
        vlm_result = await vlm_service.analyze_image(image_bytes, prompt)

        # 舌诊 JSON 可能包含嵌套数组，用更宽松的正则
        try:
            # 先尝试直接解析整个响应
            parsed = json.loads(vlm_result.strip())
        except json.JSONDecodeError:
            # 回退到正则提取
            match = re.search(r"\{.*\}", vlm_result, re.DOTALL)
            if match:
                try:
                    parsed = json.loads(match.group())
                except json.JSONDecodeError:
                    parsed = {}
            else:
                parsed = {}

        features = TongueFeature(
            tongue_color=parsed.get("tongue_color", ""),
            coating=parsed.get("coating", ""),
            tooth_marks=parsed.get("tooth_marks", ""),
            shape=parsed.get("shape", ""),
        )
        syndromes = parsed.get("syndromes", [])

        # D-23: 免责声明必须始终显示，不可关闭
        response = TongueDiagnosisResponse(
            features=features,
            syndromes=syndromes,
            disclaimer="仅供参考，不作为诊断依据",
        )
        return response.model_dump_json()

    except Exception as e:
        logger.error(
            "Tongue image analysis failed",
            extra={"error": str(e)},
        )
        response = TongueDiagnosisResponse()
        return response.model_dump_json()
