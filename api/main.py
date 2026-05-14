"""
FastAPI server — Exposes the Agent Harness via REST API.

Endpoints:
- /agents — List agents and their states
- /run — Execute a high-level objective through the orchestrator
- /account/{id}/health — Get account health assessment
- /account/{id}/playbook — Run playbook for an account
- /account/{id}/diagnostics — Get citation/click/coverage metrics
- /qbr/{account_id} — Generate QBR
- /qbr/{account_id}/rag — Get RAG status
- /qbr/{account_id}/wow — Week-over-week metrics
- /gtm/leads — Generate leads
- /gtm/campaign — Create campaign
- /gtm/outreach — Generate outreach sequence
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.requests import Request

from harness.orchestrator import Orchestrator
from harness.message_bus import MessageBus
from agents.account_manager import AccountManagerAgent
from agents.qbr_agent import QBRAgent
from agents.gtm_agent import GTMAgent

STATIC_DIR = Path(__file__).parent / "static"


# --- Lifespan ---

orchestrator: Orchestrator | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global orchestrator
    orchestrator = Orchestrator()

    # Register all agents
    am_agent = AccountManagerAgent(orchestrator.message_bus)
    qbr_agent = QBRAgent(orchestrator.message_bus)
    gtm_agent = GTMAgent(orchestrator.message_bus)

    orchestrator.register_agent(am_agent)
    orchestrator.register_agent(qbr_agent)
    orchestrator.register_agent(gtm_agent)

    await orchestrator.start()
    yield
    await orchestrator.stop()


# --- App ---

app = FastAPI(
    title="AI Account Manager — Agent Harness",
    description="Multi-agent system replacing the account manager role with AI",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RuntimeError)
async def runtime_error_handler(request: Request, exc: RuntimeError):
    """Return agent errors as JSON instead of raw 500."""
    return JSONResponse(
        status_code=503,
        content={"error": str(exc), "type": "agent_error"},
    )


# --- Request Models ---

class ObjectiveRequest(BaseModel):
    objective: str
    context: dict[str, Any] | None = None


class AccountRequest(BaseModel):
    account_id: str
    params: dict[str, Any] = {}


class GTMRequest(BaseModel):
    product: str = "contently"
    segment: str = "enterprise"
    params: dict[str, Any] = {}


# --- Endpoints ---

@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the dashboard UI."""
    html_file = STATIC_DIR / "index.html"
    return HTMLResponse(content=html_file.read_text(), status_code=200)


@app.get("/api/info")
async def api_info():
    """JSON API info endpoint."""
    return {
        "service": "AI Account Manager \u2014 Agent Harness",
        "version": "0.1.0",
        "agents": list(orchestrator.agents.keys()) if orchestrator else [],
        "description": "Multi-agent system for AI-first account management, QBR automation, and GTM",
    }


@app.get("/agents")
async def list_agents():
    """List all agents and their current states."""
    if not orchestrator:
        raise HTTPException(status_code=503, detail="Orchestrator not initialized")
    return orchestrator.get_agent_states()


@app.post("/run")
async def run_objective(request: ObjectiveRequest):
    """Execute a high-level objective through the multi-agent orchestrator."""
    if not orchestrator:
        raise HTTPException(status_code=503, detail="Orchestrator not initialized")
    result = await orchestrator.run_objective(request.objective, request.context)
    return result


# --- Account Manager Endpoints ---

@app.post("/account/health")
async def assess_account_health(request: AccountRequest):
    """Assess health for an account (empowers AM with AI health check)."""
    agent = orchestrator.agents.get("account_manager")
    if not agent:
        raise HTTPException(status_code=503, detail="Account Manager agent not available")
    result = await agent.run({
        "action": "assess_health",
        "params": {"account_id": request.account_id, **request.params},
    })
    return result


@app.post("/account/playbook")
async def run_playbook(request: AccountRequest):
    """Run renewal playbook for an account."""
    agent = orchestrator.agents.get("account_manager")
    if not agent:
        raise HTTPException(status_code=503, detail="Account Manager agent not available")
    result = await agent.run({
        "action": "run_playbook",
        "params": {"account_id": request.account_id, **request.params},
    })
    return result


@app.post("/account/diagnostics")
async def get_diagnostics(request: AccountRequest):
    """Get diagnostic metrics (citation vs clicks, content coverage)."""
    agent = orchestrator.agents.get("account_manager")
    if not agent:
        raise HTTPException(status_code=503, detail="Account Manager agent not available")
    result = await agent.run({
        "action": "compute_diagnostics",
        "params": {"account_id": request.account_id, **request.params},
    })
    return result


@app.post("/account/playbook/generate")
async def generate_playbook(request: GTMRequest):
    """Generate a new playbook from successful renewal patterns."""
    agent = orchestrator.agents.get("account_manager")
    if not agent:
        raise HTTPException(status_code=503, detail="Account Manager agent not available")
    result = await agent.run({
        "action": "generate_playbook",
        "params": {"product": request.product, "segment": request.segment},
    })
    return result


@app.post("/account/renewal-cycle")
async def run_renewal_cycle():
    """Run the renewal playbook across ALL accounts automatically."""
    agent = orchestrator.agents.get("account_manager")
    if not agent:
        raise HTTPException(status_code=503, detail="Account Manager agent not available")
    result = await agent.run({"action": "run_renewal_cycle", "params": {}})
    return result


# --- QBR Endpoints ---

@app.post("/qbr/generate")
async def generate_qbr(request: AccountRequest):
    """Generate a complete Quarterly Business Review."""
    agent = orchestrator.agents.get("qbr_agent")
    if not agent:
        raise HTTPException(status_code=503, detail="QBR agent not available")
    result = await agent.run({
        "action": "generate_qbr",
        "params": {"account_id": request.account_id, **request.params},
    })
    return result


@app.post("/qbr/rag-status")
async def get_rag_status(request: AccountRequest):
    """Get RAG (Red/Amber/Green) status for an account."""
    agent = orchestrator.agents.get("qbr_agent")
    if not agent:
        raise HTTPException(status_code=503, detail="QBR agent not available")
    result = await agent.run({
        "action": "compute_rag",
        "params": {"account_id": request.account_id, **request.params},
    })
    return result


@app.post("/qbr/wow-metrics")
async def get_wow_metrics(request: AccountRequest):
    """Get week-over-week metrics."""
    agent = orchestrator.agents.get("qbr_agent")
    if not agent:
        raise HTTPException(status_code=503, detail="QBR agent not available")
    result = await agent.run({
        "action": "wow_metrics",
        "params": {"account_id": request.account_id, **request.params},
    })
    return result


@app.post("/qbr/monthly-review")
async def monthly_review(request: AccountRequest):
    """Generate monthly review (reduces review time)."""
    agent = orchestrator.agents.get("qbr_agent")
    if not agent:
        raise HTTPException(status_code=503, detail="QBR agent not available")
    result = await agent.run({
        "action": "monthly_review",
        "params": {"account_id": request.account_id, **request.params},
    })
    return result


@app.post("/qbr/strategic-insights")
async def strategic_insights(request: AccountRequest):
    """Generate strategic insights for elevated conversations."""
    agent = orchestrator.agents.get("qbr_agent")
    if not agent:
        raise HTTPException(status_code=503, detail="QBR agent not available")
    result = await agent.run({
        "action": "strategic_insights",
        "params": {"account_id": request.account_id, **request.params},
    })
    return result


@app.post("/qbr/dashboard")
async def qbr_dashboard(request: AccountRequest):
    """Get dashboard data structure for QBR."""
    agent = orchestrator.agents.get("qbr_agent")
    if not agent:
        raise HTTPException(status_code=503, detail="QBR agent not available")
    result = await agent.run({
        "action": "dashboard_data",
        "params": {"account_id": request.account_id, **request.params},
    })
    return result


# --- GTM Endpoints ---

@app.post("/gtm/leads")
async def generate_leads(request: GTMRequest):
    """Generate qualified leads matching ICP."""
    agent = orchestrator.agents.get("gtm_agent")
    if not agent:
        raise HTTPException(status_code=503, detail="GTM agent not available")
    result = await agent.run({
        "action": "generate_leads",
        "params": {"product": request.product, "segment": request.segment, **request.params},
    })
    return result


@app.post("/gtm/campaign")
async def create_campaign(request: GTMRequest):
    """Create a new GTM campaign."""
    agent = orchestrator.agents.get("gtm_agent")
    if not agent:
        raise HTTPException(status_code=503, detail="GTM agent not available")
    result = await agent.run({
        "action": "create_campaign",
        "params": {"product": request.product, "segment": request.segment, **request.params},
    })
    return result


@app.post("/gtm/outreach")
async def create_outreach(request: GTMRequest):
    """Generate a multi-touch outreach sequence."""
    agent = orchestrator.agents.get("gtm_agent")
    if not agent:
        raise HTTPException(status_code=503, detail="GTM agent not available")
    result = await agent.run({
        "action": "create_outreach",
        "params": {"product": request.product, **request.params},
    })
    return result


@app.post("/gtm/market-intel")
async def market_intelligence(request: GTMRequest):
    """Gather competitive and market intelligence."""
    agent = orchestrator.agents.get("gtm_agent")
    if not agent:
        raise HTTPException(status_code=503, detail="GTM agent not available")
    result = await agent.run({
        "action": "market_intelligence",
        "params": {"product": request.product, **request.params},
    })
    return result


@app.post("/gtm/full-cycle")
async def full_gtm_cycle(request: GTMRequest):
    """Run a complete AI-first GTM cycle."""
    agent = orchestrator.agents.get("gtm_agent")
    if not agent:
        raise HTTPException(status_code=503, detail="GTM agent not available")
    result = await agent.run({
        "action": "full_gtm_cycle",
        "params": {"product": request.product, **request.params},
    })
    return result


# --- Health & Messaging ---

@app.get("/messages")
async def get_messages(topic: str | None = None, limit: int = 50):
    """Get recent inter-agent messages."""
    if not orchestrator:
        raise HTTPException(status_code=503, detail="Orchestrator not initialized")
    messages = orchestrator.message_bus.get_history(topic=topic, limit=limit)
    return [m.model_dump() for m in messages]


@app.get("/health")
async def health_check():
    return {"status": "healthy", "agents_active": len(orchestrator.agents) if orchestrator else 0}
