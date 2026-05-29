from __future__ import annotations

from bfsi_ai.models import Customer
from bfsi_ai.plugins import get_plugin, list_plugins


def test_llm_plugins_discovered():
    plugins = list_plugins("llm")
    assert {"mock", "ollama", "openai", "anthropic"} <= set(plugins)


def test_mock_llm_roundtrip():
    llm = get_plugin("llm", "mock")
    out = llm.generate("Hello\nworld", system="be brief")
    assert "[mock-llm]" in out


def test_rule_based_risk_clean():
    plugin = get_plugin("risk", "rule_based")
    cust = Customer(customer_id="X", name="t", country="IN", risk_segment="low")
    assert plugin.score_customer(cust) == 0.0


def test_rule_based_risk_pep_kyc():
    plugin = get_plugin("risk", "rule_based")
    cust = Customer(customer_id="X", name="t", pep=True, kyc_complete=False)
    assert plugin.score_customer(cust) >= 0.7


def test_rule_based_risk_sanctioned_max():
    plugin = get_plugin("risk", "rule_based")
    cust = Customer(customer_id="X", name="t", sanctioned=True)
    assert plugin.score_customer(cust) == 1.0


def test_ml_risk_deterministic():
    a = get_plugin("risk", "ml").score_customer(Customer(customer_id="X", name="t"))
    b = get_plugin("risk", "ml").score_customer(Customer(customer_id="X", name="t"))
    assert a == b


def test_csv_data_plugin_reads_customers():
    plugin = get_plugin("data", "csv")
    customers = list(plugin.customers())
    assert len(customers) >= 5
    assert any(c.customer_id == "CUST-001" for c in customers)


def test_log_notification_returns_true(capsys):
    plugin = get_plugin("notification", "log")
    assert plugin.send(subject="s", body="b") is True
