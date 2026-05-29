# Compliance, KYC, AML

Configured in [configs/compliance.yaml](../configs/compliance.yaml).
Implemented by [src/bfsi_ai/agents/compliance_agent.py](../src/bfsi_ai/agents/compliance_agent.py).

## KYC

`Customer.kyc_complete` drives a `KYC_INCOMPLETE` issue. The required
fields and accepted government-ID types are declared in YAML so the
compliance team can update them without a deploy.

## AML

| Check | What it does |
| --- | --- |
| `cash_threshold_inr` | Threshold above which a Cash Transaction Report (CTR) is required. |
| `structuring_window_days` | Look-back window for structuring detection. |
| `structuring_threshold_inr` | Aggregate sub-threshold spend in the window that triggers an STR. |
| `high_risk_countries` | Two-letter country codes; matched against `Customer.country`. |
| `pep_screen` | Politically Exposed Person flag — drives a manual review issue. |

The structuring detector (`ComplianceAgent.detect_structuring`) excludes
in-network transfers and sums up cash-equivalent transactions over the
configured window.

## Sanctions

`sanctions.lists` defines the lists the platform expects to consult. In
the bundled implementation, `Customer.sanctioned` is set in the source
data — a real deployment integrates with an OFAC / EU / UN screening API
and toggles this flag via the data plugin.

## Reporting triggers

`reporting.str_required_when` defines the conditions under which a
Suspicious Transaction Report (STR) is filed. The orchestrator does not
file the STR itself — it surfaces the alert and an operator confirms
before submission.

## Audit log

Every compliance decision writes an entry to `audit_log.jsonl` with the
customer id, the issue codes, and a timestamp. The file is append-only and
intentionally human-readable. Mount it on a write-only volume in
production.
