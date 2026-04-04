"""Mock fixtures for TCM-GraphRAG service tests.

Provides predictable mock responses for:
- TCMGraphService (Neo4j knowledge graph)
- VectorService (Qdrant vector search)
- User model (Tortoise ORM)
"""

from unittest.mock import MagicMock

import pytest


@pytest.fixture
def mock_graph_service():
    """Mock TCMGraphService with predictable responses.

    Simulates Neo4j knowledge graph responses for:
    - get_drug_details: Drug lookup with ingredients and symptoms
    - find_drugs_by_symptom: Drug search by symptom
    - detect_conflicts_in_text: Contradiction detection (十八反/十九畏)
    """
    service = MagicMock()

    # get_drug_details responses
    def mock_get_drug_details(drug_name: str) -> dict | None:
        drug_responses = {
            "人参": {
                "drug": "人参",
                "ingredients": ["人参皂苷", "人参多糖"],
                "symptoms": ["气虚", "脾虚", "肺虚"],
                "neo4j_id": 123,
            },
            "黄芪": {
                "drug": "黄芪",
                "ingredients": ["黄芪多糖", "黄芪甲苷"],
                "symptoms": ["气虚", "脾虚", "自汗"],
                "neo4j_id": 124,
            },
            "藜芦": {
                "drug": "藜芦",
                "ingredients": ["藜芦碱"],
                "symptoms": ["痰涎壅盛"],
                "neo4j_id": 125,
            },
        }
        return drug_responses.get(drug_name, None)

    service.get_drug_details.side_effect = mock_get_drug_details

    # find_drugs_by_symptom responses
    def mock_find_drugs_by_symptom(
        symptom_name: str,
    ) -> list[dict[str, str | int]]:
        symptom_responses: dict[str, list[dict[str, str | int]]] = {
            "脾虚": [
                {"drug_name": "人参", "neo4j_id": 123},
                {"drug_name": "黄芪", "neo4j_id": 124},
                {"drug_name": "白术", "neo4j_id": 126},
                {"drug_name": "茯苓", "neo4j_id": 127},
            ],
            "气虚": [
                {"drug_name": "人参", "neo4j_id": 123},
                {"drug_name": "黄芪", "neo4j_id": 124},
                {"drug_name": "西洋参", "neo4j_id": 128},
            ],
            "血虚": [
                {"drug_name": "当归", "neo4j_id": 129},
                {"drug_name": "熟地黄", "neo4j_id": 130},
                {"drug_name": "阿胶", "neo4j_id": 131},
            ],
        }
        return symptom_responses.get(symptom_name, [])

    service.find_drugs_by_symptom.side_effect = mock_find_drugs_by_symptom

    # detect_conflicts_in_text responses
    def mock_detect_conflicts_in_text(user_text: str) -> list[dict]:
        # Simulate conflict detection (十八反: 人参反藜芦)
        if "人参" in user_text and "藜芦" in user_text:
            return [
                {
                    "drugs": ("人参", "藜芦"),
                    "type": "CRITICAL",
                    "reason": "十八反：人参反藜芦",
                }
            ]
        if "甘草" in user_text and "甘遂" in user_text:
            return [
                {
                    "drugs": ("甘草", "甘遂"),
                    "type": "CRITICAL",
                    "reason": "十八反：甘草反甘遂",
                }
            ]
        return []

    service.detect_conflicts_in_text.side_effect = mock_detect_conflicts_in_text

    return service


@pytest.fixture
def mock_vector_service():
    """Mock VectorService with predictable responses.

    Simulates Qdrant vector search responses for semantic drug search.
    """
    service = MagicMock()

    def mock_search(collection_name: str, query: str, limit: int = 10) -> list[dict]:
        # Simulate semantic search responses
        if collection_name == "tcm_drugs":
            if "补气" in query:
                return [
                    {
                        "id": 123,
                        "score": 0.85,
                        "payload": {"name": "人参", "neo4j_id": 123},
                    },
                    {
                        "id": 124,
                        "score": 0.82,
                        "payload": {"name": "黄芪", "neo4j_id": 124},
                    },
                ]
            if "人参" in query:
                return [
                    {
                        "id": 123,
                        "score": 0.95,
                        "payload": {"name": "人参", "neo4j_id": 123},
                    }
                ]
        if collection_name == "tcm_symptoms":
            if "脾虚" in query:
                return [
                    {
                        "id": 301,
                        "score": 0.90,
                        "payload": {"name": "脾虚", "neo4j_id": 301},
                    }
                ]
        return []

    service.search.side_effect = mock_search

    return service


@pytest.fixture
def mock_user():
    """Mock User model with TCM constitution profile.

    Provides a user with:
    - id=1
    - constitutions=["气虚质", "阳虚质"]
    """
    user = MagicMock()
    user.id = 1
    user.username = "test_user"
    user.email = "test@example.com"
    user.constitutions = ["气虚质", "阳虚质"]
    user.gender = "男"
    user.is_active = True
    user.is_superuser = False
    return user
