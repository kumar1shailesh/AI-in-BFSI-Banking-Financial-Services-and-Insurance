from __future__ import annotations

from datetime import datetime, timedelta

from bfsi_ai.engine import FraudEngine
from bfsi_ai.models import Action, Transaction


def test_clean_transaction_passes(customer, history):
    txn = Transaction(
        txn_id="T-new",
        customer_id="CUST-001",
        amount=900,
        currency="INR",
        country="IN",
        timestamp=datetime(2026, 5, 25, 10),
        device_id="dev-A",
    )
    v = FraudEngine().evaluate(txn, history, customer=customer)
    assert v.action == Action.ALLOW
    assert v.score < 0.25


def test_high_amount_triggers(customer, history):
    txn = Transaction(
        txn_id="T-big",
        customer_id="CUST-001",
        amount=75000,
        currency="INR",
        country="IN",
        timestamp=datetime(2026, 5, 25, 10),
        device_id="dev-A",
    )
    v = FraudEngine().evaluate(txn, history, customer=customer)
    rule_ids = {h.rule_id for h in v.rule_hits}
    assert "F001" in rule_ids


def test_impossible_travel(customer, history):
    foreign = Transaction(
        txn_id="T-foreign",
        customer_id="CUST-001",
        amount=900,
        currency="INR",
        country="RU",                        # never seen + impossible travel
        timestamp=datetime(2026, 5, 25, 10),
        device_id="dev-A",
        card_present=False,
        channel="ecom",
    )
    # Add a recent IN txn just before so travel is impossible
    last_in = history + [Transaction(
        txn_id="T-prev",
        customer_id="CUST-001",
        amount=1000,
        currency="INR",
        country="IN",
        timestamp=datetime(2026, 5, 25, 9, 30),
        device_id="dev-A",
    )]
    v = FraudEngine().evaluate(foreign, last_in, customer=customer)
    ids = {h.rule_id for h in v.rule_hits}
    assert "F003" in ids
    assert "F004" in ids       # new country
    assert v.action in {Action.BLOCK, Action.REVIEW}


def test_velocity_breach(customer):
    base = datetime(2026, 5, 25, 10, 0)
    hist = [Transaction(
        txn_id=f"T-V{i}",
        customer_id="CUST-001",
        amount=2000,
        currency="INR",
        country="IN",
        timestamp=base - timedelta(minutes=i),
        device_id="dev-A",
    ) for i in range(6)]
    txn = Transaction(
        txn_id="T-V-last",
        customer_id="CUST-001",
        amount=2000,
        currency="INR",
        country="IN",
        timestamp=base + timedelta(seconds=30),
        device_id="dev-A",
    )
    v = FraudEngine().evaluate(txn, hist, customer=customer)
    ids = {h.rule_id for h in v.rule_hits}
    assert "F002" in ids


def test_high_risk_mcc(customer, history):
    txn = Transaction(
        txn_id="T-gambling",
        customer_id="CUST-001",
        amount=1500,
        currency="INR",
        merchant="Casino",
        mcc="7995",
        country="IN",
        timestamp=datetime(2026, 5, 25, 22, 0),
        device_id="dev-A",
        card_present=False,
        channel="ecom",
    )
    v = FraudEngine().evaluate(txn, history, customer=customer)
    assert any(h.rule_id == "F005" for h in v.rule_hits)
