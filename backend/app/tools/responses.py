"""Agent 工具的 Pydantic 响应模型定义。"""

from typing import Literal

from pydantic import BaseModel, Field


class SourceCitation(BaseModel):
    """Single source citation for traceability (D-07/D-08/D-09)."""

    source_type: Literal["graph", "vector", "database"] = Field(
        description="知识来源类型"
    )
    source_name: str = Field(description="来源名称，如 '知识图谱', '向量库(tcm_drugs)'")
    entry_name: str = Field(description="具体条目名称，如 '人参', '黄芪'")
    neo4j_id: int | None = Field(default=None, description="图谱节点 ID（仅图谱来源）")
    collection_name: str | None = Field(
        default=None, description="Qdrant 集合名（仅向量来源）"
    )
    relevance_score: float | None = Field(default=None, description="相关度分数")


class DrugDetailResponse(BaseModel):
    """中药详情查询的结构化响应（TOOL-01）。"""

    neo4j_id: int = Field(default=-1, description="来源 Neo4j 节点 ID，用于溯源")
    name: str = Field(description="中药名称")
    ingredients: list[str] = Field(default_factory=list, description="包含的成分列表")
    symptoms: list[str] = Field(default_factory=list, description="主治症状列表")
    source: Literal["graph"] = "graph"
    citations: list[SourceCitation] = Field(
        default_factory=list, description="来源引用"
    )


class DrugSummary(BaseModel):
    """中药摘要信息，用于列表响应。"""

    neo4j_id: int = Field(default=-1, description="来源 Neo4j 节点 ID")
    name: str = Field(description="中药名称")
    constitution_safe: bool = Field(default=True, description="是否与用户体质兼容")


class DrugsListResponse(BaseModel):
    """按症状查询中药的结构化响应（TOOL-02）。"""

    symptom: str = Field(description="查询的症状")
    drugs: list[DrugSummary] = Field(default_factory=list, description="推荐的中药列表")
    source: Literal["graph"] = "graph"
    citations: list[SourceCitation] = Field(
        default_factory=list, description="来源引用"
    )


class ConflictInfo(BaseModel):
    """单条配伍冲突信息。"""

    drugs: tuple[str, str] = Field(description="冲突药物对")
    severity: Literal["CRITICAL", "WARNING", "INFO"] = Field(description="冲突严重程度")
    reason: str = Field(description="冲突原因说明")


class ConflictCheckResponse(BaseModel):
    """配伍禁忌检查的结构化响应（TOOL-03）。"""

    has_conflicts: bool = Field(default=False, description="是否检测到配伍冲突")
    conflicts: list[ConflictInfo] = Field(
        default_factory=list, description="冲突药物对及严重程度"
    )
    checked_drugs: list[str] = Field(
        default_factory=list, description="已检查的药物列表"
    )
    source: Literal["graph"] = "graph"
    citations: list[SourceCitation] = Field(
        default_factory=list, description="来源引用"
    )


class HybridSearchResult(BaseModel):
    """混合检索的单条结果。"""

    neo4j_id: int = Field(default=-1, description="来源 Neo4j 节点 ID")
    name: str = Field(description="中药/症状/成分名称")
    text: str | None = Field(
        default=None,
        description="Raw text content for cross-encoder reranking",
    )
    source: Literal["vector", "graph", "both"] = Field(
        description="结果来源（向量/图谱/两者）"
    )
    vector_score: float | None = Field(default=None, description="向量相似度分数")
    graph_score: float | None = Field(default=None, description="图谱查询排序位置")
    rrf_score: float = Field(description="RRF 融合分数")


class HybridSearchResponse(BaseModel):
    """混合检索的结构化响应（TOOL-05）。"""

    query: str = Field(description="原始查询文本")
    results: list[HybridSearchResult] = Field(
        default_factory=list, description="RRF 排序后的结果列表"
    )
    vector_count: int = Field(default=0, description="向量检索结果数")
    graph_count: int = Field(default=0, description="图谱检索结果数")
    merged_count: int = Field(default=0, description="合并后的总结果数")
    citations: list[SourceCitation] = Field(
        default_factory=list, description="来源引用"
    )


class ConstitutionProfileResponse(BaseModel):
    """用户体质信息的结构化响应（TOOL-04）。"""

    user_id: int = Field(description="用户 ID")
    constitutions: list[str] = Field(
        default_factory=list, description="中医体质类型列表"
    )
    source: Literal["database"] = "database"


class ReasoningPathEntry(BaseModel):
    """Single reasoning path: symptom->syndrome->treatment->formula->drugs."""

    symptom: str = Field(description="起始症状")
    syndrome_type: str = Field(description="辨证分型")
    treatment_method: str = Field(description="治疗方法")
    formula: str = Field(description="推荐方剂")
    drugs: list[str] = Field(default_factory=list, description="方剂组成药物")


class ReasoningPathResponse(BaseModel):
    """Reasoning path query response (GRPH-01)."""

    symptom_query: str = Field(description="查询的症状")
    paths: list[ReasoningPathEntry] = Field(
        default_factory=list, description="推理路径列表"
    )
    source: Literal["graph"] = "graph"
    citations: list[SourceCitation] = Field(
        default_factory=list, description="来源引用"
    )


class FormulaEntry(BaseModel):
    """Single formula recommendation."""

    name: str = Field(description="方剂名称")
    description: str = Field(default="", description="方剂功效描述")
    syndrome_type: str = Field(description="对应证型")
    drugs: list[str] = Field(default_factory=list, description="组成药物")


class FormulaRecommendationResponse(BaseModel):
    """Formula recommendation response (GRPH-02)."""

    symptoms: list[str] = Field(description="查询的症状列表")
    constitution: str | None = Field(
        default=None, description="用户体质类型（用于过滤禁忌方剂）"
    )
    formulas: list[FormulaEntry] = Field(
        default_factory=list, description="推荐方剂列表"
    )
    source: Literal["graph"] = "graph"
    citations: list[SourceCitation] = Field(
        default_factory=list, description="来源引用"
    )


class HerbProperty(BaseModel):
    """Herb property details from knowledge graph."""

    nature: str = Field(default="", description="药性（寒/热/温/凉/平）")
    flavor: str = Field(default="", description="药味（酸/苦/甘/辛/咸）")
    meridian_tropism: str = Field(default="", description="归经")
    efficacy: str = Field(default="", description="功效")


class HerbIdentificationResponse(BaseModel):
    """Herb image identification response (MULT-01, D-14)."""

    herb_name: str = Field(description="识别的药材名称")
    confidence: float = Field(default=0.0, description="识别置信度 0.0-1.0")
    identified: bool = Field(default=False, description="是否成功识别")
    properties: HerbProperty = Field(
        default_factory=HerbProperty, description="药材属性"
    )
    neo4j_id: int = Field(default=-1, description="知识图谱节点 ID")
    disclaimer: str = Field(default="", description="免责声明文本")
    source: Literal["vlm"] = "vlm"
    citations: list[SourceCitation] = Field(
        default_factory=list, description="来源引用"
    )


class TongueFeature(BaseModel):
    """Single tongue diagnosis feature."""

    tongue_color: str = Field(default="", description="舌色")
    coating: str = Field(default="", description="舌苔")
    tooth_marks: str = Field(default="", description="齿痕")
    shape: str = Field(default="", description="舌形")


class TongueDiagnosisResponse(BaseModel):
    """Tongue diagnosis response (MULT-03, D-22)."""

    features: TongueFeature = Field(
        default_factory=TongueFeature, description="舌象特征"
    )
    syndromes: list[str] = Field(default_factory=list, description="映射的中医证型")
    disclaimer: str = Field(
        default="仅供参考，不作为诊断依据",
        description="免责声明（必须显示，不可关闭）",
    )
    source: Literal["vlm"] = "vlm"
    citations: list[SourceCitation] = Field(
        default_factory=list, description="来源引用"
    )
