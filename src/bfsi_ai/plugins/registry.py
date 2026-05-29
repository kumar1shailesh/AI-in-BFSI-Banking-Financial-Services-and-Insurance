from __future__ import annotations

import importlib
import pkgutil
from typing import Any

_REGISTRY: dict[str, dict[str, type]] = {
    "llm": {},
    "data": {},
    "notification": {},
    "risk": {},
}

_DISCOVERED = False


def register_plugin(category: str, name: str, cls: type) -> None:
    if category not in _REGISTRY:
        raise ValueError(f"unknown plugin category: {category}")
    _REGISTRY[category][name] = cls


def _discover() -> None:
    """Walk plugin sub-packages and import each module so any
    `register_plugin(...)` calls at import time are executed."""
    global _DISCOVERED
    if _DISCOVERED:
        return
    from bfsi_ai import plugins as pkg

    for category in _REGISTRY:
        try:
            sub = importlib.import_module(f"{pkg.__name__}.{category}")
        except ModuleNotFoundError:
            continue
        for _, modname, _ in pkgutil.iter_modules(sub.__path__):
            importlib.import_module(f"{sub.__name__}.{modname}")
    _DISCOVERED = True


def list_plugins(category: str) -> list[str]:
    _discover()
    return sorted(_REGISTRY.get(category, {}).keys())


def get_plugin(category: str, name: str, **kwargs: Any):
    """Instantiate a plugin by category + name."""
    _discover()
    if category not in _REGISTRY:
        raise ValueError(f"unknown plugin category: {category}")
    cls = _REGISTRY[category].get(name)
    if not cls:
        raise LookupError(
            f"no '{name}' plugin in '{category}'. "
            f"Known: {sorted(_REGISTRY[category].keys())}"
        )
    return cls(**kwargs)
