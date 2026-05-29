"""Smoke-test the fraud engine end-to-end against the bundled sample data.

Run:
    python examples/detect_fraud.py
"""
from __future__ import annotations

from bfsi_ai.agents import Orchestrator
from bfsi_ai.reporters import to_markdown


def main() -> None:
    orch = Orchestrator()
    txns = list(orch.data_plugin.transactions())
    verdicts = orch.score_transactions(txns)
    print(to_markdown(verdicts))


if __name__ == "__main__":
    main()
