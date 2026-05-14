"""
Tests for specialized agents: AccountManager, QBR, GTM.
Uses mocked LLM calls to verify agent logic without API costs.
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from harness.message_bus import MessageBus
from agents.account_manager import (
    AccountManagerAgent, AccountHealth, Playbook, PlaybookStep, DiagnosticMetrics
)
from agents.qbr_agent import (
    QBRAgent, RAGStatus, TicketCounts, QBRReport, WeekOverWeekMetrics
)
from agents.gtm_agent import (
    GTMAgent, ICPProfile, Lead, Campaign, OutreachSequence
)


# ============================================================
# ACCOUNT MANAGER AGENT TESTS
# ============================================================

class TestAccountManagerAgent:
    """Test the AI Account Manager — Pillar #1."""

    @pytest.fixture
    def bus(self):
        return MessageBus()

    @pytest.fixture
    def agent(self, bus):
        with patch('harness.base_agent.AsyncOpenAI') as mock_openai:
            mock_client = MagicMock()
            mock_response = MagicMock()
            mock_response.choices = [MagicMock(message=MagicMock(content="Test LLM response"))]
            mock_client.chat.completions.create = AsyncMock(return_value=mock_response)
            mock_openai.return_value = mock_client
            agent = AccountManagerAgent(bus)
            agent._client = mock_client
            return agent

    def test_agent_name(self, agent):
        assert agent.name == "account_manager"

    def test_tools_registered(self, agent):
        tool_names = [t.name for t in agent.tools]
        assert "assess_account_health" in tool_names
        assert "run_playbook" in tool_names
        assert "compute_diagnostics" in tool_names
        assert "generate_playbook" in tool_names
        assert "trigger_intervention" in tool_names

    def test_system_prompt_contains_key_concepts(self, agent):
        prompt = agent._system_prompt
        assert "account" in prompt.lower()
        assert "playbook" in prompt.lower()
        assert "citation" in prompt.lower()
        assert "renewal" in prompt.lower()

    @pytest.mark.asyncio
    async def test_assess_health(self, agent):
        result = await agent.execute({"action": "assess_health", "params": {"account_id": "acme-corp"}})
        assert result["account_id"] == "acme-corp"
        assert result["action"] == "health_assessed"
        assert "analysis" in result

    @pytest.mark.asyncio
    async def test_run_playbook(self, agent):
        result = await agent.execute({"action": "run_playbook", "params": {"account_id": "acme-corp"}})
        assert result["account_id"] == "acme-corp"
        assert result["status"] == "executed"
        assert "execution_plan" in result

    @pytest.mark.asyncio
    async def test_compute_diagnostics(self, agent):
        result = await agent.execute({"action": "compute_diagnostics", "params": {"account_id": "acme-corp"}})
        assert result["account_id"] == "acme-corp"
        assert result["metric_type"] == "citation_vs_clicks_and_coverage"

    @pytest.mark.asyncio
    async def test_generate_playbook(self, agent):
        result = await agent.execute({"action": "generate_playbook", "params": {"segment": "enterprise", "product": "contently"}})
        assert result["segment"] == "enterprise"
        assert result["product"] == "contently"
        assert result["status"] == "generated"

    @pytest.mark.asyncio
    async def test_run_renewal_cycle(self, agent):
        result = await agent.execute({"action": "run_renewal_cycle", "params": {}})
        assert result["status"] == "renewal_cycle_executed"

    @pytest.mark.asyncio
    async def test_default_playbook_creation(self, agent):
        playbook = await agent._create_default_playbook("mid-market")
        assert playbook.id == "default_renewal"
        assert len(playbook.steps) == 5
        assert playbook.steps[0].timing == "-90d"
        assert playbook.segment == "mid-market"
        assert playbook.id in agent.playbooks

    @pytest.mark.asyncio
    async def test_analyze_fallback(self, agent):
        result = await agent.execute({"action": "unknown_action", "params": {}})
        assert "analysis" in result

    def test_account_health_model(self):
        health = AccountHealth(
            account_id="test",
            account_name="Test Corp",
            health_score=85.0,
            citation_rate=5.2,
            click_through_rate=2.1,
            content_coverage=78.0,
            renewal_date=datetime(2024, 6, 1),
            risk_level="green",
            last_engagement=datetime(2024, 3, 15),
            mrr=5000.0,
        )
        assert health.risk_level == "green"
        assert health.health_score == 85.0

    def test_diagnostic_metrics_model(self):
        metrics = DiagnosticMetrics(
            account_id="test",
            period="2024-Q1",
            citations=150,
            clicks=3000,
            citation_vs_click_ratio=0.05,
            ai_content_coverage_pct=72.5,
            engagement_trend="improving",
        )
        assert metrics.citation_vs_click_ratio == 0.05


# ============================================================
# QBR AGENT TESTS
# ============================================================

class TestQBRAgent:
    """Test QBR Automation — Pillar #2."""

    @pytest.fixture
    def bus(self):
        return MessageBus()

    @pytest.fixture
    def agent(self, bus):
        with patch('harness.base_agent.AsyncOpenAI') as mock_openai:
            mock_client = MagicMock()
            mock_response = MagicMock()
            mock_response.choices = [MagicMock(message=MagicMock(content="QBR Report Content"))]
            mock_client.chat.completions.create = AsyncMock(return_value=mock_response)
            mock_openai.return_value = mock_client
            agent = QBRAgent(bus)
            agent._client = mock_client
            return agent

    def test_agent_name(self, agent):
        assert agent.name == "qbr_agent"

    def test_tools_registered(self, agent):
        tool_names = [t.name for t in agent.tools]
        assert "generate_qbr" in tool_names
        assert "compute_rag_status" in tool_names
        assert "get_wow_metrics" in tool_names
        assert "generate_monthly_review" in tool_names
        assert "strategic_insights" in tool_names

    def test_system_prompt_contains_key_concepts(self, agent):
        prompt = agent._system_prompt
        assert "qbr" in prompt.lower() or "quarterly" in prompt.lower()
        assert "rag" in prompt.lower() or "red" in prompt.lower()
        assert "p1" in prompt.lower() or "ticket" in prompt.lower()

    @pytest.mark.asyncio
    async def test_generate_qbr(self, agent):
        result = await agent.execute({"action": "generate_qbr", "params": {"account_id": "acme-corp"}})
        assert result["account_id"] == "acme-corp"
        assert result["status"] == "generated"
        assert "qbr_report" in result

    @pytest.mark.asyncio
    async def test_compute_rag_status(self, agent):
        result = await agent.execute({"action": "compute_rag", "params": {"account_id": "acme-corp"}})
        assert result["account_id"] == "acme-corp"
        assert result["type"] == "rag_status"

    @pytest.mark.asyncio
    async def test_wow_metrics(self, agent):
        result = await agent.execute({"action": "wow_metrics", "params": {"account_id": "acme-corp", "weeks": 8}})
        assert result["account_id"] == "acme-corp"
        assert result["type"] == "week_over_week"

    @pytest.mark.asyncio
    async def test_monthly_review(self, agent):
        result = await agent.execute({"action": "monthly_review", "params": {"account_id": "acme-corp"}})
        assert result["review_type"] == "monthly"
        assert result["estimated_review_time_minutes"] == 5

    @pytest.mark.asyncio
    async def test_strategic_insights(self, agent):
        result = await agent.execute({"action": "strategic_insights", "params": {"account_id": "acme-corp"}})
        assert result["type"] == "strategic"
        assert result["elevation_level"] == "executive"

    @pytest.mark.asyncio
    async def test_dashboard_data(self, agent):
        result = await agent.execute({"action": "dashboard_data", "params": {"account_id": "acme-corp"}})
        assert "sections" in result
        assert "rag_overview" in result["sections"]
        assert "p1_p2_tracker" in result["sections"]
        assert "wow_chart" in result["sections"]

    def test_rag_status_model(self):
        rag = RAGStatus(category="content", status="green", reason="High citations", metric_value=5.2)
        assert rag.status == "green"

    def test_ticket_counts_model(self):
        tickets = TicketCounts(
            period="2024-Q1",
            p1_count=0,
            p2_count=3,
            p1_resolved=0,
            p2_resolved=2,
            avg_resolution_time_hours=4.5,
            sla_breach_count=0,
        )
        assert tickets.sla_breach_count == 0


# ============================================================
# GTM AGENT TESTS
# ============================================================

class TestGTMAgent:
    """Test AI-First GTM — Pillar #3."""

    @pytest.fixture
    def bus(self):
        return MessageBus()

    @pytest.fixture
    def agent(self, bus):
        with patch('harness.base_agent.AsyncOpenAI') as mock_openai:
            mock_client = MagicMock()
            mock_response = MagicMock()
            mock_response.choices = [MagicMock(message=MagicMock(content="GTM Output"))]
            mock_client.chat.completions.create = AsyncMock(return_value=mock_response)
            mock_openai.return_value = mock_client
            agent = GTMAgent(bus)
            agent._client = mock_client
            return agent

    def test_agent_name(self, agent):
        assert agent.name == "gtm_agent"

    def test_tools_registered(self, agent):
        tool_names = [t.name for t in agent.tools]
        assert "generate_leads" in tool_names
        assert "create_campaign" in tool_names
        assert "create_outreach_sequence" in tool_names
        assert "score_lead" in tool_names
        assert "market_intelligence" in tool_names

    def test_default_icps_initialized(self, agent):
        assert "contently_enterprise" in agent.icps
        assert "kayako_midmarket" in agent.icps
        assert agent.icps["contently_enterprise"].product == "contently"
        assert agent.icps["kayako_midmarket"].product == "kayako"

    def test_icp_has_required_fields(self, agent):
        icp = agent.icps["contently_enterprise"]
        assert len(icp.industry) > 0
        assert len(icp.pain_points) > 0
        assert len(icp.buying_signals) > 0
        assert len(icp.decision_makers) > 0

    @pytest.mark.asyncio
    async def test_generate_leads(self, agent):
        result = await agent.execute({"action": "generate_leads", "params": {"product": "contently", "segment": "enterprise"}})
        assert result["product"] == "contently"
        assert result["segment"] == "enterprise"
        assert result["status"] == "generated"

    @pytest.mark.asyncio
    async def test_create_campaign(self, agent):
        result = await agent.execute({"action": "create_campaign", "params": {"product": "kayako", "type": "outbound"}})
        assert result["product"] == "kayako"
        assert result["status"] == "designed"

    @pytest.mark.asyncio
    async def test_create_outreach(self, agent):
        result = await agent.execute({"action": "create_outreach", "params": {"product": "contently", "persona": "VP Marketing"}})
        assert result["product"] == "contently"
        assert result["persona"] == "VP Marketing"
        assert result["status"] == "created"

    @pytest.mark.asyncio
    async def test_market_intelligence(self, agent):
        result = await agent.execute({"action": "market_intelligence", "params": {"product": "contently", "topic": "competitive"}})
        assert result["product"] == "contently"

    @pytest.mark.asyncio
    async def test_full_gtm_cycle(self, agent):
        result = await agent.execute({"action": "full_gtm_cycle", "params": {"product": "contently"}})
        assert result["product"] == "contently"
        assert result["status"] == "cycle_completed"
        assert "human_time_saved" in result

    @pytest.mark.asyncio
    async def test_score_lead(self, agent):
        result = await agent.execute({"action": "score_lead", "params": {"product": "contently", "lead_data": {"company": "Acme"}}})
        assert "scoring" in result

    def test_icp_model(self):
        icp = ICPProfile(
            product="contently",
            segment="enterprise",
            company_size="1000+",
            industry=["Tech"],
            pain_points=["No ROI tracking"],
            buying_signals=["Hiring content roles"],
            decision_makers=["CMO"],
            tech_stack_indicators=["HubSpot"],
        )
        assert icp.product == "contently"

    def test_campaign_model(self):
        campaign = Campaign(
            id="c1",
            name="Q1 Enterprise Push",
            product="contently",
            type="outbound",
            status="active",
            channels=["email", "linkedin"],
        )
        assert campaign.status == "active"
