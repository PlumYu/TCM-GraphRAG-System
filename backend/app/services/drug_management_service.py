"""Drug management service with three-database sync (KNOW-04).

Handles create/update/delete of drug entries across MySQL (Tortoise ORM),
Neo4j (knowledge graph), and Qdrant (vector index), with sync_status tracking
for partial failure visibility.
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
    """Three-database drug CRUD with sync tracking."""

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
        """Concatenate drug fields into embedding text for Qdrant."""
        parts = [drug.name, drug.ingredients, drug.functions]
        if drug.character:
            parts.append(drug.character)
        if drug.adverse_reactions:
            parts.append(drug.adverse_reactions)
        if drug.precautions:
            parts.append(drug.precautions)
        return " ".join(parts)

    async def create_drug(self, data: DrugCreateRequest) -> tuple[Drug, str]:
        """Create drug in MySQL, Neo4j, and Qdrant.

        Returns (drug, sync_status) where sync_status is one of:
        "synced", "neo4j_failed", "qdrant_failed", "partial".
        """
        sync_status = "synced"

        # Step 1: MySQL via Tortoise ORM
        drug = await Drug.create(
            name=data.name,
            ingredients=data.ingredients,
            functions=data.functions,
            character=data.character,
            specification=data.specification,
            adverse_reactions=data.adverse_reactions,
            precautions=data.precautions,
        )

        # Step 2: Neo4j -- MERGE drug node + relationships
        neo4j_id = -1
        try:
            with self.graph_service.driver.session() as session:
                result = session.run(
                    "MERGE (d:Drug {name: $name}) "
                    "SET d.ingredients = $ingredients, "
                    "d.functions = $functions "
                    "RETURN id(d) AS neo4j_id",
                    name=drug.name,
                    ingredients=drug.ingredients,
                    functions=drug.functions,
                )
                record = result.single()
                neo4j_id = record["neo4j_id"] if record else -1

                # Create symptom relationships
                for symptom in data.symptoms:
                    session.run(
                        "MATCH (d:Drug {name: $drug_name}) "
                        "MERGE (s:Symptom {name: $symptom_name}) "
                        "MERGE (d)-[:TREATS]->(s)",
                        drug_name=drug.name,
                        symptom_name=symptom,
                    )
                # Create ingredient relationships
                for ing in data.ingredient_names:
                    session.run(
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

        # Step 3: Qdrant -- embed and upsert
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

        # Step 4: Cache invalidation
        await self._invalidate_cache()

        return drug, sync_status

    async def update_drug(
        self, drug_id: int, data: DrugUpdateRequest
    ) -> tuple[Drug, str]:
        """Update drug across all three databases.

        Returns (drug, sync_status). Raises ValueError if drug not found.
        """
        drug = await Drug.get_or_none(id=drug_id)
        if drug is None:
            raise ValueError(f"Drug with id={drug_id} not found")

        sync_status = "synced"

        # Step 1: Update MySQL -- only non-None fields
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

        # Step 2: Neo4j -- MERGE by name, update properties
        try:
            with self.graph_service.driver.session() as session:
                session.run(
                    "MERGE (d:Drug {name: $name}) "
                    "SET d.ingredients = $ingredients, "
                    "d.functions = $functions",
                    name=drug.name,
                    ingredients=drug.ingredients,
                    functions=drug.functions,
                )
                # Update symptom relationships if provided
                if data.symptoms is not None:
                    # Remove old TREATS relationships
                    session.run(
                        "MATCH (d:Drug {name: $name})-[r:TREATS]->() DELETE r",
                        name=drug.name,
                    )
                    for symptom in data.symptoms:
                        session.run(
                            "MATCH (d:Drug {name: $drug_name}) "
                            "MERGE (s:Symptom {name: $symptom_name}) "
                            "MERGE (d)-[:TREATS]->(s)",
                            drug_name=drug.name,
                            symptom_name=symptom,
                        )
                # Update ingredient relationships if provided
                if data.ingredient_names is not None:
                    session.run(
                        "MATCH (d:Drug {name: $name})-[r:CONTAINS]->() DELETE r",
                        name=drug.name,
                    )
                    for ing in data.ingredient_names:
                        session.run(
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

        # Step 3: Re-embed and upsert to Qdrant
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

        # Step 4: Cache invalidation
        await self._invalidate_cache()

        return drug, sync_status

    async def delete_drug(self, drug_id: int) -> str:
        """Delete drug from Qdrant, Neo4j, then MySQL.

        Returns sync_status. Raises ValueError if drug not found.
        """
        drug = await Drug.get_or_none(id=drug_id)
        if drug is None:
            raise ValueError(f"Drug with id={drug_id} not found")

        sync_status = "synced"

        # Step 1: Delete from Qdrant first (prevent orphaned vectors)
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

        # Step 2: Delete from Neo4j (DETACH DELETE removes node + all edges)
        try:
            with self.graph_service.driver.session() as session:
                session.run(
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

        # Step 3: Delete from MySQL
        await drug.delete()

        # Step 4: Cache invalidation
        await self._invalidate_cache()

        return sync_status

    async def _invalidate_cache(self) -> None:
        """Invalidate retrieval cache after drug data changes."""
        if self.cache_service is not None:
            try:
                await self.cache_service.invalidate_collection("tcm_drugs")
            except Exception as e:
                logger.warning(
                    "Cache invalidation failed",
                    extra={"error": str(e)},
                )
