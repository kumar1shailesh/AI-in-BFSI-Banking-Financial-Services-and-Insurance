from __future__ import annotations

from bfsi_ai.agents import Orchestrator
from bfsi_ai.models import Action


def test_orchestrator_scores_sample_data():
    orch = Orchestrator()
    txns = list(orch.data_plugin.transactions())
    verdicts = orch.score_transactions(txns)
    assert len(verdicts) == len(txns)
    # The fixture has CUST-001's T-1006 (RU, 75k, MCC 7995) — must be flagged.
    flagged = [v for v in verdicts if v.action in {Action.BLOCK, Action.REVIEW}]
    assert flagged, "expected at least one transaction to be blocked or reviewed"


def test_orchestrator_emi_recovery_produces_plans():
    orch = Orchestrator()
    plans = orch.run_emi_recovery(send=False)
    assert plans, "missed-EMI fixtures should yield at least one plan"
    # Every plan must have a non-empty drafted message and an action list.
    for p in plans:
        assert p.drafted_message
        assert p.actions


def test_orchestrator_compliance_sweep_flags_sanctioned():
    orch = Orchestrator()
    issues = orch.compliance_sweep()
    assert "CUST-006" in issues
    assert "SANCTIONED" in issues["CUST-006"]
