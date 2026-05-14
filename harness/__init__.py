"""
Agent Harness — Multi-Agent Orchestration Framework
Built for Contently/Kayako AI Account Management

Architecture:
    Orchestrator -> MessageBus -> [AccountManagerAgent, QBRAgent, GTMAgent]
    Each agent is autonomous but coordinated via the harness.
"""

__version__ = "0.1.0"
