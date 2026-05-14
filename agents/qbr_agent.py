"""
QBR Automation Agent — Automates Quarterly Business Reviews.

Core responsibilities:
1. Dashboard generation: RAG status, P1/P2 counts, delivered features, WoW metrics
2. Monthly review prep: Reduces review time by auto-generating all materials
3. Strategic elevation: Surfaces insights that elevate quarterly conversations
4. Trend analysis: Week-over-week, month-over-month tracking

Objective: Fully automate Quarterly Business Reviews with AI-driven insights.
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

class RAGStatus(BaseModel):
    """Red/Amber/Green status for an account or metric."""
    category: str
    status: str  # red | amber | green
    reason: str
    metric_value: float | None = None
    threshold: float | None = None
    trend: str = "stable"  # improving | stable | declining


class TicketCounts(BaseModel):
    """P1/P2 ticket counts for QBR reporting."""
    period: str
    p1_count: int
    p2_count: int
    p1_resolved: int
    p2_resolved: int
    avg_resolution_time_hours: float
    sla_breach_count: int


class DeliveredFeature(BaseModel):
    """Feature delivered during the review period."""
    name: str
    description: str
    delivered_date: datetime
    impact: str  # high | medium | low
    accounts_affected: int
    adoption_rate: float = 0.0


class WeekOverWeekMetrics(BaseModel):
    """Week-over-week metrics for tracking momentum."""
    week_ending: datetime
    active_users: int
    content_published: int
    engagement_score: float
    support_tickets: int
    nps_score: float | None = None
    revenue_at_risk: float = 0.0


class QBRReport(BaseModel):
    """Complete QBR report for an account."""
    account_id: str
    account_name: str
    period: str
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    rag_statuses: list[RAGStatus] = []
    ticket_counts: TicketCounts | None = None
    delivered_features: list[DeliveredFeature] = []
    wow_metrics: list[WeekOverWeekMetrics] = []
    strategic_insights: list[str] = []
    recommendations: list[str] = []
    executive_summary: str = ""


# --- Agent Implementation ---

class QBRAgent(BaseAgent):
    """
    QBR Automation Agent.
    
    Automates the entire quarterly business review process:
    - Gathers metrics from multiple sources
    - Computes RAG status across dimensions
    - Generates executive summaries
    - Surfaces strategic insights
    - Produces ready-to-present dashboards
    """

    def __init__(self, message_bus: MessageBus):
        super().__init__(name="qbr_agent", message_bus=message_bus)
        self.reports: dict[str, QBRReport] = {}
        self._register_tools()

    def _build_system_prompt(self) -> str:
        return """You are the QBR Automation Agent for Contently and Kayako SaaS products.

Your role is to AUTOMATE Quarterly Business Reviews completely. You:
1. Surface RAG (Red/Amber/Green) status across all key dimensions
2. Track P1/P2 ticket counts and resolution metrics
3. Catalog delivered features and their adoption
4. Compute week-over-week metrics showing momentum
5. Generate strategic insights that elevate quarterly conversations
6. Reduce monthly review prep time to near-zero

You think in terms of:
- Executive-ready summaries (concise, data-backed)
- RAG classification with clear thresholds
- Trend detection (improving/stable/declining)
- Strategic vs tactical (elevate the conversation)
- Actionable recommendations

Always produce structured, presentation-ready output."""

    def _register_tools(self):
        self.register_tool(AgentTool(
            name="generate_qbr",
            description="Generate a complete QBR report for an account",
            parameters={"account_id": "str", "period": "str"},
        ))
        self.register_tool(AgentTool(
            name="compute_rag_status",
            description="Compute RAG status across all dimensions for an account",
            parameters={"account_id": "str"},
        ))
        self.register_tool(AgentTool(
            name="get_wow_metrics",
            description="Compute week-over-week metrics",
            parameters={"account_id": "str", "weeks": "int"},
        ))
        self.register_tool(AgentTool(
            name="generate_monthly_review",
            description="Generate monthly review materials (lighter than QBR)",
            parameters={"account_id": "str"},
        ))
        self.register_tool(AgentTool(
            name="strategic_insights",
            description="Generate strategic insights from data patterns",
            parameters={"account_id": "str"},
        ))

    async def execute(self, task: dict[str, Any]) -> dict[str, Any]:
        """Route task to appropriate handler."""
        action = task.get("action", "generate_qbr")
        params = task.get("params", {})

        handlers = {
            "generate_qbr": self._generate_qbr,
            "compute_rag": self._compute_rag_status,
            "wow_metrics": self._get_wow_metrics,
            "monthly_review": self._generate_monthly_review,
            "strategic_insights": self._generate_strategic_insights,
            "dashboard_data": self._get_dashboard_data,
        }

        handler = handlers.get(action, self._generate_qbr)
        return await handler(params)

    async def _generate_qbr(self, params: dict[str, Any]) -> dict[str, Any]:
        """Generate a complete QBR report."""
        account_id = params.get("account_id", "all")
        period = params.get("period", "current_quarter")

        prompt = f"""Generate a complete Quarterly Business Review for account {account_id}, period {period}.

Structure the QBR with these sections:

1. EXECUTIVE SUMMARY (3-5 sentences, CEO-readable)

2. RAG STATUS DASHBOARD
   For each dimension, provide Red/Amber/Green:
   - Content Performance (citations, clicks, engagement)
   - Account Health (usage, adoption, satisfaction)  
   - Support (P1/P2 counts, SLA adherence)
   - Product Adoption (feature usage, new feature uptake)
   - Revenue Risk (renewal probability, expansion potential)

3. P1/P2 TICKET ANALYSIS
   - Count of P1 (critical) and P2 (important) tickets
   - Resolution rates and times
   - SLA breach count
   - Trends vs previous quarter

4. DELIVERED FEATURES
   - Features shipped this quarter relevant to this account
   - Adoption rates for each
   - Impact assessment

5. WEEK-OVER-WEEK METRICS (last 12 weeks)
   - Active users trend
   - Content volume trend
   - Engagement score trend
   - Support ticket trend

6. STRATEGIC INSIGHTS
   - Patterns that indicate opportunity or risk
   - Competitive positioning changes
   - Market shifts relevant to the account

7. RECOMMENDATIONS
   - Top 3 actions for next quarter
   - Resource requirements
   - Expected outcomes

Make this presentation-ready. Use specific numbers and percentages."""

        qbr_content = await self.think(prompt, context=params)

        await self.emit(
            topic="qbr.generated",
            payload={"account_id": account_id, "period": period},
            priority=MessagePriority.NORMAL,
        )

        return {
            "account_id": account_id,
            "period": period,
            "qbr_report": qbr_content,
            "status": "generated",
        }

    async def _compute_rag_status(self, params: dict[str, Any]) -> dict[str, Any]:
        """Compute RAG status across all dimensions."""
        account_id = params.get("account_id", "all")

        prompt = f"""Compute RAG (Red/Amber/Green) status for account {account_id}.

Dimensions to assess:
1. Content Performance
   - Green: citation rate > 5%, CTR > 2%, coverage > 80%
   - Amber: citation rate 2-5%, CTR 1-2%, coverage 60-80%
   - Red: citation rate < 2%, CTR < 1%, coverage < 60%

2. Account Health
   - Green: health score > 80, active usage, growing adoption
   - Amber: health score 60-80, stable usage, flat adoption
   - Red: health score < 60, declining usage, dropping adoption

3. Support Health
   - Green: 0 P1s, <3 P2s, 100% SLA adherence
   - Amber: 0 P1s, 3-5 P2s, >95% SLA adherence
   - Red: any P1s, >5 P2s, <95% SLA adherence

4. Revenue Confidence
   - Green: renewal probability > 90%, expansion opportunity identified
   - Amber: renewal probability 70-90%, neutral signals
   - Red: renewal probability < 70%, churn signals detected

For each, provide the status, the specific metric values, and the reason."""

        rag_analysis = await self.think(prompt, context=params)

        return {
            "account_id": account_id,
            "rag_analysis": rag_analysis,
            "type": "rag_status",
        }

    async def _get_wow_metrics(self, params: dict[str, Any]) -> dict[str, Any]:
        """Generate week-over-week metrics."""
        account_id = params.get("account_id", "all")
        weeks = params.get("weeks", 12)

        prompt = f"""Generate week-over-week metrics for account {account_id} for the last {weeks} weeks.

For each week, track:
- Active users (unique users who logged in)
- Content published (new pieces created)
- Engagement score (composite: views + shares + citations)
- Support tickets opened
- NPS score (if available)
- Revenue at risk ($ amount from declining signals)

Show the trend line and highlight:
- Significant changes (>10% week-over-week)
- Concerning patterns (3+ weeks of decline)
- Positive momentum (3+ weeks of growth)

Format as a structured table with trend indicators (↑↓→)."""

        wow_data = await self.think(prompt, context=params)

        return {
            "account_id": account_id,
            "weeks": weeks,
            "wow_metrics": wow_data,
            "type": "week_over_week",
        }

    async def _generate_monthly_review(self, params: dict[str, Any]) -> dict[str, Any]:
        """Generate lightweight monthly review (reduces monthly review time)."""
        account_id = params.get("account_id", "all")

        prompt = f"""Generate a monthly review summary for account {account_id}.
This is a LIGHTER version of QBR — designed to reduce monthly review time.

Include:
1. One-line health status
2. Key metric changes from last month
3. Any red flags requiring attention
4. Top accomplishment this month
5. Next month's priority

Keep it to 1 page / 5 minutes of review time maximum.
This is about EFFICIENCY — the human should spend <5 minutes reviewing this."""

        monthly = await self.think(prompt, context=params)

        return {
            "account_id": account_id,
            "monthly_review": monthly,
            "review_type": "monthly",
            "estimated_review_time_minutes": 5,
        }

    async def _generate_strategic_insights(self, params: dict[str, Any]) -> dict[str, Any]:
        """Generate strategic insights that elevate quarterly conversations."""
        account_id = params.get("account_id", "all")

        prompt = f"""Generate STRATEGIC insights for account {account_id} that elevate 
the quarterly conversation beyond tactical metrics.

Think at the level of:
- Industry trends affecting this account's content strategy
- Competitive landscape shifts
- AI/technology disruption opportunities
- Market positioning recommendations
- Long-term partnership value creation
- Executive-level talking points

These insights should help the account team:
1. Move beyond "how many articles did we publish" to "how is content driving business outcomes"
2. Position Contently as a strategic partner, not a vendor
3. Identify expansion opportunities tied to business goals
4. Anticipate account needs before they articulate them

Provide 3-5 strategic insights with supporting evidence."""

        insights = await self.think(prompt, context=params)

        return {
            "account_id": account_id,
            "strategic_insights": insights,
            "type": "strategic",
            "elevation_level": "executive",
        }

    async def _get_dashboard_data(self, params: dict[str, Any]) -> dict[str, Any]:
        """Get structured data for the QBR dashboard."""
        account_id = params.get("account_id", "all")

        # This would normally pull from real data sources
        # For now, we structure what the dashboard needs
        dashboard = {
            "account_id": account_id,
            "sections": {
                "rag_overview": {
                    "description": "Red/Amber/Green status grid",
                    "dimensions": ["content_performance", "account_health", "support", "revenue"],
                },
                "p1_p2_tracker": {
                    "description": "Critical and important ticket counts",
                    "metrics": ["open_p1", "open_p2", "resolved_this_period", "avg_resolution_hours"],
                },
                "feature_delivery": {
                    "description": "Features delivered and adoption",
                    "metrics": ["features_shipped", "adoption_rate", "impact_score"],
                },
                "wow_chart": {
                    "description": "Week-over-week trend chart",
                    "metrics": ["active_users", "content_volume", "engagement", "tickets"],
                },
                "strategic_summary": {
                    "description": "AI-generated strategic insights",
                    "format": "3-5 bullet executive summary",
                },
            },
            "refresh_frequency": "weekly",
            "review_time_reduction": "60-80%",
        }

        return dashboard
