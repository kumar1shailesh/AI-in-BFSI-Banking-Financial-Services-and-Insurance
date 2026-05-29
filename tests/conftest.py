from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from bfsi_ai.models import Customer, Loan, Transaction


def _now() -> datetime:
    return datetime(2026, 5, 25, 10, 0, 0)


@pytest.fixture
def customer() -> Customer:
    return Customer(
        customer_id="CUST-001",
        name="Asha Patel",
        email="asha@example.com",
        phone="+919812345001",
        country="IN",
        risk_segment="low",
    )


@pytest.fixture
def history() -> list[Transaction]:
    base = _now() - timedelta(days=10)
    return [
        Transaction(
            txn_id=f"T-H{i}",
            customer_id="CUST-001",
            amount=amt,
            currency="INR",
            country="IN",
            timestamp=base + timedelta(days=i),
            device_id="dev-A",
            card_present=True,
            channel="pos",
        )
        for i, amt in enumerate([800, 900, 700, 1100, 950, 880, 920])
    ]


@pytest.fixture
def loan() -> Loan:
    return Loan(
        loan_id="LN-001",
        customer_id="CUST-001",
        principal=500000,
        emi_amount=11000,
        tenure_months=60,
        rate_apr=11.5,
        start_date=_now() - timedelta(days=600),
        last_paid_date=_now() - timedelta(days=20),
        emis_paid=28,
        next_due_date=_now() - timedelta(days=10),
        dpd=10,
        outstanding=310000,
    )
