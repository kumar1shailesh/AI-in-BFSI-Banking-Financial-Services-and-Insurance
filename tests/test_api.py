from __future__ import annotations

import os

from fastapi.testclient import TestClient

os.environ["DISABLE_AUTH"] = "true"

from bfsi_ai.api.server import api  # noqa: E402

client = TestClient(api)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["ok"] is True
    assert "mock" in data["plugins"]["llm"]


def test_fraud_score_endpoint():
    body = {
        "transactions": [{
            "txn_id": "API-1",
            "customer_id": "CUST-001",
            "amount": 75000.0,
            "currency": "INR",
            "country": "RU",
            "timestamp": "2026-05-25T03:15:00",
            "device_id": "dev-X",
            "card_present": False,
            "channel": "ecom",
            "mcc": "7995",
        }]
    }
    r = client.post("/fraud/score", json=body)
    assert r.status_code == 200
    data = r.json()
    assert len(data["verdicts"]) == 1
    assert data["verdicts"][0]["score"] > 0


def test_emi_recover_endpoint():
    r = client.post("/emi/recover", json={"send": False})
    assert r.status_code == 200
    assert "plans" in r.json()


def test_compliance_sweep_endpoint():
    r = client.get("/compliance/sweep")
    assert r.status_code == 200
    assert isinstance(r.json(), dict)
