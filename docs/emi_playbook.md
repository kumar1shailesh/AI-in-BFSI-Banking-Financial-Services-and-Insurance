# EMI recovery playbook

Segmentation and tone are entirely declarative in
[configs/emi_rules.yaml](../configs/emi_rules.yaml).

## Segments

| Segment | Trigger | Actions | Tone | Settlement offer |
| --- | --- | --- | --- | --- |
| `EARLY_REMINDER` | DPD 1-7 | SMS + email | friendly | no |
| `SOFT_FOLLOWUP` | DPD 8-30 | SMS + email + call scheduling | firm but respectful | no |
| `HARDSHIP_REVIEW` | DPD 31-60 with ≥ 6 prior EMIs paid | human call + restructuring offer | empathetic | yes |
| `ESCALATION` | DPD 61-90 (or 31-60 with no history) | registered letter + call + field visit | formal | yes |
| `LEGAL` | DPD 91+ | legal notice + charge-off recommendation | formal | yes |
| `FRAUD_SUSPECTED` | Active fraud alert on the customer | freeze + investigation | formal | no |

## Prioritisation

`priority = DPD × outstanding`. Higher product bubbles to the top so the
collections team works the highest-impact accounts first. This is
deliberately simple — replace with an ML "propensity to pay" model by
implementing a new `RiskPlugin` and feeding its score into the engine.

## Message drafting

`build_plan` asks the configured LLM for a personalised message using a
tone-aware system prompt that includes contact-hour window, language
guardrails, and the loan context (id, EMI, DPD, outstanding). The result
goes through `enforce_compliance` which rejects banned phrases and respects
the `do_not_call` flag before notification fires.

## Fair-collection compliance

Embedded directly in the YAML so it can't drift:

```yaml
compliance:
  contact_hours: { start: "08:00", end: "21:00", timezone: "Asia/Kolkata" }
  max_contacts_per_day: 2
  do_not_call_flag_respected: true
  language_must_not: [threats, abuse, misrepresentation]
```

The engine treats any banned-phrase hit as a hard fail (`plan.compliant =
False`) and writes the reasons to `plan.compliance_notes` for the operator
to review before manually re-issuing.

## Cross-agent escalation

The orchestrator scores each customer's latest transaction through the
fraud agent before any EMI recovery runs. Any `block` or `review` verdict
routes the customer into `FRAUD_SUSPECTED` regardless of DPD bucket — a
soft reminder is the wrong action when there's an active fraud signal.
