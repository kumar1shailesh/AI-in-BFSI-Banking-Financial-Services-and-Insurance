from __future__ import annotations

from bfsi_ai.agents.base import BaseAgent
from bfsi_ai.models import Customer
from bfsi_ai.plugins import get_plugin


class RiskAgent(BaseAgent):
    name = "risk"

    def __init__(self, risk_name: str = "rule_based") -> None:
        super().__init__()
        self.risk = get_plugin("risk", risk_name)

    def score(self, customer: Customer) -> float:
        s = float(self.risk.score_customer(customer))
        self.audit("risk_score", {
            "customer_id": customer.customer_id,
            "score": round(s, 4),
        })
        return s
