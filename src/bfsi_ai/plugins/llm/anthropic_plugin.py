from __future__ import annotations

from bfsi_ai.config import llm_settings, settings
from bfsi_ai.plugins.base import LLMPlugin
from bfsi_ai.plugins.registry import register_plugin


class AnthropicLLMPlugin(LLMPlugin):
    name = "anthropic"

    def __init__(self) -> None:
        cfg = llm_settings("anthropic")
        self.model = cfg.get("model") or "claude-sonnet-4-5"
        self.temperature = float(cfg.get("temperature", 0.2))
        self.api_key = settings.anthropic_api_key

    def generate(self, prompt: str, system: str | None = None) -> str:
        if not self.api_key:
            return "[anthropic-error] ANTHROPIC_API_KEY is not set"
        try:
            from anthropic import Anthropic  # lazy
        except ImportError:
            return "[anthropic-error] anthropic package not installed"

        client = Anthropic(api_key=self.api_key)
        try:
            resp = client.messages.create(
                model=self.model,
                max_tokens=1024,
                temperature=self.temperature,
                system=system or "",
                messages=[{"role": "user", "content": prompt}],
            )
            blocks = [b.text for b in resp.content if hasattr(b, "text")]
            return ("".join(blocks)).strip()
        except Exception as exc:
            return f"[anthropic-error] {exc.__class__.__name__}: {exc}"


register_plugin("llm", "anthropic", AnthropicLLMPlugin)
