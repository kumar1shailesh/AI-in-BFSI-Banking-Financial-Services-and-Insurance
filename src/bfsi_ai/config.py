from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    bfsi_api_key: str | None = None
    bfsi_config_path: str = str(REPO_ROOT / "configs" / "default.yaml")

    host: str = "127.0.0.1"
    port: int = 8100
    disable_auth: bool = False

    ollama_base_url: str = "http://localhost:11434"
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    webhook_url: str | None = None
    slack_webhook_url: str | None = None


settings = Settings()


@lru_cache(maxsize=1)
def load_main_config() -> dict[str, Any]:
    path = Path(settings.bfsi_config_path)
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    return data if isinstance(data, dict) else {}


def _load_yaml(name: str) -> dict[str, Any]:
    path = REPO_ROOT / "configs" / name
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    return data if isinstance(data, dict) else {}


@lru_cache(maxsize=1)
def load_fraud_rules() -> dict[str, Any]:
    return _load_yaml("fraud_rules.yaml")


@lru_cache(maxsize=1)
def load_emi_rules() -> dict[str, Any]:
    return _load_yaml("emi_rules.yaml")


@lru_cache(maxsize=1)
def load_compliance() -> dict[str, Any]:
    return _load_yaml("compliance.yaml")


def selected_plugin(category: str) -> str:
    """Return the plugin name configured for a given category."""
    return ((load_main_config().get("plugins") or {}).get(category)) or ""


def llm_settings(provider: str) -> dict[str, Any]:
    return (load_main_config().get("llm") or {}).get(provider) or {}


def agent_settings(name: str) -> dict[str, Any]:
    return (load_main_config().get("agents") or {}).get(name) or {}


def data_settings(plugin: str) -> dict[str, Any]:
    return (load_main_config().get("data") or {}).get(plugin) or {}
