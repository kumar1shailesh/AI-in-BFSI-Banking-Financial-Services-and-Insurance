from __future__ import annotations

from typing import Iterable

from bfsi_ai.agents.base import BaseAgent
from bfsi_ai.config import agent_settings
from bfsi_ai.engine import EMIRecoveryEngine
from bfsi_ai.models import Customer, Loan, RecoveryPlan
from bfsi_ai.plugins import get_plugin


class EMIRecoveryAgent(BaseAgent):
    name = "emi_recovery"

    def __init__(
        self,
        llm_name: str = "mock",
        notification_name: str = "log",
    ) -> None:
        super().__init__()
        self.llm = get_plugin("llm", llm_name)
        self.notify = get_plugin("notification", notification_name)
        self.engine = EMIRecoveryEngine(llm=self.llm)
        cfg = agent_settings("emi_recovery")
        self.grace_days = int(cfg.get("grace_days", 5))

    def run(
        self,
        loans: Iterable[Loan],
        customers: dict[str, Customer],
        fraud_flagged: set[str] | None = None,
        send: bool = False,
    ) -> list[RecoveryPlan]:
        fraud_flagged = fraud_flagged or set()
        missed = self.engine.find_missed(loans, grace_days=self.grace_days)
        prioritised = self.engine.prioritise(missed)

        plans: list[RecoveryPlan] = []
        for loan in prioritised:
            cust = customers.get(loan.customer_id)
            if not cust:
                continue
            plan = self.engine.build_plan(
                loan, cust, fraud_alert_active=loan.customer_id in fraud_flagged
            )
            plans.append(plan)
            self.audit("recovery_plan", {
                "loan_id": loan.loan_id,
                "customer_id": loan.customer_id,
                "segment": plan.segment_id,
                "compliant": plan.compliant,
                "actions": plan.actions,
            })
            if send and plan.compliant and plan.drafted_message:
                self.notify.send(
                    subject=f"EMI recovery — {plan.segment_name}",
                    body=plan.drafted_message,
                    recipient=cust.email or cust.phone,
                    loan_id=plan.loan_id,
                    segment=plan.segment_id,
                )
        return plans
