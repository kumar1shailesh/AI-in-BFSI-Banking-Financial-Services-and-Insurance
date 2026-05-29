# Architecture

## Component map

```
                ┌─────────── configs/ ───────────┐
                │ default.yaml  fraud_rules.yaml │
                │ emi_rules.yaml  compliance.yaml │
                └────────────────┬───────────────┘
                                 │
                          ┌──────▼──────┐
                          │ Orchestrator │
                          └──────┬──────┘
        ┌──────────┬─────────────┼────────────┬──────────┐
        ▼          ▼             ▼            ▼          ▼
    FraudAgent  EMIRecov     RiskAgent  Compliance  (custom)
                Agent                      Agent
        │          │             │            │
        ▼          ▼             ▼            ▼
   FraudEngine  EMIEngine   RiskPlugin   ComplianceAgent
        │          │             │            │
        └──────────┴─── plugins ─┴────────────┘
                  llm | data | notification | risk
```

## Data flow — fraud

1. Caller submits one or more `Transaction` objects (via CLI, API, or
   directly from the data plugin).
2. The orchestrator pulls every customer's history from the configured data
   plugin and builds an in-memory map keyed by `customer_id`.
3. `FraudEngine.evaluate` runs each rule in turn. Triggered rules contribute
   their configured weight; the customer's risk-plugin score adds a final
   weighted slice.
4. The total is clipped to `[0, 1]` and mapped to an action via the
   thresholds in `fraud_rules.yaml`.
5. If the LLM plugin is set, the engine asks for a one-paragraph analyst
   note and appends it to the explanation. LLM failure is non-fatal.
6. Verdicts above `review` produce a structured `Alert` and trigger an
   audit-log entry.

## Data flow — EMI recovery

1. `EMIRecoveryAgent.run` pulls every loan and customer.
2. The engine filters loans whose `dpd > grace_days`.
3. Cases are prioritised by `dpd × outstanding` (simple, explainable).
4. Each case is matched to a segment from `emi_rules.yaml::segments` in
   order — the first segment whose `when` clause fits wins.
5. The drafter calls the LLM plugin with a tone-aware system prompt that
   includes the contact-hour window. The compliance gate scans the result
   for banned phrases and respects the customer's `do_not_call` flag.
6. If `send=True`, the configured notification plugin fires.

## Cross-agent flow

The orchestrator re-runs the latest transaction per customer through the
fraud agent before kicking off recovery. Any customer with a `block` or
`review` verdict is routed into the `FRAUD_SUSPECTED` recovery segment,
which freezes the account and opens an investigation instead of sending a
soft reminder.

## Audit log

Every agent decision writes a JSON line to `audit_log.jsonl` (path
configurable in `default.yaml`). The log is the system of record for "why
was X charged / why did Y receive that SMS." Disable the audit only in
local dev.
