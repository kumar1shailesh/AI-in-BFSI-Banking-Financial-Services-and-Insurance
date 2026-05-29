from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Iterator

from bfsi_ai.models import Customer, Loan, Transaction


class LLMPlugin(ABC):
    """Pluggable LLM provider.

    Concrete plugins live under `bfsi_ai/plugins/llm/`. Each must:
      - set `name: str` matching the value used in `configs/default.yaml`
      - implement `generate(prompt: str, system: str | None) -> str`

    The platform NEVER passes structured data to a plugin; the engine renders
    a complete prompt string. This keeps plugins easy to swap (Ollama →
    OpenAI → vLLM → local llama.cpp etc.).
    """

    name: str = "base_llm"

    @abstractmethod
    def generate(self, prompt: str, system: str | None = None) -> str: ...


class DataPlugin(ABC):
    """Pluggable data source for customers / transactions / loans."""

    name: str = "base_data"

    @abstractmethod
    def customers(self) -> Iterator[Customer]: ...

    @abstractmethod
    def transactions(self, customer_id: str | None = None) -> Iterator[Transaction]: ...

    @abstractmethod
    def loans(self, customer_id: str | None = None) -> Iterator[Loan]: ...


class NotificationPlugin(ABC):
    """Pluggable outbound channel: log, webhook, email, SMS, Slack, …"""

    name: str = "base_notify"

    @abstractmethod
    def send(self, *, subject: str, body: str, recipient: str | None = None, **meta) -> bool: ...


class RiskPlugin(ABC):
    """Pluggable customer-level risk scorer.

    The fraud engine consumes the *transaction-level* score this returns
    *in addition to* its rule-based score. Risk plugins are how we keep ML
    models swappable without touching the engine.
    """

    name: str = "base_risk"

    @abstractmethod
    def score_customer(self, customer: Customer) -> float: ...
