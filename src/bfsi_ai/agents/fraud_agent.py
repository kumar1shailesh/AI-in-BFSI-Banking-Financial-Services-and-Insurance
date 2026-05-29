from __future__ import annotations

from typing import Iterable

from bfsi_ai.agents.base import BaseAgent
from bfsi_ai.engine import FraudEngine
from bfsi_ai.models import Customer, FraudVerdict, Transaction
from bfsi_ai.plugins import get_plugin


class FraudAgent(BaseAgent):
    name = "fraud"

    def __init__(self, llm_name: str = "mock", risk_name: str = "rule_based") -> None:
        super().__init__()
        self.llm = get_plugin("llm", llm_name)
        self.risk = get_plugin("risk", risk_name)
        self.engine = FraudEngine(llm=self.llm, risk_plugin=self.risk)

    def evaluate(
        self,
        txn: Transaction,
        history: Iterable[Transaction],
        customer: Customer | None = None,
    ) -> FraudVerdict:
        verdict = self.engine.evaluate(txn, history, customer=customer)
        self.audit("fraud_verdict", {
            "txn_id": txn.txn_id,
            "customer_id": txn.customer_id,
            "score": verdict.score,
            "action": verdict.action.value,
            "rule_hits": [h.model_dump() for h in verdict.rule_hits],
        })
        return verdict
