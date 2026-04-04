"""Service registry for agent tools (D-01 DI, Pitfall 2 workaround).

Lifespan populates the registry via register_services().
Tool functions access services via get_service() at call time.
"""

from typing import Any

_service_registry: dict[str, Any] = {}


def register_services(services: dict[str, Any]) -> None:
    """Populate service registry during lifespan. Called from main.py."""
    _service_registry.update(services)


def get_service(name: str) -> Any:
    """Get a service from the registry. Used by tool functions."""
    if name not in _service_registry:
        raise RuntimeError(
            f"Service '{name}' not registered. Is the app lifespan running?"
        )
    return _service_registry[name]
