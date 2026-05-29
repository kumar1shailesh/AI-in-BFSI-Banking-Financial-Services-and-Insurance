from __future__ import annotations

from bfsi_ai.agents import ComplianceAgent
from bfsi_ai.models import Customer


def test_sanctioned_flagged():
    c = Customer(customer_id="X", name="Test", sanctioned=True)
    issues = ComplianceAgent().check_customer(c)
    assert "SANCTIONED" in issues


def test_pep_flagged():
    c = Customer(customer_id="X", name="Test", pep=True)
    assert "PEP_REVIEW" in ComplianceAgent().check_customer(c)


def test_kyc_incomplete_flagged():
    c = Customer(customer_id="X", name="Test", kyc_complete=False)
    assert "KYC_INCOMPLETE" in ComplianceAgent().check_customer(c)


def test_high_risk_country():
    c = Customer(customer_id="X", name="Test", country="KP")
    assert "HIGH_RISK_COUNTRY" in ComplianceAgent().check_customer(c)


def test_clean_customer_no_issues():
    c = Customer(customer_id="X", name="Test", country="IN")
    assert ComplianceAgent().check_customer(c) == []
