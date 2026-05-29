"""Generate recovery plans for every missed EMI in the sample portfolio.

Run:
    python examples/recover_emis.py
"""
from __future__ import annotations

from bfsi_ai.agents import Orchestrator
from bfsi_ai.reporters import to_markdown


def main() -> None:
    orch = Orchestrator()
    plans = orch.run_emi_recovery(send=False)
    print(to_markdown(plans))


if __name__ == "__main__":
    main()
