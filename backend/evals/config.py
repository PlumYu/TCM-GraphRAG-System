"""Evaluation pipeline configuration.

Uses project's LLM provider (Qwen/GLM/DeepSeek) for Ragas evaluation,
avoiding the default OpenAI dependency (Pitfall 3 from RESEARCH.md).
"""

import sys
from pathlib import Path

# Add backend to sys.path for app imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from langchain_openai import ChatOpenAI
from ragas.llms import LangchainLLMWrapper

from app.core.config import settings
from app.services.model_pool import LEGACY_PROVIDER_CONFIGS  # noqa: F401

GOLDEN_SET_PATH = Path(__file__).parent / "golden_set.json"
REPORTS_DIR = Path(__file__).parent / "reports"


def get_evaluator_llm() -> LangchainLLMWrapper:
    """Create Ragas-compatible LLM wrapper using project's LLM config.

    Per D-17: Use project's LLM, not OpenAI default.
    Temperature=0 for evaluation consistency.
    """
    provider = settings.LLM_PROVIDER.lower()
    config = LEGACY_PROVIDER_CONFIGS.get(provider, LEGACY_PROVIDER_CONFIGS["qwen"])

    llm = ChatOpenAI(
        api_key=settings.LLM_API_KEY_RESOLVED,
        base_url=settings.LLM_BASE_URL or config["base_url"],
        model=settings.LLM_MODEL_NAME or config["default_model"],
        temperature=0,
    )
    return LangchainLLMWrapper(llm)
