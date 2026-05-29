from __future__ import annotations

from bfsi_ai.models import FraudVerdict, RecoveryPlan


def to_markdown(payload) -> str:
    if isinstance(payload, list) and payload and isinstance(payload[0], FraudVerdict):
        return _fraud_md(payload)
    if isinstance(payload, list) and payload and isinstance(payload[0], RecoveryPlan):
        return _recovery_md(payload)
    return "_no renderable payload_"


def _fraud_md(verdicts: list[FraudVerdict]) -> str:
    lines = ["# Fraud scoring report", ""]
    lines.append(f"Scored {len(verdicts)} transaction(s).")
    by_action: dict[str, int] = {}
    for v in verdicts:
        by_action[v.action.value] = by_action.get(v.action.value, 0) + 1
    lines.append(
        "**By action:** " + ", ".join(f"{k}={v}" for k, v in sorted(by_action.items()))
    )
    lines.append("")
    for v in verdicts:
        lines.append(f"## {v.transaction.txn_id} — score {v.score:.2f} → {v.action.value}")
        lines.append(
            f"- Customer: `{v.transaction.customer_id}` | Amount: ₹{v.transaction.amount:.0f} "
            f"({v.transaction.currency}) | Country: {v.transaction.country} | "
            f"Channel: {v.transaction.channel}"
        )
        if v.rule_hits:
            lines.append("- Rule hits:")
            for h in v.rule_hits:
                lines.append(f"  - {h.rule_id} **{h.name}** (+{h.contributed:.2f}) — {h.evidence}")
        lines.append("")
        lines.append(v.explanation)
        lines.append("")
    return "\n".join(lines)


def _recovery_md(plans: list[RecoveryPlan]) -> str:
    lines = ["# EMI recovery report", ""]
    lines.append(f"{len(plans)} loan(s) need action.")
    lines.append("")
    for p in plans:
        lines.append(f"## Loan {p.loan_id} — {p.segment_name}")
        lines.append(f"- Customer: `{p.customer_id}` | Tone: {p.tone} | "
                     f"Settlement: {p.settlement_offer}")
        lines.append(f"- Actions: {', '.join(p.actions)}")
        lines.append(f"- Next step: {p.next_step}")
        if not p.compliant:
            lines.append("- :rotating_light: **Compliance flagged** — manual review required.")
        for n in p.compliance_notes:
            lines.append(f"  - note: {n}")
        if p.drafted_message:
            lines.append("")
            lines.append("> " + p.drafted_message.replace("\n", "\n> "))
        lines.append("")
    return "\n".join(lines)
