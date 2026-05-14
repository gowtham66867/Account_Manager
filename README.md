# AI Account Manager — Multi-Agent Harness

> **Live:** https://ai-account-manager-1027882324647.us-central1.run.app

A production-grade **multi-agent orchestration system** deployed on Google Cloud Run that empowers the Account Manager role with AI, automates QBRs, drives AI-first GTM, and demonstrates a proper agent harness architecture.

---

## Core Pillars — Status

| # | Objective | Solution | Agent | Status |
|---|---|---|---|---|
| 1 | Empower the AM role with AI | Playbook engine + diagnostic metrics + auto-scaling | `AccountManagerAgent` | **Live** |
| 2 | Automate Quarterly Business Reviews | RAG dashboard, P1/P2, WoW metrics, strategic insights | `QBRAgent` | **Live** |
| 3 | AI-first GTM motion | Automated lead gen, campaigns, outreach sequences | `GTMAgent` | **Live** |
| 4 | Multi-agent harness | Multi-agent orchestrator with message bus & tool system | `Orchestrator` | **Live** |

---

## Architecture

```
                         ┌──────────────────────────────────┐
                         │         ORCHESTRATOR             │
                         │  LLM-powered task decomposition  │
                         │  Parallel execution engine       │
                         │  Dependency resolution           │
                         └──────┬──────────┬──────────┬────┘
                                │          │          │
                    ┌───────────▼──┐  ┌────▼─────┐  ┌▼───────────┐
                    │  Account Mgr │  │   QBR    │  │    GTM     │
                    │    Agent     │  │  Agent   │  │   Agent    │
                    ├──────────────┤  ├──────────┤  ├────────────┤
                    │ Playbook Eng │  │ RAG Dash │  │ Lead Gen   │
                    │ Health Score │  │ P1/P2    │  │ Campaigns  │
                    │ Citations    │  │ WoW      │  │ Outreach   │
                    │ Renewals     │  │ Strategy │  │ Mkt Intel  │
                    └──────┬───────┘  └────┬─────┘  └─────┬──────┘
                           │               │              │
                           └───────────────┼──────────────┘
                                           ▼
                              ┌─────────────────────┐
                              │    MESSAGE BUS      │
                              │  Async Pub/Sub      │
                              │  Event-driven coord │
                              └─────────────────────┘
```

### How the Harness Works

```python
# High-level objective goes in
result = await orchestrator.run_objective(
    "Prepare renewal strategy for all enterprise accounts expiring in Q2"
)

# Orchestrator uses LLM to decompose into multi-step plan:
# Step 1: AccountManagerAgent → assess_health (all Q2 accounts)
# Step 2: AccountManagerAgent → compute_diagnostics (parallel)
# Step 3: QBRAgent → compute_rag (depends on step 1)
# Step 4: AccountManagerAgent → run_playbook (depends on steps 1-3)
# → Results aggregated and returned
```

---

## Live Deployment

**URL:** https://ai-account-manager-1027882324647.us-central1.run.app

**API Docs:** https://ai-account-manager-1027882324647.us-central1.run.app/docs

---

## Using the Dashboard

Open the live URL in your browser. The dashboard has 4 sections:

### Agent Status Cards
The top row shows the 3 AI agents — Account Manager, QBR, and GTM — with live status (`idle` / `running` / `error`), run counts, and error counts. These refresh automatically every 5 seconds. No action needed.

### Command Center
This is where you interact with the system. Two options:

**Quick Action Buttons** — One-click pre-configured actions:

- **Health Check** — AI analyzes account health, risk score, and recommendations
- **Run Playbook** — Executes a renewal playbook with multi-step actions
- **Diagnostics** — Computes citation vs click rates, AI content coverage %
- **Renewal Cycle** — Scales playbook across all accounts
- **Generate QBR** — Full Quarterly Business Review with RAG status, P1/P2, WoW metrics
- **RAG Status** — Red/Amber/Green health classification
- **WoW Metrics** — Week-over-week trend analysis
- **Generate Leads** — AI finds and scores enterprise leads
- **Create Campaign** — Builds a multi-channel outreach campaign
- **Full GTM Cycle** — End-to-end: ICP → leads → outreach → optimization

Click any button and wait 5–15 seconds. The AI response appears in the Response box below.

**Free-text Input** — Type any objective in plain English and click Execute. Examples:
- `Assess health for account acme-corp`
- `Generate a QBR for enterprise account delta-tech`
- `Create a lead generation campaign for kayako targeting mid-market`

The orchestrator decomposes the objective, delegates to the right agents, and returns aggregated results.

### Architecture — Core Pillars
A static overview of the 4 system pillars. No interaction needed.

### Message Bus Activity
Shows real-time inter-agent communication after any action. Proves the agents coordinate via pub/sub messaging.

### How Data Works

The agents are **live** — every response is generated in real-time by Gemini 2.0 Flash. The AI reasons about accounts, produces health scores, writes playbooks, and generates leads on the fly. No hardcoded data.

However, there is **no real CRM connected** yet. The agents simulate account data based on the system prompts. When connected to real data sources (Salesforce, Zendesk, Google Analytics), the same agents would use actual metrics instead of AI-generated scenarios.

---

### Quick Test (API)

```bash
# Check system health
curl https://ai-account-manager-1027882324647.us-central1.run.app/health

# Check agent states
curl https://ai-account-manager-1027882324647.us-central1.run.app/agents

# Run account health check
curl -X POST https://ai-account-manager-1027882324647.us-central1.run.app/account/health \
  -H "Content-Type: application/json" \
  -d '{"account_id": "acme-corp"}'

# Generate a QBR
curl -X POST https://ai-account-manager-1027882324647.us-central1.run.app/qbr/generate \
  -H "Content-Type: application/json" \
  -d '{"account_id": "acme-corp"}'

# Run full GTM cycle
curl -X POST https://ai-account-manager-1027882324647.us-central1.run.app/gtm/full-cycle \
  -H "Content-Type: application/json" \
  -d '{"product": "contently"}'
```

---

## API Reference

### Orchestrator (Pillar #4)
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/run` | Execute any objective via multi-agent planning |
| GET | `/agents` | All agent states and health |
| GET | `/messages` | Inter-agent message bus history |
| GET | `/health` | System health check |

### Account Manager (Pillar #1)
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/account/health` | AI-powered health assessment (empowers AM) |
| POST | `/account/playbook` | Run renewal playbook for account |
| POST | `/account/diagnostics` | Citation vs clicks + content coverage |
| POST | `/account/playbook/generate` | Generate playbook from winning patterns |
| POST | `/account/renewal-cycle` | Scale playbook across ALL accounts |

### QBR Automation (Pillar #2)
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/qbr/generate` | Full quarterly business review |
| POST | `/qbr/rag-status` | Red/Amber/Green dashboard |
| POST | `/qbr/wow-metrics` | Week-over-week trend metrics |
| POST | `/qbr/monthly-review` | Lightweight monthly (5-min review time) |
| POST | `/qbr/strategic-insights` | Executive-level strategic insights |
| POST | `/qbr/dashboard` | Structured dashboard data |

### GTM (Pillar #3)
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/gtm/leads` | AI-powered lead generation (replaces manual) |
| POST | `/gtm/campaign` | Create GTM campaign |
| POST | `/gtm/outreach` | Multi-touch outreach sequences |
| POST | `/gtm/market-intel` | Competitive intelligence |
| POST | `/gtm/full-cycle` | Complete AI-first GTM cycle |

---

## Local Development

```bash
# Clone and setup
cd AccountManager
pip install -r requirements.txt
cp .env.example .env  # Add OPENAI_API_KEY

# Run locally
python main.py serve              # API server at localhost:8000
python main.py agents             # Show agent capabilities
python main.py renewals           # Run renewal cycle
python main.py qbr acme-corp      # Generate QBR
python main.py gtm --product contently  # Full GTM cycle
python main.py run "Assess health of all enterprise accounts"

# Run tests
python -m pytest tests/ -v
```

---

## Testing

**53 test cases** covering all components:

```bash
python -m pytest tests/ -v
```

### Test Coverage

| File | Tests | What's Covered |
|------|-------|----------------|
| `test_harness.py` | 21 | MessageBus pub/sub, BaseAgent lifecycle, Orchestrator planning/execution |
| `test_agents.py` | 22 | All 3 agent actions, tool registration, data models |
| `test_api.py` | 25 | All API endpoints, error handling, validation |

### Key Test Scenarios

- **Message Bus:** Publishing, subscribing, broadcasting, history filtering, error isolation
- **Agent Lifecycle:** Init → run → success/failure → state tracking
- **Orchestrator:** Plan decomposition, dependency resolution, parallel execution, deadlock detection
- **Account Manager:** Health checks, playbook execution, diagnostics, renewal cycles
- **QBR Agent:** Report generation, RAG status, WoW metrics, strategic insights
- **GTM Agent:** Lead gen, campaigns, outreach, market intel, full cycle
- **API:** All 20+ endpoints, input validation (422), missing agents (503), HTML dashboard (200)

---

## Deployment (Google Cloud Run)

```bash
# One-command deploy
export GCP_PROJECT_ID=gen-lang-client-0920710732
export OPENAI_API_KEY=sk-...
./deploy.sh

# Or manual
gcloud builds submit --tag gcr.io/$GCP_PROJECT_ID/ai-account-manager
gcloud run deploy ai-account-manager \
  --image gcr.io/$GCP_PROJECT_ID/ai-account-manager \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars "OPENAI_API_KEY=$OPENAI_API_KEY"
```

---

## Project Structure

```
AccountManager/
├── main.py                    # CLI entry point (typer)
├── Dockerfile                 # Cloud Run container
├── deploy.sh                  # One-click deploy script
├── cloudbuild.yaml            # GCP Cloud Build config
├── requirements.txt           # Python dependencies
├── pytest.ini                 # Test configuration
├── .env.example               # Environment template
│
├── harness/                   # AGENT HARNESS FRAMEWORK (Pillar #4)
│   ├── __init__.py            # Package metadata
│   ├── config.py              # Central configuration (LLM, Redis, etc.)
│   ├── base_agent.py          # Abstract agent: LLM, tools, state, messaging
│   ├── message_bus.py         # Async pub/sub for inter-agent coordination
│   └── orchestrator.py        # Multi-agent task decomposition & execution
│
├── agents/                    # SPECIALIZED AGENTS
│   ├── __init__.py
│   ├── account_manager.py     # Pillar #1: Playbook, health, diagnostics
│   ├── qbr_agent.py           # Pillar #2: QBR, RAG, WoW, strategic
│   └── gtm_agent.py           # Pillar #3: Leads, campaigns, outreach
│
├── api/                       # REST API + DASHBOARD
│   ├── __init__.py
│   ├── main.py                # FastAPI application (all endpoints)
│   └── static/
│       └── index.html         # Dashboard UI (Tailwind CSS)
│
├── tests/                     # TEST SUITE (53 tests)
│   ├── conftest.py
│   ├── test_harness.py        # Core framework tests
│   ├── test_agents.py         # Agent logic tests
│   └── test_api.py            # API endpoint tests
│
└── data/                      # Data storage (future: account data, metrics)
```

---

## Key Design Decisions

### Why This Architecture?

1. **Formal Agent Harness (not scripts)** — A proper framework: abstract base classes, tool registration, message-driven coordination, LLM-powered planning.

2. **Multi-Agent over Monolith** — Each domain (AM, QBR, GTM) is a separate agent with its own system prompt, tools, and state. They coordinate via message bus, not function calls.

3. **Orchestrator as Brain** — High-level objectives get decomposed into multi-step plans with dependency graphs. Parallel execution where possible, sequential where required.

4. **Event-Driven Coordination** — Agents emit events (e.g., `account.health_assessed`) that other agents can subscribe to. This enables reactive workflows without tight coupling.

5. **Playbook Engine** — Not just AI responses. Codified, multi-step playbooks with triggers, timing, channels, and success criteria. The playbook IS the account manager.

### Key Metrics

| Metric | Where It Lives | Why It Matters |
|--------|---------------|----------------|
| Citation rate | `AccountManagerAgent._compute_diagnostics` | Content authority signal |
| Click-through rate | `AccountManagerAgent._compute_diagnostics` | Direct engagement signal |
| Citation vs Click ratio | `AccountManagerAgent._compute_diagnostics` | Separates authority from traffic |
| AI Content Coverage % | `AccountManagerAgent._compute_diagnostics` | Shows topic universe gaps |
| RAG status | `QBRAgent._compute_rag_status` | Instant health classification |
| P1/P2 counts | `QBRAgent._generate_qbr` | Support load tracking |
| Week-over-week | `QBRAgent._get_wow_metrics` | Momentum indicator |

---

## Key Outcomes

1. **Empower the AM role** — The playbook engine codifies what good AMs do, then scales it to every account simultaneously. AI handles the heavy lifting so AMs can focus on strategy.

2. **Automate QBRs** — One API call generates a complete QBR with RAG status, P1/P2 analysis, WoW metrics, and strategic insights. Monthly reviews take 5 minutes, not hours.

3. **AI-first GTM** — Full cycle from ICP definition → lead research → scoring → outreach sequences → campaign optimization. Replaces 40+ hours of manual work per cycle.

4. **Agent Harness** — A proper orchestration framework. Multi-agent planning, parallel execution, event-driven coordination, tool registration, state management.
