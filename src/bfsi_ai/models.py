from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class Action(str, Enum):
    BLOCK = "block"
    REVIEW = "review"
    MONITOR = "monitor"
    ALLOW = "allow"


class Customer(BaseModel):
    customer_id: str
    name: str
    email: str | None = None
    phone: str | None = None
    country: str = "IN"
    risk_segment: Literal["low", "medium", "high"] = "low"
    do_not_call: bool = False
    kyc_complete: bool = True
    pep: bool = False
    sanctioned: bool = False


class Transaction(BaseModel):
    txn_id: str
    customer_id: str
    amount: float
    currency: str = "INR"
    merchant: str | None = None
    mcc: str | None = None             # Merchant Category Code
    country: str = "IN"
    timestamp: datetime
    device_id: str | None = None
    card_present: bool = True
    channel: Literal["pos", "ecom", "atm", "transfer", "upi"] = "ecom"

    @property
    def is_round(self) -> bool:
        return abs(self.amount - round(self.amount, -3)) < 0.01 and self.amount >= 1000


class Loan(BaseModel):
    loan_id: str
    customer_id: str
    principal: float
    emi_amount: float
    tenure_months: int
    rate_apr: float
    start_date: datetime
    last_paid_date: datetime | None = None
    emis_paid: int = 0
    next_due_date: datetime
    dpd: int = 0                       # Days Past Due
    outstanding: float


class RuleHit(BaseModel):
    rule_id: str
    name: str
    weight: float
    contributed: float
    evidence: str = ""


class Alert(BaseModel):
    alert_id: str
    kind: Literal["fraud", "emi_recovery", "compliance", "risk"]
    severity: Severity
    score: float = Field(ge=0.0, le=1.0)
    action: Action
    subject_id: str                    # txn_id, loan_id, customer_id, etc.
    customer_id: str
    rule_hits: list[RuleHit] = Field(default_factory=list)
    explanation: str = ""
    created_at: datetime
    extras: dict = Field(default_factory=dict)


class RecoveryPlan(BaseModel):
    loan_id: str
    customer_id: str
    segment_id: str
    segment_name: str
    actions: list[str]
    tone: str
    settlement_offer: bool
    next_step: str
    drafted_message: str | None = None
    compliant: bool = True
    compliance_notes: list[str] = Field(default_factory=list)


class FraudVerdict(BaseModel):
    transaction: Transaction
    score: float
    action: Action
    rule_hits: list[RuleHit]
    explanation: str
    alert: Alert | None = None
