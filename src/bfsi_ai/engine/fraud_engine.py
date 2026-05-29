from __future__ import annotations

import statistics
import uuid
from datetime import datetime, timezone
from typing import Iterable

from bfsi_ai.config import load_fraud_rules
from bfsi_ai.models import (
    Action,
    Alert,
    Customer,
    FraudVerdict,
    RuleHit,
    Severity,
    Transaction,
)


class FraudEngine:
    """Rule-based real-time fraud scoring with optional LLM explanation.

    Each rule is evaluated against the current transaction in the context of
    the customer's history. Rules contribute weighted scores; total is the
    sum clipped to [0, 1]. The action (block/review/monitor) is decided by
    thresholds from `configs/fraud_rules.yaml`.
    """

    def __init__(self, llm=None, risk_plugin=None) -> None:
        self.llm = llm
        self.risk_plugin = risk_plugin
        self._cfg = load_fraud_rules()
        self._rules = self._cfg.get("rules") or []
        self._actions = sorted(
            self._cfg.get("actions") or [],
            key=lambda a: float(a.get("threshold", 0)),
            reverse=True,
        )

    # ─────────────────────────────── public api ─────────────────────────────
    def evaluate(
        self,
        txn: Transaction,
        history: Iterable[Transaction],
        customer: Customer | None = None,
    ) -> FraudVerdict:
        history_list = sorted(history, key=lambda t: t.timestamp)

        hits: list[RuleHit] = []
        for rule in self._rules:
            hit = self._apply_rule(rule, txn, history_list)
            if hit:
                hits.append(hit)

        # Add customer-level risk score from the configured risk plugin.
        if customer and self.risk_plugin:
            risk = float(self.risk_plugin.score_customer(customer))
            if risk > 0:
                hits.append(RuleHit(
                    rule_id="R_CUST",
                    name="customer_risk_baseline",
                    weight=0.20,
                    contributed=round(min(risk * 0.20, 0.20), 4),
                    evidence=f"customer_risk={risk:.2f}",
                ))

        score = round(min(sum(h.contributed for h in hits), 1.0), 4)
        action = self._action_for(score)
        explanation = self._explain(txn, hits, score, action, customer)
        alert = None
        if action in {Action.BLOCK, Action.REVIEW}:
            alert = Alert(
                alert_id=f"ALR-{uuid.uuid4().hex[:8].upper()}",
                kind="fraud",
                severity=self._severity_for(score),
                score=score,
                action=action,
                subject_id=txn.txn_id,
                customer_id=txn.customer_id,
                rule_hits=hits,
                explanation=explanation,
                created_at=datetime.now(timezone.utc),
                extras={"amount": txn.amount, "currency": txn.currency},
            )

        return FraudVerdict(
            transaction=txn,
            score=score,
            action=action,
            rule_hits=hits,
            explanation=explanation,
            alert=alert,
        )

    # ─────────────────────────────── helpers ────────────────────────────────
    def _apply_rule(
        self, rule: dict, txn: Transaction, history: list[Transaction]
    ) -> RuleHit | None:
        name = rule.get("name")
        weight = float(rule.get("weight", 0))
        params = rule.get("params") or {}
        evidence = ""
        triggered = False

        if name == "high_amount_anomaly":
            min_h = int(params.get("min_history", 5))
            mult = float(params.get("stddev_multiplier", 3.0))
            amounts = [t.amount for t in history if t.amount > 0]
            if len(amounts) >= min_h:
                mu = statistics.mean(amounts)
                sd = statistics.pstdev(amounts) or 1e-6
                if txn.amount > mu + mult * sd:
                    triggered = True
                    evidence = f"amount={txn.amount:.0f}, mu={mu:.0f}, sd={sd:.0f}"

        elif name == "velocity_breach":
            window = int(params.get("window_minutes", 10))
            max_n = int(params.get("max_txns", 5))
            window_start = txn.timestamp.timestamp() - window * 60
            # Include the current transaction itself in the count so the rule
            # matches the intuitive reading of "N transactions in <window>".
            count = 1 + sum(1 for t in history if t.timestamp.timestamp() >= window_start)
            if count >= max_n:
                triggered = True
                evidence = f"{count} txns in {window}m"

        elif name == "impossible_travel":
            min_min = int(params.get("min_minutes", 60))
            prior = next((t for t in reversed(history) if t.country and t.country != txn.country), None)
            if prior:
                delta = (txn.timestamp - prior.timestamp).total_seconds() / 60
                if 0 < delta < min_min:
                    triggered = True
                    evidence = f"{prior.country}→{txn.country} in {delta:.0f}m"

        elif name == "new_country":
            countries = {t.country for t in history if t.country}
            if txn.country and countries and txn.country not in countries:
                triggered = True
                evidence = f"new country {txn.country} vs {sorted(countries)[:3]}"

        elif name == "high_risk_merchant_category":
            block = set(params.get("mcc_blocklist", []))
            if txn.mcc and txn.mcc in block:
                triggered = True
                evidence = f"mcc={txn.mcc}"

        elif name == "card_not_present_with_new_device":
            if not txn.card_present and txn.device_id:
                known = {t.device_id for t in history if t.device_id}
                if txn.device_id not in known:
                    triggered = True
                    evidence = f"new device {txn.device_id} on CNP"

        elif name == "round_amount_pattern":
            thresholds = set(params.get("thresholds", []))
            if txn.amount in thresholds or (txn.is_round and txn.amount >= 5000):
                triggered = True
                evidence = f"round amount {txn.amount}"

        if not triggered:
            return None
        return RuleHit(
            rule_id=rule.get("id", "?"),
            name=name or "?",
            weight=weight,
            contributed=round(weight, 4),
            evidence=evidence,
        )

    def _action_for(self, score: float) -> Action:
        for entry in self._actions:
            if score >= float(entry.get("threshold", 0)):
                a = str(entry.get("action", "monitor")).lower()
                return Action(a) if a in {a.value for a in Action} else Action.MONITOR
        return Action.ALLOW

    @staticmethod
    def _severity_for(score: float) -> Severity:
        if score >= 0.85:
            return Severity.CRITICAL
        if score >= 0.6:
            return Severity.HIGH
        if score >= 0.35:
            return Severity.MEDIUM
        return Severity.LOW

    def _explain(
        self,
        txn: Transaction,
        hits: list[RuleHit],
        score: float,
        action: Action,
        customer: Customer | None,
    ) -> str:
        base = self._rule_summary(txn, hits, score, action)
        if not self.llm or action == Action.ALLOW:
            return base
        # LLM enrichment is optional — failure must not break the verdict.
        try:
            system = (
                "You are a BFSI fraud analyst. Given a transaction, a list of "
                "rule hits, and the recommended action, write 2-3 sentences "
                "summarising why this transaction looks suspicious or safe. "
                "Plain language, no PII, no exclamation marks."
            )
            prompt = (
                f"Transaction: {txn.model_dump_json()}\n"
                f"Customer: {customer.model_dump_json() if customer else 'unknown'}\n"
                f"Score: {score}\nAction: {action.value}\n"
                f"Rule hits:\n"
                + "\n".join(f"- {h.rule_id} {h.name} (+{h.contributed}) {h.evidence}" for h in hits)
                + "\n\nWrite the analyst note now."
            )
            llm_note = self.llm.generate(prompt, system=system).strip()
            if llm_note:
                return f"{base}\n\nAnalyst note: {llm_note}"
        except Exception:
            pass
        return base

    @staticmethod
    def _rule_summary(
        txn: Transaction, hits: list[RuleHit], score: float, action: Action
    ) -> str:
        if not hits:
            return f"No rule hits. Score 0.00 → action={action.value}."
        bullets = "; ".join(f"{h.name} (+{h.contributed:.2f}, {h.evidence})" for h in hits)
        return (
            f"Txn {txn.txn_id} amount={txn.amount} {txn.currency} country={txn.country} "
            f"channel={txn.channel}. Hits: {bullets}. Score {score:.2f} → {action.value}."
        )
