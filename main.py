"""
Main entry point for the AI Account Manager Agent Harness.

Usage:
    # Start the API server
    python main.py serve

    # Run a specific objective
    python main.py run "Generate QBR for account acme-corp"

    # Run the renewal cycle
    python main.py renewals

    # Run full GTM cycle
    python main.py gtm --product contently
"""

import asyncio
import sys

import typer
import uvicorn
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()
app = typer.Typer(help="AI Account Manager — Multi-Agent Harness")


@app.command()
def serve(host: str = "0.0.0.0", port: int = 8000):
    """Start the API server."""
    console.print(Panel.fit(
        "[bold green]AI Account Manager — Agent Harness[/bold green]\n"
        f"Starting on {host}:{port}\n\n"
        "Agents:\n"
        "  • AccountManagerAgent — Playbook engine, diagnostics, renewals\n"
        "  • QBRAgent — Quarterly reviews, RAG status, metrics\n"
        "  • GTMAgent — AI-first go-to-market automation\n\n"
        "Docs: http://localhost:8000/docs",
        title="🚀 Agent Harness",
    ))
    uvicorn.run("api.main:app", host=host, port=port, reload=True)


@app.command()
def run(objective: str):
    """Run a high-level objective through the orchestrator."""
    async def _run():
        from harness.orchestrator import Orchestrator
        from harness.message_bus import MessageBus
        from agents.account_manager import AccountManagerAgent
        from agents.qbr_agent import QBRAgent
        from agents.gtm_agent import GTMAgent

        orchestrator = Orchestrator()
        orchestrator.register_agent(AccountManagerAgent(orchestrator.message_bus))
        orchestrator.register_agent(QBRAgent(orchestrator.message_bus))
        orchestrator.register_agent(GTMAgent(orchestrator.message_bus))
        await orchestrator.start()

        console.print(f"\n[bold]Objective:[/bold] {objective}\n")
        result = await orchestrator.run_objective(objective)

        console.print(Panel(str(result), title="Result", border_style="green"))
        await orchestrator.stop()

    asyncio.run(_run())


@app.command()
def renewals():
    """Run the renewal playbook across all accounts."""
    async def _run():
        from harness.orchestrator import Orchestrator
        from agents.account_manager import AccountManagerAgent

        orchestrator = Orchestrator()
        am = AccountManagerAgent(orchestrator.message_bus)
        orchestrator.register_agent(am)
        await orchestrator.start()

        console.print("[bold]Running renewal cycle across all accounts...[/bold]\n")
        result = await am.run({"action": "run_renewal_cycle", "params": {}})
        console.print(Panel(str(result), title="Renewal Cycle", border_style="blue"))
        await orchestrator.stop()

    asyncio.run(_run())


@app.command()
def gtm(product: str = "contently"):
    """Run a full AI-first GTM cycle."""
    async def _run():
        from harness.orchestrator import Orchestrator
        from agents.gtm_agent import GTMAgent

        orchestrator = Orchestrator()
        gtm_agent = GTMAgent(orchestrator.message_bus)
        orchestrator.register_agent(gtm_agent)
        await orchestrator.start()

        console.print(f"[bold]Running full GTM cycle for {product}...[/bold]\n")
        result = await gtm_agent.run({"action": "full_gtm_cycle", "params": {"product": product}})
        console.print(Panel(str(result), title=f"GTM Cycle — {product}", border_style="magenta"))
        await orchestrator.stop()

    asyncio.run(_run())


@app.command()
def qbr(account_id: str = "all"):
    """Generate a QBR for an account."""
    async def _run():
        from harness.orchestrator import Orchestrator
        from agents.qbr_agent import QBRAgent

        orchestrator = Orchestrator()
        qbr_agent = QBRAgent(orchestrator.message_bus)
        orchestrator.register_agent(qbr_agent)
        await orchestrator.start()

        console.print(f"[bold]Generating QBR for {account_id}...[/bold]\n")
        result = await qbr_agent.run({"action": "generate_qbr", "params": {"account_id": account_id}})
        console.print(Panel(str(result), title=f"QBR — {account_id}", border_style="cyan"))
        await orchestrator.stop()

    asyncio.run(_run())


@app.command()
def agents():
    """Show registered agents and their capabilities."""
    table = Table(title="Agent Harness — Registered Agents")
    table.add_column("Agent", style="bold")
    table.add_column("Role", style="dim")
    table.add_column("Tools", style="green")
    table.add_column("Objective")

    table.add_row(
        "AccountManagerAgent",
        "Replaces human AM",
        "health, playbook, diagnostics, renewals",
        "#1: Fully replace AM role with AI",
    )
    table.add_row(
        "QBRAgent",
        "Automates QBRs",
        "qbr, rag_status, wow_metrics, monthly_review",
        "#2: QBR automation with dashboard",
    )
    table.add_row(
        "GTMAgent",
        "AI-first GTM",
        "leads, campaigns, outreach, market_intel",
        "#3: AI-first GTM motion",
    )
    table.add_row(
        "Orchestrator",
        "Multi-agent coordination",
        "plan, execute, aggregate",
        "#4: Agent harness",
    )

    console.print(table)


if __name__ == "__main__":
    app()
