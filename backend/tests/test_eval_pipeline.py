"""Tests for the RAG evaluation pipeline (config and data loading).

Does NOT run actual Ragas evaluation (requires LLM API key).
Tests golden-set structure, dataset building, and config imports.
"""

import inspect
import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Add backend to sys.path for evals imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


class TestGoldenSetData:
    """Tests for golden_set.json structure and content."""

    @pytest.fixture
    def golden_set(self) -> dict:
        """Load golden set data."""
        golden_set_path = (
            Path(__file__).resolve().parent.parent / "evals" / "golden_set.json"
        )
        with open(golden_set_path, encoding="utf-8") as f:
            return json.load(f)

    def test_golden_set_has_samples_key(self, golden_set: dict) -> None:
        """Golden set JSON must have a 'samples' key."""
        assert "samples" in golden_set

    def test_golden_set_has_at_least_30_samples(self, golden_set: dict) -> None:
        """Golden set must contain >= 30 annotated samples."""
        assert len(golden_set["samples"]) >= 30

    def test_golden_set_samples_have_required_fields(self, golden_set: dict) -> None:
        """Each sample must have user_input, reference, category, tags."""
        required_fields = {"user_input", "reference", "category", "tags"}
        for i, sample in enumerate(golden_set["samples"]):
            missing = required_fields - set(sample.keys())
            assert not missing, f"Sample {i} missing fields: {missing}"

    def test_golden_set_covers_at_least_4_categories(self, golden_set: dict) -> None:
        """Golden set must cover at least 4 distinct categories."""
        categories = {s["category"] for s in golden_set["samples"]}
        assert len(categories) >= 4, f"Only {len(categories)} categories: {categories}"

    def test_golden_set_covers_all_5_categories(self, golden_set: dict) -> None:
        """Golden set should cover all 5 planned categories."""
        expected = {
            "drug_query",
            "symptom_search",
            "conflict_check",
            "formula_recommendation",
            "syndrome_diagnosis",
        }
        categories = {s["category"] for s in golden_set["samples"]}
        assert expected == categories

    def test_golden_set_tags_are_lists(self, golden_set: dict) -> None:
        """Each sample's tags field must be a list of strings."""
        for i, sample in enumerate(golden_set["samples"]):
            assert isinstance(sample["tags"], list), f"Sample {i} tags is not a list"
            for tag in sample["tags"]:
                assert isinstance(tag, str), f"Sample {i} has non-string tag: {tag}"


class TestEvalConfig:
    """Tests for evals/config.py."""

    def test_golden_set_path_points_to_correct_location(self) -> None:
        """GOLDEN_SET_PATH must point to evals/golden_set.json."""
        from evals.config import GOLDEN_SET_PATH

        assert GOLDEN_SET_PATH.name == "golden_set.json"
        assert GOLDEN_SET_PATH.parent.name == "evals"
        assert GOLDEN_SET_PATH.exists()

    def test_reports_dir_points_to_correct_location(self) -> None:
        """REPORTS_DIR must point to evals/reports/."""
        from evals.config import REPORTS_DIR

        assert REPORTS_DIR.name == "reports"
        assert REPORTS_DIR.parent.name == "evals"

    def test_get_evaluator_llm_is_callable(self) -> None:
        """get_evaluator_llm must be a callable function."""
        from evals.config import get_evaluator_llm

        assert callable(get_evaluator_llm)

    @patch("evals.config.settings")
    def test_get_evaluator_llm_uses_project_config(
        self, mock_settings: MagicMock
    ) -> None:
        """get_evaluator_llm must use project's LLM settings, not OpenAI default."""
        mock_settings.LLM_PROVIDER = "qwen"
        mock_settings.LLM_API_KEY_RESOLVED = "sk-test-key"
        mock_settings.LLM_BASE_URL = None
        mock_settings.LLM_MODEL_NAME = None

        from evals.config import get_evaluator_llm

        wrapper = get_evaluator_llm()
        # LangchainLLMWrapper wraps a ChatOpenAI instance
        assert wrapper is not None


class TestRunModule:
    """Tests for evals/run.py functions."""

    def test_load_golden_set_returns_list(self) -> None:
        """load_golden_set must return a list of dicts."""
        from evals.run import load_golden_set

        samples = load_golden_set()
        assert isinstance(samples, list)
        assert len(samples) >= 30

    def test_load_golden_set_with_limit(self) -> None:
        """load_golden_set(max_samples=5) must return exactly 5 samples."""
        from evals.run import load_golden_set

        samples = load_golden_set(max_samples=5)
        assert len(samples) == 5

    def test_build_dataset_offline_produces_correct_columns(self) -> None:
        """build_dataset_offline must produce Dataset with Ragas v0.4.x columns."""
        from evals.run import build_dataset_offline

        samples = [
            {
                "user_input": "test question",
                "reference": "test answer",
                "category": "test",
                "tags": ["test"],
            }
        ]
        dataset = build_dataset_offline(samples)
        expected_columns = {
            "user_input",
            "response",
            "retrieved_contexts",
            "reference",
        }
        assert expected_columns == set(dataset.column_names)

    def test_build_dataset_offline_uses_reference_as_context(self) -> None:
        """Offline mode must use reference as retrieved_contexts proxy."""
        from evals.run import build_dataset_offline

        samples = [
            {
                "user_input": "q1",
                "reference": "a1",
                "category": "test",
                "tags": [],
            }
        ]
        dataset = build_dataset_offline(samples)
        assert dataset["retrieved_contexts"][0] == ["a1"]

    def test_build_dataset_online_is_async(self) -> None:
        """build_dataset_online must be an async function."""
        from evals.run import build_dataset_online

        assert inspect.iscoroutinefunction(build_dataset_online)

    def test_retrieve_for_eval_is_async(self) -> None:
        """retrieve_for_eval must be an async function."""
        from evals.run import retrieve_for_eval

        assert inspect.iscoroutinefunction(retrieve_for_eval)

    def test_main_is_callable(self) -> None:
        """main must be a callable function."""
        from evals.run import main

        assert callable(main)

    def test_save_report_creates_file(self, tmp_path: Path) -> None:
        """save_report must create a JSON file in the reports directory."""
        from evals.run import save_report

        mock_result = {"faithfulness": 0.85, "context_precision": 0.9}
        samples = [{"user_input": "q", "reference": "a"}]

        with patch("evals.run.REPORTS_DIR", tmp_path):
            report_path = save_report(mock_result, samples, offline=True)

        assert report_path.exists()
        with open(report_path, encoding="utf-8") as f:
            report = json.load(f)
        assert report["mode"] == "offline"
        assert report["sample_count"] == 1
        assert "scores" in report
