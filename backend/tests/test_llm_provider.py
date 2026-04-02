"""Tests for LLMService abstraction layer."""


def test_llm_service_exists():
    """Verify LLMService can be imported."""
    from app.services.llm import LLMService

    assert LLMService is not None


def test_llm_service_provider_configs():
    """Verify PROVIDER_CONFIGS contains expected providers."""
    from app.services.llm import LLMService

    assert "qwen" in LLMService.PROVIDER_CONFIGS
    assert "glm" in LLMService.PROVIDER_CONFIGS
    assert "deepseek" in LLMService.PROVIDER_CONFIGS


def test_llm_service_singleton():
    """Verify llm_service singleton is exported."""
    from app.services.llm import LLMService, llm_service

    assert llm_service is not None
    assert isinstance(llm_service, LLMService)


def test_no_dashscope_imports():
    """Verify no dashscope direct imports in llm.py."""
    import ast

    with open("app/services/llm.py", "r") as f:
        tree = ast.parse(f.read())
    imports = [
        node.names[0].name for node in ast.walk(tree) if isinstance(node, ast.Import)
    ]
    from_imports = [
        node.module
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module
    ]
    all_imports = imports + from_imports
    assert "dashscope" not in all_imports
