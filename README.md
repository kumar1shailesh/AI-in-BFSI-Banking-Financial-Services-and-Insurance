# BFSI Agentic AI — fraud detection + EMI recovery (plug-and-play, open-source first)

End-to-end agentic AI platform for **Banking, Financial Services, and
Insurance**. Detects fraud in near real time, drafts compliance-aware EMI
recovery plans, and exposes everything through one HTTP API and one CLI. Every
LLM provider, data source, notification channel, and risk model is a
configurable plugin — swap them in [configs/default.yaml](configs/default.yaml)
without touching code.

Open-source LLM default: **Ollama** (`llama3.1:8b`). OpenAI and Anthropic
plugins ship alongside, gated by env vars.

## What it does

| Surface | Workflow |
| --- | --- |
| **FraudAgent** | Scores each transaction against weighted rules (velocity, impossible travel, amount anomaly, new country, high-risk MCC, CNP-on-new-device, round-amount pattern) + adds the customer-risk-plugin score. Emits an `Alert` with action `block` / `review` / `monitor` / `allow`. LLM explains the verdict in plain language. |
| **EMIRecoveryAgent** | Filters loans past the grace period, prioritises by `DPD × outstanding`, segments each case (early reminder → soft follow-up → hardship review → escalation → legal → fraud-suspected), and drafts a personalised message via the configured LLM. Runs the message through a fair-collection compliance gate before sending. |
| **RiskAgent** | Customer-level risk score (rule-based plugin by default, ML stub included). |
| **ComplianceAgent** | KYC / PEP / sanctions / high-risk-country checks plus a structuring detector for cash-equivalent transactions. |
| **Orchestrator** | Wires the configured plugins, runs the right agent per request, and provides cross-agent flow (e.g. a fraud-flagged customer is auto-routed to the `FRAUD_SUSPECTED` recovery segment). |

## Architecture

```
                ┌───────────── configs/*.yaml ─────────────┐
                │  default.yaml  fraud_rules  emi_rules    │
                │                compliance.yaml           │
                └──────────────────┬───────────────────────┘
                                   │
                          ┌────────▼─────────┐
                          │  Orchestrator    │
                          └───────┬──────────┘
                                  │
        ┌───────────┬─────────────┼─────────────┬───────────┐
        ▼           ▼             ▼             ▼           ▼
    FraudAgent  EMIRecov     RiskAgent     Compliance   (your custom
                 Agent                       Agent       agent here)
        │           │             │             │
        └───────────┴─────────────┴─────────────┘
                          │
                          ▼
               ┌────────────────────┐
               │     plugins/       │
               │ llm | data | notif │
               │       | risk       │
               └────────────────────┘
```

### Plugins shipped

| Category | Plugins |
| --- | --- |
| LLM | `mock` (deterministic, default for tests), `ollama` (default runtime, open-source local), `openai`, `anthropic` |
| Data | `csv` (loads the bundled sample) — `postgres` / `rest` slots reserved in the registry |
| Notification | `log` (stderr JSON), `webhook`, `slack` |
| Risk | `rule_based` (default), `ml` (deterministic stub showing where to drop a real model) |

Add your own with three lines (see [examples/add_custom_plugin.py](examples/add_custom_plugin.py)).

## Quickstart

```powershell
git clone https://github.com/kumar1shailesh/AI-in-BFSI-Banking-Financial-Services-and-Insurance.git
cd AI-in-BFSI-Banking-Financial-Services-and-Insurance
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -e .

# Inspect what's available
bfsi plugins

# Score every transaction in the bundled sample data
bfsi fraud
bfsi fraud --output markdown --out-file fraud.md

# Run the EMI recovery workflow (LLM-drafted messages, compliance-gated)
bfsi emi
bfsi emi --send                              # also fires the notification plugin

# Run the compliance sweep (KYC / PEP / sanctions / high-risk country)
bfsi compliance

# Start the API server
copy .env.example .env                        # set BFSI_API_KEY
bfsi-serve                                    # http://127.0.0.1:8100/
```

## API

All POSTs require `X-Api-Key: $BFSI_API_KEY` unless `DISABLE_AUTH=true`.

| Endpoint | Purpose |
| --- | --- |
| `POST /fraud/score` | Score one or more transactions. Returns `[FraudVerdict]`. |
| `POST /fraud/score.md` | Same, but Markdown for PR comments / chat ops. |
| `POST /emi/recover` | Build recovery plans for all missed EMIs. |
| `POST /emi/recover.md` | Same, Markdown. |
| `POST /risk/score` | Customer-level risk score. |
| `POST /compliance/check` | KYC / PEP / sanctions for one customer. |
| `GET  /compliance/sweep` | All customers at once. |
| `GET  /health`, `GET /config`, `GET /docs` | Health, active config, Swagger UI. |

## Configuring the platform

Edit [configs/default.yaml](configs/default.yaml):

```yaml
plugins:
  llm: ollama          # ollama | openai | anthropic | mock
  data: csv
  notification: log    # log | webhook | slack
  risk: rule_based     # rule_based | ml

llm:
  ollama:
    base_url: http://localhost:11434
    model: llama3.1:8b
```

Fraud rule weights, thresholds, and high-risk MCCs live in
[configs/fraud_rules.yaml](configs/fraud_rules.yaml). EMI segmentation and
fair-collection guardrails live in [configs/emi_rules.yaml](configs/emi_rules.yaml).
AML / KYC settings live in [configs/compliance.yaml](configs/compliance.yaml).
None of these require a code change to retune.

## Tests

```powershell
pytest -q
```

The suite covers models, both engines, every plugin category (including the
registry discovery path), the compliance agent, the orchestrator end-to-end
against the bundled sample data, and every API endpoint via FastAPI's
`TestClient`.

## Docs

- [docs/architecture.md](docs/architecture.md) — component map + data flow.
- [docs/plugins.md](docs/plugins.md) — write your own plugin in three lines.
- [docs/fraud_rules.md](docs/fraud_rules.md) — every rule, weight, and tuning knob.
- [docs/emi_playbook.md](docs/emi_playbook.md) — segmentation, tone, escalation.
- [docs/compliance.md](docs/compliance.md) — KYC, AML, sanctions, structuring.
- [docs/api.md](docs/api.md) — request / response shapes.

## License

MIT
