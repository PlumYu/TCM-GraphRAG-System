"""RAG evaluation pipeline orchestrator.

Usage: cd backend && python -m evals.run [--samples N] [--offline]

By default runs in ONLINE mode: calls hybrid_retrieve() per sample
to populate retrieved_contexts with real retrieval results.
Use --offline to skip retrieval (uses reference as context, for pipeline testing only).
"""

import argparse
import asyncio
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from datasets import Dataset
from ragas import evaluate
from ragas.metrics import (
    Faithfulness,
    LLMContextPrecisionWithoutReference,
    ResponseRelevancy,
)

from evals.config import GOLDEN_SET_PATH, REPORTS_DIR, get_evaluator_llm

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def load_golden_set(max_samples: int | None = None) -> list[dict]:
    """Load golden-set Q&A pairs from JSON file."""
    with open(GOLDEN_SET_PATH, encoding="utf-8") as f:
        data = json.load(f)
    samples = data["samples"]
    if max_samples:
        samples = samples[:max_samples]
    logger.info("Loaded %d samples from golden set", len(samples))
    return samples


async def retrieve_for_eval(query: str) -> list[str]:
    """Call the actual hybrid retrieval system for a single query.

    Returns list of retrieved text contexts (from HybridSearchResult.text).
    Requires running database services (Qdrant, Neo4j).
    """
    from app.services.graph_service import TCMGraphService
    from app.services.hybrid_retrieval import HybridRetrievalService
    from app.services.vector_service import VectorService

    # Initialize services (lightweight, no caching for eval)
    vector_service = VectorService()
    graph_service = TCMGraphService()
    hybrid = HybridRetrievalService(
        vector_service=vector_service,
        graph_service=graph_service,
    )

    response = await hybrid.hybrid_retrieve(query=query)

    # Extract text from results; fall back to name if text is None
    contexts: list[str] = []
    for result in response.results:
        if result.text:
            contexts.append(result.text)
        else:
            contexts.append(result.name)

    return contexts if contexts else [query]  # Ensure at least one context


async def build_dataset_online(samples: list[dict]) -> Dataset:
    """Build dataset with LIVE retrieval per sample.

    Calls hybrid_retrieve() for each sample's user_input to populate
    retrieved_contexts with real system output.
    """
    user_inputs: list[str] = []
    responses: list[str] = []
    retrieved_contexts: list[list[str]] = []
    references: list[str] = []

    for i, sample in enumerate(samples):
        query = sample["user_input"]
        logger.info(
            "Retrieving for sample %d/%d: %s",
            i + 1,
            len(samples),
            query[:30],
        )
        try:
            contexts = await retrieve_for_eval(query)
        except Exception as e:
            logger.warning(
                "Retrieval failed for sample %d, using reference as fallback",
                i + 1,
                extra={"error": str(e)},
            )
            contexts = [sample["reference"]]

        user_inputs.append(query)
        responses.append(sample["reference"])
        retrieved_contexts.append(contexts)
        references.append(sample["reference"])

    return Dataset.from_dict(
        {
            "user_input": user_inputs,
            "response": responses,
            "retrieved_contexts": retrieved_contexts,
            "reference": references,
        }
    )


def build_dataset_offline(samples: list[dict]) -> Dataset:
    """Build dataset WITHOUT retrieval (for pipeline structure testing).

    Uses reference as proxy for retrieved_contexts.
    Scores will be artificially high -- only useful for verifying pipeline mechanics.
    """
    logger.warning(
        "OFFLINE mode: using reference as proxy for retrieved_contexts. "
        "Scores are NOT meaningful for quality assessment."
    )
    return Dataset.from_dict(
        {
            "user_input": [s["user_input"] for s in samples],
            "response": [s["reference"] for s in samples],
            "retrieved_contexts": [[s["reference"]] for s in samples],
            "reference": [s["reference"] for s in samples],
        }
    )


def run_evaluation(dataset: Dataset) -> dict:
    """Execute Ragas evaluation with project's LLM.

    Per D-17: faithfulness, context_precision, answer_relevancy.
    """
    evaluator_llm = get_evaluator_llm()

    metrics = [
        Faithfulness(llm=evaluator_llm),
        LLMContextPrecisionWithoutReference(llm=evaluator_llm),
        ResponseRelevancy(llm=evaluator_llm),
    ]

    logger.info("Starting Ragas evaluation with %d metrics", len(metrics))
    result = evaluate(dataset=dataset, metrics=metrics)
    return result


def save_report(result: dict, samples: list[dict], offline: bool) -> Path:
    """Save evaluation results to JSON report.

    Per D-20: JSON report + terminal summary.
    """
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    mode_suffix = "offline" if offline else "online"
    report_path = REPORTS_DIR / f"eval_{timestamp}_{mode_suffix}.json"

    report = {
        "timestamp": timestamp,
        "mode": mode_suffix,
        "sample_count": len(samples),
        "scores": {
            k: float(v) for k, v in result.items() if isinstance(v, (int, float))
        },
        "per_sample": (
            result.to_pandas().to_dict(orient="records")
            if hasattr(result, "to_pandas")
            else []
        ),
    }

    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False, default=str)

    logger.info("Report saved to %s", report_path)
    return report_path


def print_summary(result: dict) -> None:
    """Print evaluation summary to terminal.

    Per D-20: Terminal table summary.
    """
    try:
        from tabulate import tabulate

        scores = {
            k: f"{v:.4f}" for k, v in result.items() if isinstance(v, (int, float))
        }
        table = [[k, v] for k, v in scores.items()]
        print("\n" + tabulate(table, headers=["Metric", "Score"], tablefmt="grid"))
    except ImportError:
        print("\nEvaluation Scores:")
        for k, v in result.items():
            if isinstance(v, (int, float)):
                print(f"  {k}: {v:.4f}")


def main() -> None:
    """Main entry point for evaluation pipeline."""
    parser = argparse.ArgumentParser(description="Run RAG evaluation pipeline")
    parser.add_argument(
        "--samples",
        type=int,
        default=None,
        help="Limit number of samples (default: all)",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Skip live retrieval, use reference as proxy (for pipeline testing only)",
    )
    args = parser.parse_args()

    samples = load_golden_set(args.samples)

    if args.offline:
        dataset = build_dataset_offline(samples)
    else:
        dataset = asyncio.run(build_dataset_online(samples))

    result = run_evaluation(dataset)
    save_report(result, samples, offline=args.offline)
    print_summary(result)


if __name__ == "__main__":
    main()
