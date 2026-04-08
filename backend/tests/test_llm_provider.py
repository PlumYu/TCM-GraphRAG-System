"""LLMService 抽象层测试。"""

from pathlib import Path


def test_llm_service_exists():
    """验证 LLMService 可正常导入。"""
    from app.services.llm import LLMService

    assert LLMService is not None


def test_llm_service_provider_configs():
    """验证 LEGACY_PROVIDER_CONFIGS 包含预期的供应商（已从 LLMService 迁移到 model_pool）。"""
    from app.services.model_pool import LEGACY_PROVIDER_CONFIGS

    assert "qwen" in LEGACY_PROVIDER_CONFIGS
    assert "glm" in LEGACY_PROVIDER_CONFIGS
    assert "deepseek" in LEGACY_PROVIDER_CONFIGS


def test_llm_service_no_module_level_singleton():
    """验证 llm.py 不再导出模块级单例 (D-01 DI)。"""
    import app.services.llm as llm_module

    assert not hasattr(llm_module, "llm_service"), (
        "Module-level singleton 'llm_service' should be removed (D-01)"
    )


def test_no_dashscope_imports():
    """验证 llm.py 中没有直接导入 dashscope。"""
    import ast

    llm_path = Path(__file__).parent.parent / "app" / "services" / "llm.py"
    tree = ast.parse(llm_path.read_text(encoding="utf-8"))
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
