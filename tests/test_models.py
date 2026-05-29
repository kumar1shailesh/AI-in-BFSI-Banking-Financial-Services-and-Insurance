from __future__ import annotations

from datetime import datetime

from bfsi_ai.models import Transaction


def test_round_amount_detection():
    t = Transaction(
        txn_id="T",
        customer_id="C",
        amount=5000.0,
        timestamp=datetime(2026, 5, 25, 10),
    )
    assert t.is_round is True


def test_non_round_amount():
    t = Transaction(
        txn_id="T",
        customer_id="C",
        amount=4321.0,
        timestamp=datetime(2026, 5, 25, 10),
    )
    assert t.is_round is False
