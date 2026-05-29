from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Iterator

from bfsi_ai.config import data_settings
from bfsi_ai.models import Customer, Loan, Transaction
from bfsi_ai.plugins.base import DataPlugin
from bfsi_ai.plugins.registry import register_plugin


def _parse_dt(s: str) -> datetime:
    s = s.strip()
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return datetime.fromisoformat(s)


class CSVDataPlugin(DataPlugin):
    """Reads customers / transactions / loans from CSV files.

    Defaults are wired in `configs/default.yaml::data.csv`. Designed for
    demos and reproducible tests — swap to Postgres / REST in production by
    pointing the plugin selector at a different name.
    """

    name = "csv"

    def __init__(self) -> None:
        cfg = data_settings("csv")
        self.customers_path = Path(cfg.get("customers_path") or "./data/sample_customers.csv")
        self.transactions_path = Path(cfg.get("transactions_path") or "./data/sample_transactions.csv")
        self.loans_path = Path(cfg.get("loans_path") or "./data/sample_loans.csv")

    def customers(self) -> Iterator[Customer]:
        if not self.customers_path.exists():
            return iter([])
        with self.customers_path.open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                yield Customer(
                    customer_id=row["customer_id"],
                    name=row["name"],
                    email=row.get("email") or None,
                    phone=row.get("phone") or None,
                    country=row.get("country") or "IN",
                    risk_segment=row.get("risk_segment") or "low",  # type: ignore[arg-type]
                    do_not_call=str(row.get("do_not_call", "")).lower() in {"1", "true", "yes"},
                    kyc_complete=str(row.get("kyc_complete", "true")).lower() not in {"0", "false", "no"},
                    pep=str(row.get("pep", "")).lower() in {"1", "true", "yes"},
                    sanctioned=str(row.get("sanctioned", "")).lower() in {"1", "true", "yes"},
                )

    def transactions(self, customer_id: str | None = None) -> Iterator[Transaction]:
        if not self.transactions_path.exists():
            return iter([])
        with self.transactions_path.open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                if customer_id and row["customer_id"] != customer_id:
                    continue
                yield Transaction(
                    txn_id=row["txn_id"],
                    customer_id=row["customer_id"],
                    amount=float(row["amount"]),
                    currency=row.get("currency") or "INR",
                    merchant=row.get("merchant") or None,
                    mcc=row.get("mcc") or None,
                    country=row.get("country") or "IN",
                    timestamp=_parse_dt(row["timestamp"]),
                    device_id=row.get("device_id") or None,
                    card_present=str(row.get("card_present", "true")).lower() not in {"0", "false", "no"},
                    channel=row.get("channel") or "ecom",  # type: ignore[arg-type]
                )

    def loans(self, customer_id: str | None = None) -> Iterator[Loan]:
        if not self.loans_path.exists():
            return iter([])
        with self.loans_path.open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                if customer_id and row["customer_id"] != customer_id:
                    continue
                yield Loan(
                    loan_id=row["loan_id"],
                    customer_id=row["customer_id"],
                    principal=float(row["principal"]),
                    emi_amount=float(row["emi_amount"]),
                    tenure_months=int(row["tenure_months"]),
                    rate_apr=float(row["rate_apr"]),
                    start_date=_parse_dt(row["start_date"]),
                    last_paid_date=_parse_dt(row["last_paid_date"]) if row.get("last_paid_date") else None,
                    emis_paid=int(row.get("emis_paid", 0)),
                    next_due_date=_parse_dt(row["next_due_date"]),
                    dpd=int(row.get("dpd", 0)),
                    outstanding=float(row["outstanding"]),
                )


register_plugin("data", "csv", CSVDataPlugin)
