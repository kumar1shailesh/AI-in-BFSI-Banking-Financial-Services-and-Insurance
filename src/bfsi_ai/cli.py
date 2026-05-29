from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from bfsi_ai.agents import Orchestrator
from bfsi_ai.models import Action
from bfsi_ai.reporters import to_json, to_markdown

app = typer.Typer(add_completion=False, help="BFSI Agentic AI — fraud + EMI recovery")
console = Console()

_ACTION_STYLE = {
    Action.BLOCK: "bold red",
    Action.REVIEW: "yellow",
    Action.MONITOR: "cyan",
    Action.ALLOW: "green",
}


@app.command()
def fraud(
    customer_id: str | None = typer.Option(None, help="Limit scoring to one customer"),
    output: str = typer.Option("table", "--output", "-o", help="table|json|markdown"),
    out_file: Path = typer.Option(None, "--out-file"),
) -> None:
    """Score transactions loaded from the configured data plugin."""
    orch = Orchestrator()
    txns = list(orch.data_plugin.transactions(customer_id=customer_id))
    if not txns:
        console.print("[yellow]no transactions to score[/yellow]")
        raise typer.Exit(0)

    verdicts = orch.score_transactions(txns)

    if output == "json":
        rendered = to_json(verdicts)
    elif output == "markdown":
        rendered = to_markdown(verdicts)
    else:
        rendered = None
        t = Table(title=f"Fraud verdicts ({len(verdicts)})")
        t.add_column("Txn"); t.add_column("Customer"); t.add_column("Amount")
        t.add_column("Score"); t.add_column("Action"); t.add_column("Rules", overflow="fold")
        for v in verdicts:
            t.add_row(
                v.transaction.txn_id,
                v.transaction.customer_id,
                f"{v.transaction.amount:.0f} {v.transaction.currency}",
                f"{v.score:.2f}",
                f"[{_ACTION_STYLE[v.action]}]{v.action.value}[/]",
                ", ".join(h.name for h in v.rule_hits) or "-",
            )
        console.print(t)

    if rendered is not None:
        if out_file:
            out_file.write_text(rendered, encoding="utf-8")
            console.print(f"[green]wrote[/green] {out_file}")
        else:
            print(rendered)


@app.command("emi")
def emi_recover(
    send: bool = typer.Option(False, "--send", help="Actually fire the notification plugin"),
    output: str = typer.Option("table", "--output", "-o"),
    out_file: Path = typer.Option(None, "--out-file"),
) -> None:
    """Generate recovery plans for missed EMIs (and optionally send them)."""
    orch = Orchestrator()
    plans = orch.run_emi_recovery(send=send)
    if not plans:
        console.print("[green]no missed EMIs[/green]")
        raise typer.Exit(0)

    if output == "json":
        rendered = to_json(plans)
    elif output == "markdown":
        rendered = to_markdown(plans)
    else:
        rendered = None
        t = Table(title=f"Recovery plans ({len(plans)})")
        t.add_column("Loan"); t.add_column("Customer"); t.add_column("Segment")
        t.add_column("Tone"); t.add_column("Compliant"); t.add_column("Next step", overflow="fold")
        for p in plans:
            t.add_row(
                p.loan_id, p.customer_id, p.segment_id, p.tone,
                "yes" if p.compliant else "[red]NO[/red]",
                p.next_step,
            )
        console.print(t)

    if rendered is not None:
        if out_file:
            out_file.write_text(rendered, encoding="utf-8")
            console.print(f"[green]wrote[/green] {out_file}")
        else:
            print(rendered)


@app.command()
def compliance() -> None:
    """Run the compliance sweep over every customer."""
    orch = Orchestrator()
    issues = orch.compliance_sweep()
    if not issues:
        console.print("[green]no compliance issues[/green]")
        return
    t = Table(title=f"Compliance issues ({len(issues)} customers)")
    t.add_column("Customer"); t.add_column("Issues")
    for cid, iss in issues.items():
        t.add_row(cid, ", ".join(iss))
    console.print(t)


@app.command("plugins")
def list_plugins_cmd() -> None:
    """Show every plugin available, grouped by category."""
    from bfsi_ai.plugins import list_plugins

    for cat in ("llm", "data", "notification", "risk"):
        console.print(f"[bold]{cat}[/bold]: " + ", ".join(list_plugins(cat)))


if __name__ == "__main__":
    app()
