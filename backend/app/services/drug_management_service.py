"""中药管理服务：三库同步 CRUD（KNOW-04）。

负责中药条目在 MySQL（Tortoise ORM）、Neo4j（知识图谱）、Qdrant（向量索引）
三个数据库间的创建/更新/删除操作，通过 sync_status 追踪同步状态以暴露部分失败。
"""

from __future__ import annotations

import logging

from app.models.drug import Drug
from app.schemas.admin import DrugCreateRequest, DrugUpdateRequest
from app.services.cache_service import CacheService
from app.services.graph_service import TCMGraphService
from app.services.vector_service import VectorService, stable_point_id

logger = logging.getLogger(__name__)


class DrugManagementService:
    """三库中药 CRUD 服务，支持同步状态追踪。"""

    def __init__(
        self,
        graph_service: TCMGraphService,
        vector_service: VectorService,
        cache_service: CacheService | None,
    ) -> None:
        self.graph_service = graph_service
        self.vector_service = vector_service
        self.cache_service = cache_service

    def _build_drug_text(self, drug: Drug) -> str:
        """拼接中药字段为 Qdrant 嵌入文本。"""
        parts = [drug.name, drug.ingredients, drug.functions]
        if drug.character:
            parts.append(drug.character)
        if drug.adverse_reactions:
            parts.append(drug.adverse_reactions)
        if drug.precautions:
            parts.append(drug.precautions)
        return " ".join(parts)

    async def create_drug(self, data: DrugCreateRequest) -> tuple[Drug, str]:
        """在 MySQL、Neo4j、Qdrant 中创建中药条目。

        返回 (drug, sync_status)，sync_status 取值：
        "synced" / "neo4j_failed" / "qdrant_failed" / "partial"。
        """
        sync_status = "synced"

        # 第一步：写入 MySQL
        drug = await Drug.create(
            name=data.name,
            ingredients=data.ingredients,
            functions=data.functions,
            character=data.character,
            specification=data.specification,
            adverse_reactions=data.adverse_reactions,
            precautions=data.precautions,
        )

        # 第二步：Neo4j -- MERGE 药物节点 + 关系
        neo4j_id = -1
        try:
            async with self.graph_service.driver.session() as session:
                result = await session.run(
                    "MERGE (d:Drug {name: $name}) "
                    "SET d.ingredients = $ingredients, "
                    "d.functions = $functions "
                    "RETURN id(d) AS neo4j_id",
                    name=drug.name,
                    ingredients=drug.ingredients,
                    functions=drug.functions,
                )
                record = await result.single()
                neo4j_id = record["neo4j_id"] if record else -1

                # 创建症状关系
                for symptom in data.symptoms:
                    await session.run(
                        "MATCH (d:Drug {name: $drug_name}) "
                        "MERGE (s:Symptom {name: $symptom_name}) "
                        "MERGE (d)-[:TREATS]->(s)",
                        drug_name=drug.name,
                        symptom_name=symptom,
                    )
                # 创建成分关系
                for ing in data.ingredient_names:
                    await session.run(
                        "MATCH (d:Drug {name: $drug_name}) "
                        "MERGE (i:Ingredient {name: $ing_name}) "
                        "MERGE (d)-[:CONTAINS]->(i)",
                        drug_name=drug.name,
                        ing_name=ing,
                    )
        except Exception as e:
            logger.error(
                "Neo4j sync failed for new drug",
                extra={"drug_id": drug.id, "error": str(e)},
            )
            sync_status = "neo4j_failed"

        # 第三步：Qdrant -- 嵌入并写入向量
        try:
            text = self._build_drug_text(drug)
            vectors = self.vector_service.embed_texts([text])
            point_id = stable_point_id("Drug", drug.name)
            self.vector_service.upsert_points(
                "tcm_drugs",
                [point_id],
                vectors,
                [{"name": drug.name, "neo4j_id": neo4j_id, "type": "Drug"}],
            )
        except Exception as e:
            logger.error(
                "Qdrant sync failed for new drug",
                extra={"drug_id": drug.id, "error": str(e)},
            )
            if sync_status == "synced":
                sync_status = "qdrant_failed"
            else:
                sync_status = "partial"

        # 第四步：缓存失效
        await self._invalidate_cache()

        return drug, sync_status

    async def update_drug(
        self, drug_id: int, data: DrugUpdateRequest
    ) -> tuple[Drug, str]:
        """更新三库中的中药条目。

        返回 (drug, sync_status)。未找到时抛出 ValueError。
        """
        drug = await Drug.get_or_none(id=drug_id)
        if drug is None:
            raise ValueError(f"Drug with id={drug_id} not found")

        sync_status = "synced"

        # 第一步：更新 MySQL -- 仅更新非 None 字段
        update_fields: list[str] = []
        for field_name in (
            "name",
            "ingredients",
            "functions",
            "character",
            "specification",
            "adverse_reactions",
            "precautions",
        ):
            value = getattr(data, field_name, None)
            if value is not None:
                setattr(drug, field_name, value)
                update_fields.append(field_name)

        if update_fields:
            await drug.save(update_fields=update_fields)

        # 第二步：Neo4j -- 按名称 MERGE 并更新属性
        try:
            async with self.graph_service.driver.session() as session:
                await session.run(
                    "MERGE (d:Drug {name: $name}) "
                    "SET d.ingredients = $ingredients, "
                    "d.functions = $functions",
                    name=drug.name,
                    ingredients=drug.ingredients,
                    functions=drug.functions,
                )
                # 更新症状关系（如提供）
                if data.symptoms is not None:
                    # 删除旧的 TREATS 关系
                    await session.run(
                        "MATCH (d:Drug {name: $name})-[r:TREATS]->() DELETE r",
                        name=drug.name,
                    )
                    for symptom in data.symptoms:
                        await session.run(
                            "MATCH (d:Drug {name: $drug_name}) "
                            "MERGE (s:Symptom {name: $symptom_name}) "
                            "MERGE (d)-[:TREATS]->(s)",
                            drug_name=drug.name,
                            symptom_name=symptom,
                        )
                # 更新成分关系（如提供）
                if data.ingredient_names is not None:
                    await session.run(
                        "MATCH (d:Drug {name: $name})-[r:CONTAINS]->() DELETE r",
                        name=drug.name,
                    )
                    for ing in data.ingredient_names:
                        await session.run(
                            "MATCH (d:Drug {name: $drug_name}) "
                            "MERGE (i:Ingredient {name: $ing_name}) "
                            "MERGE (d)-[:CONTAINS]->(i)",
                            drug_name=drug.name,
                            ing_name=ing,
                        )
        except Exception as e:
            logger.error(
                "Neo4j sync failed for drug update",
                extra={"drug_id": drug.id, "error": str(e)},
            )
            sync_status = "neo4j_failed"

        # 第三步：重新嵌入并更新 Qdrant
        try:
            text = self._build_drug_text(drug)
            vectors = self.vector_service.embed_texts([text])
            point_id = stable_point_id("Drug", drug.name)
            self.vector_service.upsert_points(
                "tcm_drugs",
                [point_id],
                vectors,
                [{"name": drug.name, "type": "Drug"}],
            )
        except Exception as e:
            logger.error(
                "Qdrant sync failed for drug update",
                extra={"drug_id": drug.id, "error": str(e)},
            )
            if sync_status == "synced":
                sync_status = "qdrant_failed"
            else:
                sync_status = "partial"

        # 第四步：缓存失效
        await self._invalidate_cache()

        return drug, sync_status

    async def delete_drug(self, drug_id: int) -> str:
        """按 Qdrant -> Neo4j -> MySQL 顺序删除中药条目。

        返回 sync_status。未找到时抛出 ValueError。
        """
        drug = await Drug.get_or_none(id=drug_id)
        if drug is None:
            raise ValueError(f"Drug with id={drug_id} not found")

        sync_status = "synced"

        # 第一步：先删 Qdrant（防止孤立向量）
        try:
            from qdrant_client.models import PointIdsList

            point_id = stable_point_id("Drug", drug.name)
            self.vector_service.client.delete(
                collection_name="tcm_drugs",
                points_selector=PointIdsList(points=[point_id]),
            )
        except Exception as e:
            logger.error(
                "Qdrant delete failed for drug",
                extra={"drug_id": drug.id, "error": str(e)},
            )
            sync_status = "qdrant_failed"

        # 第二步：删除 Neo4j 节点（DETACH DELETE 同时删除所有边）
        try:
            async with self.graph_service.driver.session() as session:
                await session.run(
                    "MATCH (d:Drug {name: $name}) DETACH DELETE d",
                    name=drug.name,
                )
        except Exception as e:
            logger.error(
                "Neo4j delete failed for drug",
                extra={"drug_id": drug.id, "error": str(e)},
            )
            if sync_status == "synced":
                sync_status = "neo4j_failed"
            else:
                sync_status = "partial"

        # 第三步：删除 MySQL 记录
        await drug.delete()

        # 第四步：缓存失效
        await self._invalidate_cache()

        return sync_status

    async def _invalidate_cache(self) -> None:
        """中药数据变更后清除检索缓存。"""
        if self.cache_service is not None:
            try:
                await self.cache_service.invalidate_collection("tcm_drugs")
            except Exception as e:
                logger.warning(
                    "Cache invalidation failed",
                    extra={"error": str(e)},
                )
