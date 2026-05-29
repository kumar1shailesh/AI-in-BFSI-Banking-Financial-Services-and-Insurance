from __future__ import annotations

from bfsi_ai.config import llm_settings, settings
from bfsi_ai.plugins.base import LLMPlugin
from bfsi_ai.plugins.registry import register_plugin


class OllamaLLMPlugin(LLMPlugin):
    """Open-source LLM provider via a local Ollama server.

    Defaults to llama3.1:8b, configurable in `configs/default.yaml::llm.ollama`.
    The plugin lazy-imports `httpx` so the module is safe to import even when
    httpx is not installed.
    """

    name = "ollama"

    def __init__(self) -> None:
        cfg = llm_settings("ollama")
        self.base_url = (cfg.get("base_url") or settings.ollama_base_url).rstrip("/")
        self.model = cfg.get("model") or "llama3.1:8b"
        self.temperature = float(cfg.get("temperature", 0.2))
        self.timeout = float(cfg.get("timeout_seconds", 60))

    def generate(self, prompt: str, system: str | None = None) -> str:
        import httpx  # lazy

        body = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": self.temperature},
        }
        if system:
            body["system"] = system
        try:
            r = httpx.post(f"{self.base_url}/api/generate", json=body, timeout=self.timeout)
            r.raise_for_status()
            data = r.json()
            return str(data.get("response", "")).strip()
        except Exception as exc:
            return f"[ollama-error] {exc.__class__.__name__}: {exc}"


register_plugin("llm", "ollama", OllamaLLMPlugin)
