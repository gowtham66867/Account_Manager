"""
Tests for the FastAPI application endpoints.
Uses TestClient for synchronous testing of all API routes.
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture
def client():
    """Create test client with mocked LLM."""
    with patch('harness.base_agent.AsyncOpenAI') as mock_openai:
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="Mocked LLM response"))]
        mock_client.chat.completions.create = AsyncMock(return_value=mock_response)
        mock_openai.return_value = mock_client

        from api.main import app
        with TestClient(app) as c:
            yield c


# ============================================================
# SYSTEM ENDPOINTS
# ============================================================

class TestSystemEndpoints:

    def test_root_returns_html(self, client):
        response = client.get("/")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
        assert "Agent Harness" in response.text

    def test_api_info(self, client):
        response = client.get("/api/info")
        assert response.status_code == 200
        data = response.json()
        assert data["version"] == "0.1.0"
        assert "account_manager" in data["agents"]
        assert "qbr_agent" in data["agents"]
        assert "gtm_agent" in data["agents"]

    def test_health_check(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["agents_active"] == 3

    def test_list_agents(self, client):
        response = client.get("/agents")
        assert response.status_code == 200
        data = response.json()
        assert "account_manager" in data
        assert "qbr_agent" in data
        assert "gtm_agent" in data
        assert data["account_manager"]["status"] == "idle"

    def test_messages_endpoint(self, client):
        response = client.get("/messages")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_messages_with_topic_filter(self, client):
        response = client.get("/messages?topic=nonexistent&limit=10")
        assert response.status_code == 200


# ============================================================
# ACCOUNT MANAGER ENDPOINTS
# ============================================================

class TestAccountManagerEndpoints:

    def test_account_health(self, client):
        response = client.post("/account/health", json={"account_id": "acme-corp"})
        assert response.status_code == 200
        data = response.json()
        assert data["account_id"] == "acme-corp"
        assert data["action"] == "health_assessed"

    def test_account_playbook(self, client):
        response = client.post("/account/playbook", json={"account_id": "acme-corp"})
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "executed"

    def test_account_diagnostics(self, client):
        response = client.post("/account/diagnostics", json={"account_id": "acme-corp"})
        assert response.status_code == 200
        data = response.json()
        assert data["metric_type"] == "citation_vs_clicks_and_coverage"

    def test_generate_playbook(self, client):
        response = client.post("/account/playbook/generate", json={"product": "contently", "segment": "enterprise"})
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "generated"

    def test_renewal_cycle(self, client):
        response = client.post("/account/renewal-cycle")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "renewal_cycle_executed"

    def test_account_health_missing_id(self, client):
        response = client.post("/account/health", json={})
        assert response.status_code == 422  # Validation error


# ============================================================
# QBR ENDPOINTS
# ============================================================

class TestQBREndpoints:

    def test_generate_qbr(self, client):
        response = client.post("/qbr/generate", json={"account_id": "acme-corp"})
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "generated"

    def test_rag_status(self, client):
        response = client.post("/qbr/rag-status", json={"account_id": "acme-corp"})
        assert response.status_code == 200
        data = response.json()
        assert data["type"] == "rag_status"

    def test_wow_metrics(self, client):
        response = client.post("/qbr/wow-metrics", json={"account_id": "acme-corp"})
        assert response.status_code == 200
        data = response.json()
        assert data["type"] == "week_over_week"

    def test_monthly_review(self, client):
        response = client.post("/qbr/monthly-review", json={"account_id": "acme-corp"})
        assert response.status_code == 200
        data = response.json()
        assert data["review_type"] == "monthly"
        assert data["estimated_review_time_minutes"] == 5

    def test_strategic_insights(self, client):
        response = client.post("/qbr/strategic-insights", json={"account_id": "acme-corp"})
        assert response.status_code == 200
        data = response.json()
        assert data["elevation_level"] == "executive"

    def test_qbr_dashboard(self, client):
        response = client.post("/qbr/dashboard", json={"account_id": "acme-corp"})
        assert response.status_code == 200
        data = response.json()
        assert "sections" in data


# ============================================================
# GTM ENDPOINTS
# ============================================================

class TestGTMEndpoints:

    def test_generate_leads(self, client):
        response = client.post("/gtm/leads", json={"product": "contently", "segment": "enterprise"})
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "generated"
        assert data["product"] == "contently"

    def test_create_campaign(self, client):
        response = client.post("/gtm/campaign", json={"product": "kayako", "segment": "mid-market"})
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "designed"

    def test_create_outreach(self, client):
        response = client.post("/gtm/outreach", json={"product": "contently"})
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "created"

    def test_market_intel(self, client):
        response = client.post("/gtm/market-intel", json={"product": "contently"})
        assert response.status_code == 200
        assert "intelligence" in response.json()

    def test_full_gtm_cycle(self, client):
        response = client.post("/gtm/full-cycle", json={"product": "contently"})
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "cycle_completed"
        assert "human_time_saved" in data


# ============================================================
# ORCHESTRATOR ENDPOINT
# ============================================================

class TestOrchestratorEndpoint:

    def test_run_objective(self, client):
        with patch('harness.orchestrator.AsyncOpenAI') as mock_orch:
            mock_orch_client = MagicMock()
            mock_orch_response = MagicMock()
            mock_orch_response.choices = [MagicMock(message=MagicMock(
                content='[{"id": 1, "agent": "account_manager", "action": "analyze", "params": {}, "depends_on": []}]'
            ))]
            mock_orch_client.chat.completions.create = AsyncMock(return_value=mock_orch_response)
            mock_orch.return_value = mock_orch_client

            response = client.post("/run", json={"objective": "Assess all accounts"})
            assert response.status_code == 200
            data = response.json()
            assert "status" in data

    def test_run_objective_missing_body(self, client):
        response = client.post("/run", json={})
        assert response.status_code == 422


# ============================================================
# ERROR HANDLING
# ============================================================

class TestErrorHandling:

    def test_invalid_endpoint(self, client):
        response = client.get("/nonexistent")
        assert response.status_code == 404

    def test_wrong_method(self, client):
        response = client.get("/account/health")
        assert response.status_code == 405

    def test_invalid_json(self, client):
        response = client.post("/account/health", content="not json", headers={"content-type": "application/json"})
        assert response.status_code == 422
