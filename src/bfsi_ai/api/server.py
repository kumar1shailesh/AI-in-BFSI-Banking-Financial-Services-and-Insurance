from __future__ import annotations

from typing import Iterable

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse, PlainTextResponse
from pydantic import BaseModel

from bfsi_ai import __version__
from bfsi_ai.agents import Orchestrator
from bfsi_ai.api.auth import require_api_key
from bfsi_ai.config import load_main_config, settings
from bfsi_ai.models import Customer, FraudVerdict, RecoveryPlan, Transaction
from bfsi_ai.plugins import list_plugins
from bfsi_ai.reporters import to_markdown

api = FastAPI(
    title="BFSI Agentic AI",
    version=__version__,
    description="Plug-and-play fraud detection + EMI recovery for BFSI.",
)

# A single orchestrator instance is fine — it owns lightweight plugin
# objects and is safe to share.
_ORCH = Orchestrator()


class FraudScoreRequest(BaseModel):
    transactions: list[Transaction]


class FraudScoreResponse(BaseModel):
    verdicts: list[FraudVerdict]


class RecoveryRunRequest(BaseModel):
    send: bool = False


class RecoveryRunResponse(BaseModel):
    plans: list[RecoveryPlan]


class CustomerRiskRequest(BaseModel):
    customer: Customer


class ComplianceCheckRequest(BaseModel):
    customer: Customer


@api.get("/health")
def health() -> dict:
    return {
        "ok": True,
        "version": __version__,
        "plugins": {cat: list_plugins(cat) for cat in ("llm", "data", "notification", "risk")},
    }


@api.get("/config")
def config(_=Depends(require_api_key)) -> dict:
    return load_main_config()


@api.post("/fraud/score", response_model=FraudScoreResponse)
def fraud_score(req: FraudScoreRequest, _=Depends(require_api_key)) -> FraudScoreResponse:
    if not req.transactions:
        raise HTTPException(status_code=400, detail="transactions list is empty")
    verdicts = _ORCH.score_transactions(req.transactions)
    return FraudScoreResponse(verdicts=verdicts)


@api.post("/fraud/score.md", response_class=PlainTextResponse)
def fraud_score_md(req: FraudScoreRequest, _=Depends(require_api_key)) -> str:
    if not req.transactions:
        raise HTTPException(status_code=400, detail="transactions list is empty")
    return to_markdown(_ORCH.score_transactions(req.transactions))


@api.post("/emi/recover", response_model=RecoveryRunResponse)
def emi_recover(req: RecoveryRunRequest, _=Depends(require_api_key)) -> RecoveryRunResponse:
    plans = _ORCH.run_emi_recovery(send=req.send)
    return RecoveryRunResponse(plans=plans)


@api.post("/emi/recover.md", response_class=PlainTextResponse)
def emi_recover_md(req: RecoveryRunRequest, _=Depends(require_api_key)) -> str:
    return to_markdown(_ORCH.run_emi_recovery(send=req.send))


@api.post("/risk/score")
def risk_score(req: CustomerRiskRequest, _=Depends(require_api_key)) -> dict:
    score = _ORCH.risk_agent.score(req.customer)
    return {"customer_id": req.customer.customer_id, "score": round(score, 4)}


@api.post("/compliance/check")
def compliance_check(req: ComplianceCheckRequest, _=Depends(require_api_key)) -> dict:
    issues = _ORCH.compliance_agent.check_customer(req.customer)
    return {"customer_id": req.customer.customer_id, "issues": issues}


@api.get("/compliance/sweep")
def compliance_sweep(_=Depends(require_api_key)) -> dict:
    return _ORCH.compliance_sweep()


@api.get("/", response_class=HTMLResponse)
def dashboard() -> str:
    return _DASHBOARD


_DASHBOARD = """\
<!doctype html><html><head><title>BFSI Agentic AI</title>
<style>
 body { font-family: system-ui, sans-serif; max-width: 760px; margin: 40px auto; color: #222; }
 code { background: #f4f4f4; padding: 2px 6px; border-radius: 4px; }
 ul { line-height: 1.7; } h1 { margin-bottom: 0; } small { color: #888; }
</style></head>
<body>
<h1>BFSI Agentic AI</h1>
<small>API up. Swagger at <a href="/docs">/docs</a>.</small>
<h2>Endpoints</h2>
<ul>
 <li><code>POST /fraud/score</code> — score one or more transactions</li>
 <li><code>POST /fraud/score.md</code> — same, Markdown report</li>
 <li><code>POST /emi/recover</code> — draft recovery plans for missed EMIs</li>
 <li><code>POST /emi/recover.md</code> — same, Markdown report</li>
 <li><code>POST /risk/score</code> — customer-level risk</li>
 <li><code>POST /compliance/check</code> — KYC / sanctions / PEP</li>
 <li><code>GET /compliance/sweep</code> — every customer at once</li>
 <li><code>GET /health</code>, <code>GET /config</code></li>
</ul>
<p>All POSTs require <code>X-Api-Key</code>.</p>
</body></html>
"""


def main() -> None:
    import uvicorn

    uvicorn.run("bfsi_ai.api.server:api", host=settings.host, port=settings.port)


if __name__ == "__main__":
    main()
