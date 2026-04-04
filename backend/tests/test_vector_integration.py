"""Qdrant 向量存储集成测试。

验证集合存在性与幂等性要求 (RETR-01)。
需要 Qdrant 容器运行 (docker compose up -d qdrant)。
"""

import pytest

from app.services.vector_service import COLLECTIONS, VectorService, stable_point_id


@pytest.fixture(scope="module")
def vector_service():
    """集成测试用 VectorService 实例。

    使用 scope=module 避免重复加载模型。
    """
    service = VectorService()
    yield service
    service.close()


def test_qdrant_collections_exist(vector_service: VectorService) -> None:
    """VectorService.ensure_collections 创建全部三个集合。

    验证 RETR-01：Qdrant 中存在 Drug/Ingredient/Symptom 节点的集合。
    """
    # Ensure collections (idempotent operation)
    vector_service.ensure_collections()

    # Verify all three collections exist
    for collection_name in COLLECTIONS.keys():
        assert vector_service.client.collection_exists(collection_name), (
            f"Collection {collection_name} does not exist"
        )


def test_idempotent_upsert(vector_service: VectorService) -> None:
    """相同 point ID 重复 upsert 不会增加集合计数。

    验证 RETR-01 幂等性：重新运行 embed_to_qdrant.py 不会产生重复向量。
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
