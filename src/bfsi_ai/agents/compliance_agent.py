from __future__ import annotations

from datetime import datetime, timedelta
from typing import Iterable

from bfsi_ai.agents.base import BaseAgent
from bfsi_ai.config import load_compliance
from bfsi_ai.models import Customer, Transaction


class ComplianceAgent(BaseAgent):
    """Lightweight AML / KYC / sanctions checks before any customer action."""

    name = "compliance"

    def __init__(self) -> None:
        super().__init__()
        self._cfg = load_compliance()

    def check_customer(self, customer: Customer) -> list[str]:
        issues: list[str] = []
        if customer.sanctioned:
            issues.append("SANCTIONED")
        if customer.pep:
            issues.append("PEP_REVIEW")
        if not customer.kyc_complete:
            issues.append("KYC_INCOMPLETE")
        if customer.country in set(self._cfg.get("aml", {}).get("high_risk_countries") or []):
            issues.append("HIGH_RISK_COUNTRY")
        self.audit("compliance_check", {
            "customer_id": customer.customer_id,
            "issues": issues,
        })
        return issues

    def detect_structuring(self, txns: Iterable[Transaction], customer_id: str) -> bool:
        """Structuring = many sub-threshold cash txns within the window."""
        aml = self._cfg.get("aml", {})
        window_days = int(aml.get("structuring_window_days", 30))
        threshold = float(aml.get("structuring_threshold_inr", 900000))
        cash_cap = float(aml.get("cash_threshold_inr", 1000000))

        relevant = [t for t in txns if t.customer_id == customer_id and t.channel != "transfer"]
        if not relevant:
            return False
        latest = max(t.timestamp for t in relevant)
        window_start = latest - timedelta(days=window_days)
        recent = [t for t in relevant if t.timestamp >= window_start]
        total = sum(t.amount for t in recent if t.amount < cash_cap)
        structuring = total >= threshold and len(recent) >= 3
        self.audit("structuring_check", {
            "customer_id": customer_id,
            "structuring": structuring,
            "window_total": total,
            "txn_count": len(recent),
        })
        return structuring
