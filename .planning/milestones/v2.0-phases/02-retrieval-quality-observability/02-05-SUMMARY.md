---
phase: 02-retrieval-quality-observability
plan: 05
subsystem: testing
tags: [ragas, evaluation, golden-set, rag-quality, metrics]

# Dependency graph
requires:
  - phase: 02-01
    provides: HybridSearchResult.text field for cross-encoder reranking and eval context extraction
provides:
  - Ragas-based RAG evaluation pipeline (evals/)
  - 32-sample golden-set across 5 TCM categories
  - Online mode with live hybrid_retrieve() per sample
  - Offline mode for pipeline structure testing
  - JSON report output with terminal table summary
affects: [03-data-pipeline, 04-multimodal]

# Tech tracking
tech-stack:
  added: [ragas>=0.4.0, datasets>=2.0.0, tabulate>=0.9.0]
  patterns: [optional-dependency-group, eval-separation-from-app, LangchainLLMWrapper-for-ragas]

key-files:
  created:
    - backend/evals/__init__.py
    - backend/evals/__main__.py
    - backend/evals/config.py
    - backend/evals/run.py
    - backend/evals/golden_set.json
    - backend/evals/reports/.gitkeep
    - backend/tests/test_eval_pipeline.py
  modified:
    - backend/pyproject.toml

key-decisions:
  - "Use LangchainLLMWrapper to wrap project's ChatOpenAI for Ragas evaluation (avoids OpenAI default)"
  - "Online mode calls actual hybrid_retrieve() per sample; offline mode uses reference as context proxy"
  - "32 hand-annotated samples covering 5 categories: drug_query, symptom_search, conflict_check, formula_recommendation, syndrome_diagnosis"

patterns-established:
  - "Eval pipeline isolated in evals/ directory, separate from backend/app/"
  - "Optional dependencies declared via [project.optional-dependencies] eval group"

requirements-completed: [EVAL-01]

# Metrics
duration: 6min
completed: 2026-04-05
---

# Phase 02 Plan 05: RAG Evaluation Pipeline Summary

**Ragas-based RAG eval pipeline with 32-sample golden-set, online/offline retrieval modes, and JSON report output using project's LLM config**

## Performance

- **Duration:** 6 min
- **Started:** 2026-04-04T18:26:59Z
- **Completed:** 2026-04-04T18:33:15Z
- **Tasks:** 2
- **Files modified:** 8

## Accomplishments
- Created golden-set dataset with 32 annotated Q&A pairs across 5 TCM categories (drug_query, symptom_search, conflict_check, formula_recommendation, syndrome_diagnosis)
- Built evaluation pipeline using Ragas v0.4.x with Faithfulness, ContextPrecision, and ResponseRelevancy metrics
- Online mode calls actual hybrid_retrieve() per sample for real retrieval quality assessment
- 18 tests covering golden-set structure, config imports, and pipeline structure

## Task Commits

Each task was committed atomically:

1. **Task 1: Add eval dependencies and create golden-set dataset** - `6c8e3ae` (feat)
2. **Task 2: Create evaluation config and run script with live retrieval** - `07cdaec` (feat)

## Files Created/Modified
- `backend/pyproject.toml` - Added eval optional dependency group (ragas, datasets, tabulate)
- `backend/evals/__init__.py` - Package marker
- `backend/evals/__main__.py` - Entry point for `python -m evals.run`
- `backend/evals/config.py` - Ragas LLM wrapper using project's Qwen/GLM/DeepSeek config
- `backend/evals/run.py` - Evaluation orchestrator with online (live retrieval) and offline modes
- `backend/evals/golden_set.json` - 32 annotated Q&A pairs across 5 categories
- `backend/evals/reports/.gitkeep` - Report output directory
- `backend/tests/test_eval_pipeline.py` - 18 tests for eval pipeline structure and data

## Decisions Made
- Used LangchainLLMWrapper to wrap project's ChatOpenAI for Ragas evaluation, avoiding OpenAI default dependency (D-17)
- Online mode instantiates fresh VectorService/TCMGraphService/HybridRetrievalService per query for eval isolation
- Reference field doubles as response in eval dataset since no LLM generation step in eval pipeline
- Used LLMContextPrecisionWithoutReference metric since context precision without reference is more realistic

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- Windows GBK encoding issue when reading JSON with Chinese characters - fixed by specifying `encoding="utf-8"` in all file open calls
- `.env` file needed for tests due to `conftest.py` importing `Settings()` at module level - used `.env.example` as template

## Known Stubs

None - all pipeline components are fully wired.

## User Setup Required

To run the evaluation pipeline:
1. Install eval dependencies: `cd backend && uv pip install -e ".[eval]"`
2. Ensure database services are running (Qdrant, Neo4j) for online mode
3. Run: `cd backend && python -m evals.run` (online) or `python -m evals.run --offline` (pipeline test)

## Next Phase Readiness
- Evaluation pipeline ready to establish quality baselines
- Golden-set can be expanded with more samples as needed
- Report output enables tracking quality improvements across phases

## Self-Check: PASSED

All 7 created files verified present. Both commit hashes (6c8e3ae, 07cdaec) found in git log.

---
*Phase: 02-retrieval-quality-observability*
*Completed: 2026-04-05*
