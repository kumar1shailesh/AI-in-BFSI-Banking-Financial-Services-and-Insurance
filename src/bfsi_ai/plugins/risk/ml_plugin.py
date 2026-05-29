from __future__ import annotations

import hashlib

from bfsi_ai.models import Customer
from bfsi_ai.plugins.base import RiskPlugin
from bfsi_ai.plugins.registry import register_plugin


class MLRiskPlugin(RiskPlugin):
    """ML-model stub.

    A real implementation would `joblib.load("model.pkl")` and feed a feature
    vector. Here we emit a stable, deterministic pseudo-score derived from the
    customer id so the platform's wiring can be exercised end-to-end without
    a real model artifact.
    """

    name = "ml"

    def score_customer(self, customer: Customer) -> float:
        digest = hashlib.sha256(customer.customer_id.encode()).digest()
        raw = int.from_bytes(digest[:2], "big") / 65535
        # Bias toward declared risk_segment so the score is still sensible.
        bias = {"low": 0.0, "medium": 0.2, "high": 0.45}.get(customer.risk_segment, 0.0)
        return min(round(raw * 0.6 + bias, 4), 1.0)


register_plugin("risk", "ml", MLRiskPlugin)
