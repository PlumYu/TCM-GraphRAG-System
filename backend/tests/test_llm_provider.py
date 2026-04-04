"""LLMService 抽象层测试。"""


def test_llm_service_exists():
    """验证 LLMService 可正常导入。"""
    from app.services.llm import LLMService

    assert LLMService is not None


def test_llm_service_provider_configs():
    """验证 PROVIDER_CONFIGS 包含预期的供应商。"""
    from app.services.llm import LLMService

    assert "qwen" in LLMService.PROVIDER_CONFIGS
    assert "glm" in LLMService.PROVIDER_CONFIGS
    assert "deepseek" in LLMService.PROVIDER_CONFIGS


def test_llm_service_singleton():
    """验证 llm_service 单例已导出。"""
    from app.services.llm import LLMService, llm_service

    assert llm_service is not None
    assert isinstance(llm_service, LLMService)


def test_no_dashscope_imports():
    """验证 llm.py 中没有直接导入 dashscope。"""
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
