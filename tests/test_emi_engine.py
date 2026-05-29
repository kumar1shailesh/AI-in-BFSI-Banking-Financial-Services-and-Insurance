from __future__ import annotations

from datetime import datetime, timedelta

from bfsi_ai.engine import EMIRecoveryEngine
from bfsi_ai.models import Customer, Loan


def _make_loan(dpd: int, emis_paid: int = 10, customer_id: str = "C-1") -> Loan:
    return Loan(
        loan_id=f"LN-{dpd}",
        customer_id=customer_id,
        principal=100000,
        emi_amount=5000,
        tenure_months=36,
        rate_apr=12.0,
        start_date=datetime(2024, 1, 1),
        next_due_date=datetime(2026, 5, 1),
        dpd=dpd,
        outstanding=50000,
        emis_paid=emis_paid,
    )


def _cust() -> Customer:
    return Customer(customer_id="C-1", name="Test User")


def test_segment_early_reminder():
    plan = EMIRecoveryEngine().build_plan(_make_loan(dpd=3), _cust())
    assert plan.segment_id == "EARLY_REMINDER"
    assert plan.compliant is True


def test_segment_soft_followup():
    plan = EMIRecoveryEngine().build_plan(_make_loan(dpd=20), _cust())
    assert plan.segment_id == "SOFT_FOLLOWUP"


def test_segment_hardship_review_requires_history():
    plan = EMIRecoveryEngine().build_plan(_make_loan(dpd=45, emis_paid=10), _cust())
    assert plan.segment_id == "HARDSHIP_REVIEW"
    assert plan.settlement_offer is True


def test_segment_escalation_when_no_history():
    plan = EMIRecoveryEngine().build_plan(_make_loan(dpd=45, emis_paid=0), _cust())
    # No history matches HARDSHIP_REVIEW so falls through to ESCALATION
    assert plan.segment_id == "ESCALATION"


def test_segment_legal_91_plus():
    plan = EMIRecoveryEngine().build_plan(_make_loan(dpd=120), _cust())
    assert plan.segment_id == "LEGAL"


def test_fraud_alert_short_circuits():
    plan = EMIRecoveryEngine().build_plan(
        _make_loan(dpd=10), _cust(), fraud_alert_active=True
    )
    assert plan.segment_id == "FRAUD_SUSPECTED"


def test_find_missed_respects_grace():
    eng = EMIRecoveryEngine()
    loans = [_make_loan(dpd=2), _make_loan(dpd=8), _make_loan(dpd=100)]
    missed = eng.find_missed(loans, grace_days=5)
    assert len(missed) == 2


def test_prioritise_dpd_x_outstanding():
    eng = EMIRecoveryEngine()
    a = _make_loan(dpd=5); a.outstanding = 10_000_000
    b = _make_loan(dpd=100); b.outstanding = 10_000
    ordered = eng.prioritise([a, b])
    # 5*10M = 50M vs 100*10K = 1M — `a` wins
    assert ordered[0].loan_id == a.loan_id
