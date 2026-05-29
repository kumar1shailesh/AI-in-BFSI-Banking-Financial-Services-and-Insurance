from __future__ import annotations

import re

from bfsi_ai.config import load_compliance, load_emi_rules
from bfsi_ai.models import Customer, Loan, RecoveryPlan

_BANNED_PHRASES = [
    "we will destroy",
    "you will be arrested",
    "fraudster",
    "criminal",
    "your family",
    "shame",
]


def draft_recovery_message(
    loan: Loan,
    customer: Customer,
    plan: RecoveryPlan,
    llm,
) -> str:
    """Generate a personalised, compliance-aware recovery message.

    Falls back to a deterministic template if no LLM is available.
    """
    template = _template_for(plan)
    if not llm:
        return _fill(template, customer, loan)

    rules = load_emi_rules().get("compliance", {})
    hours = rules.get("contact_hours", {})
    system = (
        "You are an EMI recovery agent for an Indian bank. Draft a short, "
        "respectful message to the customer in {tone} tone. Stay within "
        f"contact hours {hours.get('start','08:00')}-{hours.get('end','21:00')} "
        f"{hours.get('timezone','Asia/Kolkata')}. Never threaten, abuse, or "
        "misrepresent. Include the loan id, EMI amount, days past due, and a "
        "concrete next step. 80 words maximum. No emojis."
    ).format(tone=plan.tone)

    prompt = (
        f"Customer: {customer.name}\n"
        f"Loan: {loan.loan_id} | EMI ₹{loan.emi_amount:.0f} | "
        f"Outstanding ₹{loan.outstanding:.0f} | DPD {loan.dpd}\n"
        f"Segment: {plan.segment_name}\n"
        f"Suggested actions: {', '.join(plan.actions)}\n"
        f"Settlement offer allowed: {plan.settlement_offer}\n\n"
        "Write the message now."
    )
    text = llm.generate(prompt, system=system).strip()
    return text or _fill(template, customer, loan)


def enforce_compliance(message: str, customer: Customer) -> tuple[bool, list[str]]:
    """Cheap compliance gate before sending: banned phrases, DNC flag, length.

    Returns `(compliant, notes)`. Notes are appended to the recovery plan
    rather than thrown so the operator can review.
    """
    notes: list[str] = []
    lowered = (message or "").lower()
    for phrase in _BANNED_PHRASES:
        if phrase in lowered:
            notes.append(f"banned phrase: '{phrase}'")
    if customer.do_not_call:
        notes.append("customer.do_not_call=True — only written channels allowed")
    if len(message) > 1500:
        notes.append("message exceeds 1500 chars; consider tightening")
    if re.search(r"(?i)(?:guarantee|certain).*recover.*home", message):
        notes.append("avoid statements implying home seizure; legal review needed")

    compliant = not any(n.startswith("banned phrase") for n in notes)
    return compliant, notes


def _template_for(plan: RecoveryPlan) -> str:
    templates = (load_emi_rules().get("templates") or {})
    if "send_sms" in plan.actions:
        return templates.get("send_sms", {}).get("early_reminder", _DEFAULT_TEMPLATE)
    if "send_email" in plan.actions:
        return templates.get("send_email", {}).get("early_reminder", _DEFAULT_TEMPLATE)
    return _DEFAULT_TEMPLATE


def _fill(template: str, customer: Customer, loan: Loan) -> str:
    return (
        template.replace("{customer_name}", customer.name)
        .replace("{emi_amount}", f"{loan.emi_amount:.0f}")
        .replace("{loan_id}", loan.loan_id)
        .replace("{dpd}", str(loan.dpd))
        .replace("{pay_url}", "https://bank.example/pay")
    )


_DEFAULT_TEMPLATE = (
    "Hi {customer_name}, your EMI of INR {emi_amount} for loan {loan_id} is "
    "currently past due by {dpd} day(s). Please pay at {pay_url} or reply to "
    "this message to discuss options."
)
