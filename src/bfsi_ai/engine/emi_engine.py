from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable

from bfsi_ai.config import load_emi_rules
from bfsi_ai.engine.communication import draft_recovery_message, enforce_compliance
from bfsi_ai.models import Customer, Loan, RecoveryPlan


class EMIRecoveryEngine:
    """Identifies missed EMIs, segments cases, and drafts recovery plans.

    The engine is purely declarative — it reads `configs/emi_rules.yaml` to
    decide segmentation. To change collection policy, edit the YAML.
    """

    def __init__(self, llm=None) -> None:
        self.llm = llm
        self._cfg = load_emi_rules()
        self._segments = self._cfg.get("segments") or []

    def find_missed(self, loans: Iterable[Loan], grace_days: int = 5) -> list[Loan]:
        """Loans whose DPD exceeds the configured grace period."""
        return [l for l in loans if (l.dpd or 0) > grace_days]

    def prioritise(self, loans: list[Loan]) -> list[Loan]:
        """Higher DPD * higher outstanding bubbles up. Simple, explainable."""
        return sorted(loans, key=lambda l: (l.dpd * max(l.outstanding, 1)), reverse=True)

    def build_plan(
        self,
        loan: Loan,
        customer: Customer,
        fraud_alert_active: bool = False,
    ) -> RecoveryPlan:
        segment = self._match_segment(loan, fraud_alert_active)
        plan = RecoveryPlan(
            loan_id=loan.loan_id,
            customer_id=customer.customer_id,
            segment_id=segment["id"],
            segment_name=segment["name"],
            actions=list(segment.get("actions") or []),
            tone=str(segment.get("tone") or "neutral"),
            settlement_offer=bool(segment.get("settlement_offer", False)),
            next_step=self._next_step(segment),
        )

        message = draft_recovery_message(loan, customer, plan, self.llm)
        compliant, notes = enforce_compliance(message, customer)
        plan.drafted_message = message
        plan.compliant = compliant
        plan.compliance_notes = notes
        return plan

    # ────────────────────────────── helpers ────────────────────────────────
    def _match_segment(self, loan: Loan, fraud_alert_active: bool) -> dict:
        # Fraud-suspected short-circuits everything else.
        for seg in self._segments:
            when = seg.get("when") or {}
            if when.get("fraud_alert") and fraud_alert_active:
                return seg

        for seg in self._segments:
            when = seg.get("when") or {}
            if when.get("fraud_alert"):
                continue
            lo = int(when.get("dpd_min", 0))
            hi = when.get("dpd_max")
            if loan.dpd < lo:
                continue
            if hi is not None and loan.dpd > int(hi):
                continue
            prior_min = when.get("prior_emis_paid_min")
            if prior_min is not None and loan.emis_paid < int(prior_min):
                continue
            return seg

        # Default — no match means very early or odd state
        return {
            "id": "DEFAULT",
            "name": "Default monitoring",
            "actions": ["monitor"],
            "tone": "neutral",
            "settlement_offer": False,
        }

    @staticmethod
    def _next_step(segment: dict) -> str:
        acts = segment.get("actions") or []
        if not acts:
            return "monitor — no action this cycle"
        return f"execute: {acts[0]} (segment {segment.get('id')})"
