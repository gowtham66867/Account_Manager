"""
GTM Agent — AI-First Go-To-Market Motion.

Core responsibilities:
1. Top-of-funnel automation: Lead generation, outreach, qualification
2. Campaign orchestration: Multi-channel AI-driven campaigns
3. Market intelligence: Competitive analysis, ICP refinement
4. Pipeline management: Automated nurture sequences
5. Performance tracking: Campaign metrics and optimization

Context: GTM is currently handled manually for Contently and Kayako.
This agent drives an AI-first GTM approach.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field
import structlog

from harness.base_agent import BaseAgent, AgentTool
from harness.message_bus import MessageBus, MessagePriority

logger = structlog.get_logger()


# --- Data Models ---

class ICPProfile(BaseModel):
    """Ideal Customer Profile for targeting."""
    product: str  # contently | kayako
    segment: str
    company_size: str
    industry: list[str]
    pain_points: list[str]
    buying_signals: list[str]
    decision_makers: list[str]  # titles
    tech_stack_indicators: list[str]


class Lead(BaseModel):
    """A qualified lead in the pipeline."""
    id: str
    company: str
    contact_name: str
    title: str
    email: str
    source: str  # inbound | outbound | referral | content
    score: float  # 0-100
    status: str  # new | contacted | qualified | opportunity | won | lost
    product_fit: str  # contently | kayako | both
    last_touch: datetime
    next_action: str


class Campaign(BaseModel):
    """A GTM campaign."""
    id: str
    name: str
    product: str
    type: str  # outbound | content | event | referral | partner
    status: str  # draft | active | paused | completed
    channels: list[str]  # email | linkedin | content | ads | webinar
    target_icp: ICPProfile | None = None
    leads_generated: int = 0
    conversion_rate: float = 0.0
    created_at: datetime = Field(default_factory=datetime.utcnow)


class OutreachSequence(BaseModel):
    """Multi-touch outreach sequence."""
    id: str
    name: str
    steps: list[OutreachStep] = []
    response_rate: float = 0.0
    meeting_rate: float = 0.0


class OutreachStep(BaseModel):
    """Single step in an outreach sequence."""
    day: int
    channel: str  # email | linkedin | call
    action: str
    template: str
    personalization_fields: list[str] = []


# --- Agent Implementation ---

class GTMAgent(BaseAgent):
    """
    AI-First GTM Agent.
    
    Automates top-of-funnel GTM activity that is currently
    handled manually. Designed to be an AI-first approach
    for scalable go-to-market execution.
    """

    def __init__(self, message_bus: MessageBus):
        super().__init__(name="gtm_agent", message_bus=message_bus)
        self.campaigns: dict[str, Campaign] = {}
        self.leads: dict[str, Lead] = {}
        self.icps: dict[str, ICPProfile] = {}
        self._register_tools()
        self._init_default_icps()

    def _build_system_prompt(self) -> str:
        return """You are the AI-First GTM Agent for Contently and Kayako.

Your role is to AUTOMATE top-of-funnel go-to-market activity. You replace
manual GTM work with full AI automation. You:

1. Define and refine Ideal Customer Profiles (ICPs)
2. Generate qualified leads through AI-powered research
3. Create and optimize outreach sequences
4. Run multi-channel campaigns (email, LinkedIn, content, ads)
5. Score and qualify leads automatically
6. Nurture leads through the funnel
7. Track and optimize campaign performance

You think in terms of:
- ICP fit scoring
- Multi-touch sequences with personalization
- Response rates and conversion optimization
- Channel effectiveness
- Pipeline velocity
- Cost per qualified lead

Products you sell:
- Contently: Enterprise content marketing platform
- Kayako: Customer support/helpdesk software

Always be data-driven and optimize for qualified pipeline, not vanity metrics."""

    def _register_tools(self):
        self.register_tool(AgentTool(
            name="generate_leads",
            description="Research and generate qualified leads matching ICP",
            parameters={"product": "str", "count": "int", "segment": "str"},
        ))
        self.register_tool(AgentTool(
            name="create_campaign",
            description="Create a new GTM campaign",
            parameters={"product": "str", "type": "str", "target_segment": "str"},
        ))
        self.register_tool(AgentTool(
            name="create_outreach_sequence",
            description="Design a multi-touch outreach sequence",
            parameters={"product": "str", "persona": "str"},
        ))
        self.register_tool(AgentTool(
            name="score_lead",
            description="Score a lead based on ICP fit and engagement",
            parameters={"lead_id": "str"},
        ))
        self.register_tool(AgentTool(
            name="optimize_campaign",
            description="Analyze and optimize an existing campaign",
            parameters={"campaign_id": "str"},
        ))
        self.register_tool(AgentTool(
            name="market_intelligence",
            description="Gather competitive and market intelligence",
            parameters={"product": "str", "topic": "str"},
        ))

    def _init_default_icps(self):
        """Initialize default ICPs for both products."""
        self.icps["contently_enterprise"] = ICPProfile(
            product="contently",
            segment="enterprise",
            company_size="1000+",
            industry=["Technology", "Financial Services", "Healthcare", "Retail"],
            pain_points=[
                "Content production doesn't scale",
                "No measurable content ROI",
                "Freelancer management overhead",
                "Brand consistency across content",
            ],
            buying_signals=[
                "Hiring content marketing roles",
                "Publishing inconsistently",
                "Using 3+ content tools",
                "Mentioned content strategy in earnings",
            ],
            decision_makers=["VP Marketing", "CMO", "Director of Content", "Head of Brand"],
            tech_stack_indicators=["Salesforce", "HubSpot", "WordPress", "Marketo"],
        )
        self.icps["kayako_midmarket"] = ICPProfile(
            product="kayako",
            segment="mid-market",
            company_size="100-1000",
            industry=["SaaS", "E-commerce", "Technology", "Professional Services"],
            pain_points=[
                "Support doesn't scale with growth",
                "No unified customer view",
                "Slow response times",
                "Agent productivity plateaued",
            ],
            buying_signals=[
                "Hiring support roles rapidly",
                "Bad G2/Capterra reviews about support",
                "Using legacy helpdesk tools",
                "Series B+ funding (scaling phase)",
            ],
            decision_makers=["VP Customer Success", "Head of Support", "CTO", "COO"],
            tech_stack_indicators=["Zendesk", "Intercom", "Freshdesk", "Salesforce Service Cloud"],
        )

    async def execute(self, task: dict[str, Any]) -> dict[str, Any]:
        """Route task to appropriate handler."""
        action = task.get("action", "generate_leads")
        params = task.get("params", {})

        handlers = {
            "generate_leads": self._generate_leads,
            "create_campaign": self._create_campaign,
            "create_outreach": self._create_outreach_sequence,
            "score_lead": self._score_lead,
            "optimize_campaign": self._optimize_campaign,
            "market_intelligence": self._market_intelligence,
            "full_gtm_cycle": self._full_gtm_cycle,
        }

        handler = handlers.get(action, self._generate_leads)
        return await handler(params)

    async def _generate_leads(self, params: dict[str, Any]) -> dict[str, Any]:
        """AI-powered lead generation."""
        product = params.get("product", "contently")
        count = params.get("count", 20)
        segment = params.get("segment", "enterprise")

        icp = self.icps.get(f"{product}_{segment}")
        icp_context = icp.model_dump() if icp else {}

        prompt = f"""Generate {count} qualified leads for {product} ({segment} segment).

ICP Profile:
- Industries: {icp_context.get('industry', [])}
- Company size: {icp_context.get('company_size', 'any')}
- Pain points to look for: {icp_context.get('pain_points', [])}
- Buying signals: {icp_context.get('buying_signals', [])}
- Decision maker titles: {icp_context.get('decision_makers', [])}

For each lead, provide:
1. Company name and why they fit
2. Key contact (name, title, likely email pattern)
3. ICP fit score (0-100)
4. Primary pain point match
5. Buying signal detected
6. Recommended first touch approach
7. Personalization angle

Prioritize leads with multiple buying signals and strong ICP fit (>75 score)."""

        leads = await self.think(prompt, context=params)

        await self.emit(
            topic="gtm.leads_generated",
            payload={"product": product, "count": count, "segment": segment},
            priority=MessagePriority.NORMAL,
        )

        return {
            "product": product,
            "segment": segment,
            "leads": leads,
            "count_requested": count,
            "status": "generated",
        }

    async def _create_campaign(self, params: dict[str, Any]) -> dict[str, Any]:
        """Create a new GTM campaign."""
        product = params.get("product", "contently")
        campaign_type = params.get("type", "outbound")
        segment = params.get("target_segment", "enterprise")

        prompt = f"""Design a {campaign_type} campaign for {product} targeting {segment}.

Campaign plan should include:
1. Campaign name and objective
2. Target audience definition
3. Channels (email, LinkedIn, content, ads, webinars)
4. Key messaging and value proposition
5. Content pieces needed
6. Sequence/timeline (e.g., 4-week campaign)
7. Success metrics and targets
8. Budget allocation recommendation
9. A/B test plan
10. Handoff criteria to sales

Make it specific, actionable, and optimized for {product}'s strengths:
- Contently: Content marketing platform, ROI tracking, enterprise scale
- Kayako: Modern helpdesk, unified view, fast implementation"""

        campaign_plan = await self.think(prompt, context=params)

        return {
            "product": product,
            "type": campaign_type,
            "segment": segment,
            "campaign_plan": campaign_plan,
            "status": "designed",
        }

    async def _create_outreach_sequence(self, params: dict[str, Any]) -> dict[str, Any]:
        """Design a multi-touch outreach sequence."""
        product = params.get("product", "contently")
        persona = params.get("persona", "VP Marketing")

        prompt = f"""Design a multi-touch outreach sequence for {product}, targeting {persona}.

Requirements:
- 5-7 touches over 21 days
- Mix of channels: email (primary), LinkedIn, phone
- Each touch must add NEW value (never just "following up")
- Personalization fields for each message
- Subject lines optimized for open rates
- Clear CTA in each message
- Graceful exit after sequence

For each step provide:
1. Day number
2. Channel
3. Subject/hook
4. Full message template with {{personalization_fields}}
5. CTA
6. Fallback if no response

Optimize for:
- Open rate > 40%
- Response rate > 15%
- Meeting book rate > 5%

Target persona context ({persona}):
- Cares about: ROI, efficiency, team productivity, brand
- Doesn't care about: features lists, generic pitches
- Best reached: Tuesday-Thursday, 8-10am their time"""

        sequence = await self.think(prompt, context=params)

        return {
            "product": product,
            "persona": persona,
            "sequence": sequence,
            "status": "created",
        }

    async def _score_lead(self, params: dict[str, Any]) -> dict[str, Any]:
        """Score a lead based on ICP fit and engagement signals."""
        lead_data = params.get("lead_data", {})
        product = params.get("product", "contently")

        prompt = f"""Score this lead for {product}:
{lead_data}

Scoring dimensions (total 100 points):
1. Company fit (25 pts): size, industry, growth stage
2. Contact fit (20 pts): title/seniority, department, decision authority
3. Pain point match (20 pts): relevant challenges identified
4. Buying signals (20 pts): hiring, tech changes, funding, public statements
5. Engagement (15 pts): content consumed, website visits, email interactions

Provide:
- Total score (0-100)
- Score breakdown by dimension
- Qualification: Hot (80+), Warm (60-79), Cool (40-59), Cold (<40)
- Recommended next action
- Key personalization insights for outreach"""

        score = await self.think(prompt, context=params)

        return {"lead_data": lead_data, "scoring": score, "product": product}

    async def _optimize_campaign(self, params: dict[str, Any]) -> dict[str, Any]:
        """Analyze and optimize an existing campaign."""
        campaign_id = params.get("campaign_id", "")
        metrics = params.get("metrics", {})

        prompt = f"""Optimize campaign {campaign_id} based on these metrics:
{metrics}

Analyze:
1. What's working (above benchmark metrics)
2. What's underperforming (below benchmark)
3. Root cause of underperformance
4. Specific optimization recommendations

Benchmarks:
- Email open rate: 35-45%
- Email reply rate: 10-15%
- LinkedIn connection rate: 30-40%
- Meeting book rate: 3-5%
- Lead-to-opportunity: 15-25%

Provide 3-5 specific, testable optimization recommendations ranked by expected impact."""

        optimization = await self.think(prompt, context=params)

        return {"campaign_id": campaign_id, "optimization": optimization, "status": "optimized"}

    async def _market_intelligence(self, params: dict[str, Any]) -> dict[str, Any]:
        """Gather competitive and market intelligence."""
        product = params.get("product", "contently")
        topic = params.get("topic", "competitive_landscape")

        prompt = f"""Provide market intelligence for {product} on topic: {topic}.

Cover:
1. Competitive landscape (key competitors, positioning, pricing)
2. Market trends affecting demand
3. Emerging opportunities
4. Threats and disruptions (especially AI-related)
5. ICP evolution (are target buyers changing?)
6. Channel effectiveness trends

For {product}:
- Contently competes with: Skyword, NewsCred, Kapost, WordPress VIP
- Kayako competes with: Zendesk, Freshdesk, Intercom, Help Scout

Provide actionable intelligence that can inform:
- Messaging adjustments
- Feature positioning
- Target segment shifts
- Campaign timing"""

        intel = await self.think(prompt, context=params)

        return {"product": product, "topic": topic, "intelligence": intel}

    async def _full_gtm_cycle(self, params: dict[str, Any]) -> dict[str, Any]:
        """Run a complete AI-first GTM cycle."""
        product = params.get("product", "contently")

        prompt = f"""Execute a full AI-first GTM cycle for {product}.

This replaces manual GTM work with full AI automation.

Steps:
1. RESEARCH: Identify 50 target accounts matching ICP
2. PRIORITIZE: Score and rank by likelihood to convert
3. PERSONALIZE: Generate personalized outreach for top 20
4. EXECUTE: Design multi-channel sequence
5. TRACK: Define success metrics and tracking plan
6. OPTIMIZE: Set up A/B tests and optimization loops

For each step, provide the specific output that would normally
take a human GTM person days to produce.

This is the AI-FIRST approach — no human should need to do
this research or writing manually."""

        gtm_output = await self.think(prompt, context=params)

        await self.emit(
            topic="gtm.full_cycle_completed",
            payload={"product": product},
            priority=MessagePriority.HIGH,
        )

        return {
            "product": product,
            "full_cycle": gtm_output,
            "status": "cycle_completed",
            "human_time_saved": "40+ hours per cycle",
        }
