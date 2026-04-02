"""Tests for drug-related tools (TOOL-01, TOOL-02, TOOL-03).

Test scaffolds for verifying tool implementations after Phase 03 Plan 01.
Imports are commented out until drug_tools.py and responses.py exist.
"""

import pytest

# TODO: Uncomment imports after Plan 01 implementation
# from app.tools.drug_tools import (
#     search_drug_by_name,
#     search_drugs_by_symptom,
#     check_drug_conflicts,
# )
# from app.tools.responses import (
#     DrugDetailResponse,
#     DrugsListResponse,
#     ConflictCheckResponse,
# )


@pytest.mark.unit
def test_search_drug_by_name_returns_structured_response():
    """TOOL-01: Returns DrugDetailResponse with neo4j_id.

    After implementation, verify that:
    - Response is DrugDetailResponse (not dict)
    - Response includes neo4j_id field (RETR-04)
    - Response has drug, ingredients, symptoms fields (D-01)
    """
    # Placeholder - will use mock_graph_service after implementation
    pass


@pytest.mark.unit
def test_search_drug_by_name_returns_empty_on_not_found():
    """TOOL-01: Returns empty model (not None) per D-03.

    After implementation, verify that:
    - Unknown drug returns empty DrugDetailResponse
    - Response is NOT None (D-03: empty model pattern)
    """
    pass


@pytest.mark.unit
def test_search_drugs_by_symptom_filters_constitution():
    """TOOL-02: Returns filtered list based on user constitutions.

    After implementation, verify that:
    - Drugs list is filtered by user constitutions (气虚质, 阳虚质)
    - Response is DrugsListResponse with neo4j_id per item (RETR-04)
    - Vector search provides semantic ranking (D-04)
    """
    pass


@pytest.mark.unit
def test_check_drug_conflicts_returns_conflicts():
    """TOOL-03: Returns ConflictCheckResponse with severity.

    After implementation, verify that:
    - Conflicts detected return ConflictCheckResponse
    - has_conflicts=True when conflicts exist
    - conflicts list includes drug pairs and reason (D-01)
    - Response includes neo4j_id for conflict nodes (RETR-04)
    """
    pass


@pytest.mark.unit
def test_check_drug_conflicts_returns_empty_when_safe():
    """TOOL-03: Returns empty conflicts list (not None) per D-03.

    After implementation, verify that:
    - Safe combination returns ConflictCheckResponse with empty list
    - has_conflicts=False
    - Response is NOT None (D-03: empty model pattern)
    """
    pass
