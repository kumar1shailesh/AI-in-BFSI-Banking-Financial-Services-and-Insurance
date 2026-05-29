# Fraud rule catalog

Every rule is declared in [configs/fraud_rules.yaml](../configs/fraud_rules.yaml)
and implemented in [src/bfsi_ai/engine/fraud_engine.py](../src/bfsi_ai/engine/fraud_engine.py).
Each triggered rule contributes its full `weight` to the score; the score is
clipped to `[0, 1]`.

| ID | Rule | Weight | What triggers it |
| --- | --- | --- | --- |
| F001 | high_amount_anomaly | 0.30 | Amount > mean + `stddev_multiplier × stddev` over ≥ `min_history` past txns |
| F002 | velocity_breach | 0.25 | More than `max_txns` in `window_minutes` |
| F003 | impossible_travel | 0.40 | Two countries within `min_minutes` |
| F004 | new_country | 0.10 | Customer's first transaction in that country |
| F005 | high_risk_merchant_category | 0.10 | `mcc` is in the gambling/crypto/adult/transfer block-list |
| F006 | card_not_present_with_new_device | 0.15 | CNP + device id never seen before |
| F007 | round_amount_pattern | 0.05 | Suspiciously round amount in the threshold list |
| R_CUST | customer_risk_baseline | up to 0.20 | Output of the configured risk plugin |

## Action thresholds

| Score range | Action | Notify? |
| --- | --- | --- |
| ≥ 0.85 | `block` | yes |
| 0.50 – 0.84 | `review` | yes |
| 0.25 – 0.49 | `monitor` | no |
| < 0.25 | `allow` | no |

Adjust thresholds in `fraud_rules.yaml::actions`.

## Tuning workflow

1. Run `bfsi fraud --output json --out-file run.json` against a labelled
   sample.
2. Compute precision / recall against the ground-truth labels.
3. Adjust rule weights or thresholds in YAML — no code change.
4. Re-run and compare. The deterministic rule layer is intentionally easy to
   defend in an audit.
