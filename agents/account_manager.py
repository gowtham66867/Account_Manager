"""
Account Manager Agent — AI-powered assistant that empowers the AM role.

Core responsibilities:
1. Playbook Engine: Codifies renewal playbooks from successful patterns
2. Diagnostic Metrics: Tracks citation vs clicks, AI content coverage
3. Renewal Orchestration: Runs the playbook across all accounts automatically
4. Health Scoring: Continuously monitors account health signals

Goal: Empower the account manager role with AI,
scaling capabilities across all accounts automatically.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from pydantic import BaseModel, Field
import structlog

from harness.base_agent import BaseAgent, AgentTool
from harness.message_bus import MessageBus, MessagePriority

logger = structlog.get_logger()


# --- Data Models ---

class AccountHealth(BaseModel):
    """Health score for a single account."""
    account_id: str
    account_name: str
    health_score: float  # 0-100
    citation_rate: float  # % of content getting citations
    click_through_rate: float
    content_coverage: float  # % of topics covered by AI content
    renewal_date: datetime
    risk_level: str  # green | yellow | red
    last_engagement: datetime
    mrr: float


class PlaybookStep(BaseModel):
    """A single step in a renewal/engagement playbook."""
    order: int
    trigger: str  # condition that activates this step
    action: str
    channel: str  # email | slack | call | dashboard
    template: str
    timing: str  # e.g., "30 days before renewal"
    success_criteria: str


class Playbook(BaseModel):
    """A codified playbook derived from successful renewals."""
    id: str
    name: str
    product: str  # contently | kayako
    segment: str  # enterprise | mid-market | smb
    steps: list[PlaybookStep] = []
    success_rate: float = 0.0
    accounts_applied: int = 0
    last_updated: datetime = Field(default_factory=datetime.utcnow)


class DiagnosticMetrics(BaseModel):
    """Core diagnostic metrics for content performance."""
    account_id: str
    period: str  # e.g., "2024-Q1"
    citations: int
    clicks: int
    citation_vs_click_ratio: float
    ai_content_coverage_pct: float
    topics_covered: list[str] = []
    topics_gap: list[str] = []
    engagement_trend: str  # improving | stable | declining


# --- Agent Implementation ---

class AccountManagerAgent(BaseAgent):
    """
    AI Account Manager — empowers AMs with AI-driven automation.
    
    Runs playbooks, monitors health, triggers interventions,
    and scales across all accounts without human bottleneck.
    """

    def __init__(self, message_bus: MessageBus):
        super().__init__(name="account_manager", message_bus=message_bus)
        self.playbooks: dict[str, Playbook] = {}
        self.account_health: dict[str, AccountHealth] = {}
        self._register_tools()

    def _build_system_prompt(self) -> str:
        return """You are an AI Account Manager for Contently and Kayako SaaS products.

Your role is to EMPOWER account managers with AI-driven capabilities. You:
1. Monitor all accounts continuously via diagnostic metrics
2. Run codified playbooks for renewals, upsells, and retention
3. Track citation vs click rates and AI content coverage
4. Proactively intervene when accounts show risk signals
5. Scale the same quality of account management to ALL accounts

You think in terms of:
- Account health scores (0-100)
- Renewal probability
- Engagement trends
- Content performance (citations, clicks, coverage)
- Playbook adherence and optimization

Always provide specific, actionable recommendations with data backing."""

    def _register_tools(self):
        self.register_tool(AgentTool(
            name="assess_account_health",
            description="Calculate health score for an account based on all available signals",
            parameters={"account_id": "str"},
        ))
        self.register_tool(AgentTool(
            name="run_playbook",
            description="Execute a renewal/engagement playbook for an account",
            parameters={"account_id": "str", "playbook_id": "str"},
        ))
        self.register_tool(AgentTool(
            name="compute_diagnostics",
            description="Compute citation vs clicks and content coverage metrics",
            parameters={"account_id": "str", "period": "str"},
        ))
        self.register_tool(AgentTool(
            name="generate_playbook",
            description="Analyze successful renewals and generate a new playbook",
            parameters={"segment": "str", "product": "str"},
        ))
        self.register_tool(AgentTool(
            name="trigger_intervention",
            description="Trigger a proactive intervention for an at-risk account",
            parameters={"account_id": "str", "reason": "str"},
        ))

    async def execute(self, task: dict[str, Any]) -> dict[str, Any]:
        """Route task to appropriate handler."""
        action = task.get("action", "analyze")
        params = task.get("params", {})

        handlers = {
            "assess_health": self._assess_health,
            "run_playbook": self._run_playbook,
            "compute_diagnostics": self._compute_diagnostics,
            "generate_playbook": self._generate_playbook,
            "run_renewal_cycle": self._run_renewal_cycle,
            "analyze": self._analyze,
        }

        handler = handlers.get(action, self._analyze)
        return await handler(params)

    async def _assess_health(self, params: dict[str, Any]) -> dict[str, Any]:
        """Assess health for a specific account or all accounts."""
        account_id = params.get("account_id")

        prompt = f"""Assess the health of account {account_id}.
Consider these dimensions:
1. Content performance (citation rate, click-through)
2. AI content coverage (topics covered vs gaps)
3. Engagement recency and trend
4. Renewal timeline proximity
5. Support ticket volume and sentiment

Provide a health score 0-100 and risk classification (green/yellow/red).
Include specific recommendations for improvement."""

        analysis = await self.think(prompt, context=params)

        # Emit health assessment to other agents
        await self.emit(
            topic="account.health_assessed",
            payload={"account_id": account_id, "analysis": analysis},
            priority=MessagePriority.NORMAL,
        )

        return {"account_id": account_id, "analysis": analysis, "action": "health_assessed"}

    async def _run_playbook(self, params: dict[str, Any]) -> dict[str, Any]:
        """Execute a playbook against an account."""
        account_id = params.get("account_id")
        playbook_id = params.get("playbook_id", "default_renewal")

        playbook = self.playbooks.get(playbook_id)
        if not playbook:
            # Generate a default playbook on the fly
            playbook = await self._create_default_playbook(params.get("segment", "mid-market"))

        prompt = f"""Execute playbook '{playbook.name}' for account {account_id}.

Playbook steps:
{[f"{s.order}. [{s.timing}] {s.action} via {s.channel}" for s in playbook.steps]}

Determine:
1. Which step should fire next based on current account state
2. What specific content/message to send
3. Success criteria to watch for
4. Escalation triggers if no response"""

        execution_plan = await self.think(prompt, context=params)

        await self.emit(
            topic="playbook.executed",
            payload={"account_id": account_id, "playbook_id": playbook_id, "plan": execution_plan},
        )

        return {
            "account_id": account_id,
            "playbook": playbook_id,
            "execution_plan": execution_plan,
            "status": "executed",
        }

    async def _compute_diagnostics(self, params: dict[str, Any]) -> dict[str, Any]:
        """Compute core diagnostic metrics (citation vs clicks, coverage)."""
        account_id = params.get("account_id")
        period = params.get("period", "current_quarter")

        prompt = f"""Compute diagnostic metrics for account {account_id} for period {period}.

Required metrics:
1. Citation count — how often the content is cited/referenced
2. Click count — direct clicks on content
3. Citation vs Click ratio — indicates content authority vs traffic
4. AI Content Coverage % — what % of the account's topic universe is covered
5. Topic gaps — topics that should have content but don't
6. Engagement trend — improving, stable, or declining

Provide specific numbers and trend analysis.
Flag any metrics that are below threshold (citations < 10/mo, coverage < 60%)."""

        diagnostics = await self.think(prompt, context=params)

        return {
            "account_id": account_id,
            "period": period,
            "diagnostics": diagnostics,
            "metric_type": "citation_vs_clicks_and_coverage",
        }

    async def _generate_playbook(self, params: dict[str, Any]) -> dict[str, Any]:
        """Generate a new playbook from successful renewal patterns."""
        segment = params.get("segment", "mid-market")
        product = params.get("product", "contently")

        prompt = f"""Analyze successful renewal patterns for {product} {segment} accounts
and generate a codified playbook.

A successful renewal playbook should include:
1. Early engagement touchpoints (90-60 days before renewal)
2. Value demonstration moments (usage reports, ROI calculations)
3. Risk detection triggers (declining usage, support escalations)
4. Proactive intervention actions
5. Negotiation framework (pricing, expansion opportunities)
6. Close sequence (contract, legal, finance alignment)

Each step needs:
- Trigger condition
- Action to take
- Channel (email/slack/call/dashboard)
- Message template
- Success criteria
- Timing relative to renewal date

Generate a complete playbook optimized for {segment} {product} accounts."""

        playbook_spec = await self.think(prompt)

        return {
            "segment": segment,
            "product": product,
            "playbook": playbook_spec,
            "status": "generated",
        }

    async def _run_renewal_cycle(self, params: dict[str, Any]) -> dict[str, Any]:
        """Run the renewal playbook across ALL accounts automatically."""
        prompt = """Identify all accounts approaching renewal (next 90 days).
For each account:
1. Compute health score
2. Select appropriate playbook based on segment/health
3. Determine current playbook step
4. Execute the next action
5. Log results and update state

This is the SCALE mechanism — applying the same quality AM work
to every account without human bottleneck."""

        cycle_plan = await self.think(prompt, context=params)

        await self.emit(
            topic="renewal.cycle_completed",
            payload={"plan": cycle_plan},
            priority=MessagePriority.HIGH,
        )

        return {"status": "renewal_cycle_executed", "plan": cycle_plan}

    async def _analyze(self, params: dict[str, Any]) -> dict[str, Any]:
        """General analysis fallback."""
        objective = params.get("objective", "Analyze current account portfolio")
        analysis = await self.think(objective, context=params)
        return {"analysis": analysis, "params": params}

    async def _create_default_playbook(self, segment: str) -> Playbook:
        """Create a default renewal playbook."""
        playbook = Playbook(
            id="default_renewal",
            name=f"Default Renewal Playbook ({segment})",
            product="contently",
            segment=segment,
            steps=[
                PlaybookStep(
                    order=1,
                    trigger="90 days before renewal",
                    action="Send usage report + ROI summary",
                    channel="email",
                    template="renewal_90day_value",
                    timing="-90d",
                    success_criteria="Email opened, report viewed",
                ),
                PlaybookStep(
                    order=2,
                    trigger="60 days before renewal OR health_score < 70",
                    action="Schedule strategic review call",
                    channel="email",
                    template="renewal_60day_review",
                    timing="-60d",
                    success_criteria="Meeting scheduled",
                ),
                PlaybookStep(
                    order=3,
                    trigger="45 days before renewal",
                    action="Present expansion opportunities",
                    channel="dashboard",
                    template="renewal_expansion_pitch",
                    timing="-45d",
                    success_criteria="Expansion discussed",
                ),
                PlaybookStep(
                    order=4,
                    trigger="30 days before renewal",
                    action="Send renewal proposal",
                    channel="email",
                    template="renewal_proposal",
                    timing="-30d",
                    success_criteria="Proposal reviewed",
                ),
                PlaybookStep(
                    order=5,
                    trigger="14 days before renewal AND not signed",
                    action="Escalation: direct outreach with incentive",
                    channel="call",
                    template="renewal_escalation",
                    timing="-14d",
                    success_criteria="Contract signed",
                ),
            ],
            success_rate=0.82,
        )
        self.playbooks[playbook.id] = playbook
        return playbook
