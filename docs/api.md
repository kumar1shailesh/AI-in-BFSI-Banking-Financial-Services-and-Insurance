# HTTP API reference

Auth: every POST requires `X-Api-Key: $BFSI_API_KEY` unless `DISABLE_AUTH=true`
in the environment (local dev only). 401 on bad key; 503 if the server is
running without a key configured.

## `POST /fraud/score`

```json
{
  "transactions": [
    {
      "txn_id": "T-1",
      "customer_id": "CUST-001",
      "amount": 75000,
      "currency": "INR",
      "country": "RU",
      "timestamp": "2026-05-25T03:15:00",
      "device_id": "dev-X",
      "card_present": false,
      "channel": "ecom",
      "mcc": "7995"
    }
  ]
}
```

Response:

```json
{
  "verdicts": [
    {
      "transaction": {...},
      "score": 0.92,
      "action": "block",
      "rule_hits": [
        {"rule_id": "F001", "name": "high_amount_anomaly", "weight": 0.30, "contributed": 0.30, "evidence": "amount=75000, mu=920, sd=170"},
        {"rule_id": "F004", "name": "new_country", "weight": 0.10, "contributed": 0.10, "evidence": "new country RU vs ['IN']"}
      ],
      "explanation": "Txn T-1 amount=75000 INR country=RU channel=ecom...",
      "alert": { ... }
    }
  ]
}
```

`POST /fraud/score.md` returns the same data rendered as Markdown.

## `POST /emi/recover`

```json
{ "send": false }
```

Response: `{ "plans": [RecoveryPlan, ...] }` — one entry per missed EMI.
With `send=true` the orchestrator fires the configured notification
plugin for every compliant plan.

`POST /emi/recover.md` for Markdown.

## `POST /risk/score`

```json
{ "customer": { "customer_id": "CUST-001", "name": "Asha Patel", "risk_segment": "low" } }
```

Response: `{ "customer_id": "CUST-001", "score": 0.10 }`.

## `POST /compliance/check`

Same body as `/risk/score`. Returns `{ "customer_id": "...", "issues": [...] }`
where issue codes are one of `SANCTIONED`, `PEP_REVIEW`, `KYC_INCOMPLETE`,
`HIGH_RISK_COUNTRY`.

## `GET /compliance/sweep`

Returns a map of `{ customer_id: [issue_codes] }` for every customer the
data plugin returns. Used by ops for batch review.

## `GET /health`

```json
{ "ok": true, "version": "0.1.0", "plugins": {"llm": ["anthropic", "mock", "ollama", "openai"], ...} }
```

## `GET /config`

Returns the active `default.yaml` content. Useful for verifying that the
running pod is using the intended plugin selection.

## `GET /`

Tiny HTML dashboard with links to `/docs` (Swagger), endpoint list, and
plugin status.
