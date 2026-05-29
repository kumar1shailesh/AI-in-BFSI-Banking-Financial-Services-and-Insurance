from __future__ import annotations

from collections import defaultdict
from typing import Iterable

from bfsi_ai.agents.base import BaseAgent
from bfsi_ai.agents.compliance_agent import ComplianceAgent
from bfsi_ai.agents.emi_recovery_agent import EMIRecoveryAgent
from bfsi_ai.agents.fraud_agent import FraudAgent
from bfsi_ai.agents.risk_agent import RiskAgent
from bfsi_ai.config import selected_plugin
from bfsi_ai.models import Action, Alert, Customer, Loan, RecoveryPlan, Transaction
from bfsi_ai.plugins import get_plugin


class Orchestrator(BaseAgent):
    """Top-level coordinator. Picks the configured plugins, runs the right
    agent per request, and returns a unified response."""

    name = "orchestrator"

    def __init__(self) -> None:
        super().__init__()
        llm = selected_plugin("llm") or "mock"
        data = selected_plugin("data") or "csv"
        notif = selected_plugin("notification") or "log"
        risk = selected_plugin("risk") or "rule_based"

        self.data_plugin = get_plugin("data", data)
        self.fraud_agent = FraudAgent(llm_name=llm, risk_name=risk)
        self.emi_agent = EMIRecoveryAgent(llm_name=llm, notification_name=notif)
        self.risk_agent = RiskAgent(risk_name=risk)
        self.compliance_agent = ComplianceAgent()

    # ─────────────────────────── high-level workflows ───────────────────────
    def score_transactions(self, txns: Iterable[Transaction]):
        customers = {c.customer_id: c for c in self.data_plugin.customers()}
        history: dict[str, list[Transaction]] = defaultdict(list)
        for t in self.data_plugin.transactions():
            history[t.customer_id].append(t)

        verdicts = []
        for t in txns:
            cust = customers.get(t.customer_id)
            prior = [x for x in history.get(t.customer_id, []) if x.txn_id != t.txn_id]
            v = self.fraud_agent.evaluate(t, prior, customer=cust)
            verdicts.append(v)
        return verdicts

    def run_emi_recovery(self, send: bool = False) -> list[RecoveryPlan]:
        loans = list(self.data_plugin.loans())
        customers = {c.customer_id: c for c in self.data_plugin.customers()}

        # Use prior fraud alerts (if any in this session) — for the demo,
        # we recompute from transactions to highlight cross-agent flow.
        fraud_flagged = set()
        history: dict[str, list[Transaction]] = defaultdict(list)
        for t in self.data_plugin.transactions():
            history[t.customer_id].append(t)
        for cust_id, txns in history.items():
            if not txns:
                continue
            cust = customers.get(cust_id)
            latest = max(txns, key=lambda t: t.timestamp)
            v = self.fraud_agent.evaluate(latest, txns[:-1], customer=cust)
            if v.action in {Action.BLOCK, Action.REVIEW}:
                fraud_flagged.add(cust_id)

        return self.emi_agent.run(loans, customers, fraud_flagged=fraud_flagged, send=send)

    def compliance_sweep(self) -> dict[str, list[str]]:
        issues: dict[str, list[str]] = {}
        for c in self.data_plugin.customers():
            iss = self.compliance_agent.check_customer(c)
            if iss:
                issues[c.customer_id] = iss
        return issues
