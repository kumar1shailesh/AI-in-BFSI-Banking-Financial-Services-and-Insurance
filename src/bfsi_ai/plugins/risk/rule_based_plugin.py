from __future__ import annotations

from bfsi_ai.models import Customer
from bfsi_ai.plugins.base import RiskPlugin
from bfsi_ai.plugins.registry import register_plugin


class RuleBasedRiskPlugin(RiskPlugin):
    """Lightweight rule-based customer risk score in [0, 1]."""

    name = "rule_based"

    def score_customer(self, customer: Customer) -> float:
        score = 0.0
        if customer.sanctioned:
            return 1.0
        if customer.pep:
            score += 0.4
        if not customer.kyc_complete:
            score += 0.3
        if customer.risk_segment == "high":
            score += 0.3
        elif customer.risk_segment == "medium":
            score += 0.15
        # High-risk country list mirrors compliance.yaml
        if customer.country in {"KP", "IR", "SY", "CU", "RU"}:
            score += 0.4
        return min(score, 1.0)


register_plugin("risk", "rule_based", RuleBasedRiskPlugin)
