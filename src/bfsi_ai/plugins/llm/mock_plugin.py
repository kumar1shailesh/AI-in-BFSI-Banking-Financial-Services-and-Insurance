from __future__ import annotations

from bfsi_ai.plugins.base import LLMPlugin
from bfsi_ai.plugins.registry import register_plugin


class MockLLMPlugin(LLMPlugin):
    """Deterministic LLM used for tests and offline demos.

    Returns a short, structured echo of the prompt so engines can assert
    that the right context was passed in without needing a live model.
    """

    name = "mock"

    def generate(self, prompt: str, system: str | None = None) -> str:
        head = prompt.strip().splitlines()[0][:120] if prompt.strip() else "(empty)"
        return f"[mock-llm] system={(system or '')[:40]!r} prompt={head!r}"


register_plugin("llm", "mock", MockLLMPlugin)
