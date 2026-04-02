"""Integration tests for Qdrant vector store.

Validates collection existence and idempotency requirements (RETR-01).
Requires Qdrant container running (docker compose up -d qdrant).
"""

import pytest

from app.services.vector_service import COLLECTIONS, VectorService, stable_point_id


@pytest.fixture(scope="module")
def vector_service():
    """VectorService instance for integration tests.

    Uses scope=module to avoid repeated model loading.
    """
    service = VectorService()
    yield service
    service.close()


def test_qdrant_collections_exist(vector_service: VectorService) -> None:
    """VectorService.ensure_collections creates all three collections.

    Validates RETR-01: Qdrant collections exist for Drug/Ingredient/Symptom nodes.
    """
    # Ensure collections (idempotent operation)
    vector_service.ensure_collections()

    # Verify all three collections exist
    for collection_name in COLLECTIONS.keys():
        assert vector_service.client.collection_exists(collection_name), (
            f"Collection {collection_name} does not exist"
        )


def test_idempotent_upsert(vector_service: VectorService) -> None:
    """Upserting same point ID twice does NOT increase collection count.

    Validates RETR-01 idempotency: re-running embed_to_qdrant.py produces
    no duplicate vectors.
    """
    collection_name = "tcm_drugs"

    # Ensure collection exists
    vector_service.ensure_collections()

    # Get initial count
    initial_count = vector_service.get_collection_count(collection_name)

    # Create a test point with stable ID
    test_name = "test_idempotent_drug"
    test_id = stable_point_id("Drug", test_name)
    test_vector = [0.1] * 1024  # Dummy vector for test
    test_payload = {
        "name": test_name,
        "neo4j_id": -1,  # Test node, not from Neo4j
        "type": "Drug",
    }

    # Upsert twice with same ID
    vector_service.upsert_points(
        collection_name,
        [test_id],
        [test_vector],
        [test_payload],
    )
    count_after_first = vector_service.get_collection_count(collection_name)

    vector_service.upsert_points(
        collection_name,
        [test_id],
        [test_vector],
        [test_payload],
    )
    count_after_second = vector_service.get_collection_count(collection_name)

    # Second upsert should NOT increase count (same ID = update, not insert)
    assert count_after_first == count_after_second, (
        f"Idempotency violated: first upsert={count_after_first}, "
        f"second upsert={count_after_second}"
    )

    # If collection was empty before, first upsert should add exactly 1 point
    if initial_count == 0:
        assert count_after_first == initial_count + 1
