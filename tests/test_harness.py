"""
Tests for the Agent Harness core components.
Tests: MessageBus, BaseAgent, Orchestrator
"""

import asyncio
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from harness.message_bus import MessageBus, AgentMessage, MessagePriority
from harness.base_agent import BaseAgent, AgentState, AgentTool
from harness.orchestrator import Orchestrator, TaskPlan, TaskStep
from harness.config import HarnessConfig, LLMConfig


# ============================================================
# MESSAGE BUS TESTS
# ============================================================

class TestMessageBus:
    """Test inter-agent communication layer."""

    @pytest.fixture
    def bus(self):
        return MessageBus()

    @pytest.mark.asyncio
    async def test_publish_stores_message(self, bus):
        msg = AgentMessage(
            source_agent="test_agent",
            topic="test.topic",
            payload={"key": "value"},
        )
        await bus.publish(msg)
        history = bus.get_history()
        assert len(history) == 1
        assert history[0].source_agent == "test_agent"
        assert history[0].payload == {"key": "value"}

    @pytest.mark.asyncio
    async def test_subscribe_and_dispatch(self, bus):
        received = []

        async def handler(msg):
            received.append(msg)

        bus.subscribe("test.topic", handler)

        msg = AgentMessage(source_agent="sender", topic="test.topic", payload={"data": 1})
        await bus.publish(msg)

        # Process one message
        task = asyncio.create_task(bus.process_messages())
        await asyncio.sleep(0.1)
        task.cancel()

        assert len(received) == 1
        assert received[0].payload == {"data": 1}

    @pytest.mark.asyncio
    async def test_broadcast_subscription(self, bus):
        received = []

        async def handler(msg):
            received.append(msg)

        bus.subscribe("*", handler)

        msg = AgentMessage(source_agent="any", topic="random.topic", payload={})
        await bus.publish(msg)

        task = asyncio.create_task(bus.process_messages())
        await asyncio.sleep(0.1)
        task.cancel()

        assert len(received) == 1

    @pytest.mark.asyncio
    async def test_history_filtering(self, bus):
        await bus.publish(AgentMessage(source_agent="a", topic="alpha", payload={}))
        await bus.publish(AgentMessage(source_agent="b", topic="beta", payload={}))
        await bus.publish(AgentMessage(source_agent="c", topic="alpha", payload={}))

        alpha_msgs = bus.get_history(topic="alpha")
        assert len(alpha_msgs) == 2

        all_msgs = bus.get_history()
        assert len(all_msgs) == 3

    @pytest.mark.asyncio
    async def test_history_limit(self, bus):
        for i in range(10):
            await bus.publish(AgentMessage(source_agent="a", topic="t", payload={"i": i}))

        limited = bus.get_history(limit=3)
        assert len(limited) == 3
        assert limited[0].payload == {"i": 7}

    @pytest.mark.asyncio
    async def test_message_priority(self, bus):
        msg = AgentMessage(
            source_agent="a",
            topic="urgent",
            payload={},
            priority=MessagePriority.CRITICAL,
        )
        await bus.publish(msg)
        assert bus.get_history()[0].priority == MessagePriority.CRITICAL

    @pytest.mark.asyncio
    async def test_message_targeting(self, bus):
        msg = AgentMessage(
            source_agent="sender",
            target_agent="receiver",
            topic="direct",
            payload={"secret": True},
        )
        await bus.publish(msg)
        assert bus.get_history()[0].target_agent == "receiver"

    @pytest.mark.asyncio
    async def test_handler_error_doesnt_crash_bus(self, bus):
        async def bad_handler(msg):
            raise ValueError("intentional error")

        async def good_handler(msg):
            pass

        bus.subscribe("test", bad_handler)
        bus.subscribe("test", good_handler)

        await bus.publish(AgentMessage(source_agent="a", topic="test", payload={}))

        task = asyncio.create_task(bus.process_messages())
        await asyncio.sleep(0.1)
        task.cancel()
        # Should not raise


# ============================================================
# BASE AGENT TESTS
# ============================================================

class ConcreteAgent(BaseAgent):
    """Concrete implementation for testing."""

    def _build_system_prompt(self) -> str:
        return "You are a test agent."

    async def execute(self, task):
        action = task.get("action", "default")
        if action == "fail":
            raise RuntimeError("Intentional failure")
        return {"result": "success", "action": action}


class TestBaseAgent:
    """Test the base agent lifecycle and capabilities."""

    @pytest.fixture
    def bus(self):
        return MessageBus()

    @pytest.fixture
    def agent(self, bus):
        with patch('harness.base_agent.AsyncOpenAI'):
            return ConcreteAgent(name="test_agent", message_bus=bus)

    def test_agent_initialization(self, agent):
        assert agent.name == "test_agent"
        assert agent.state.status == "idle"
        assert agent.state.run_count == 0
        assert agent.state.errors == []

    def test_tool_registration(self, agent):
        tool = AgentTool(name="test_tool", description="A test tool")
        agent.register_tool(tool)
        assert len(agent.tools) == 1
        assert agent.tools[0].name == "test_tool"

    @pytest.mark.asyncio
    async def test_run_success(self, agent):
        result = await agent.run({"action": "test"})
        assert result == {"result": "success", "action": "test"}
        assert agent.state.status == "idle"
        assert agent.state.run_count == 1
        assert agent.state.last_run is not None

    @pytest.mark.asyncio
    async def test_run_failure_updates_state(self, agent):
        with pytest.raises(RuntimeError):
            await agent.run({"action": "fail"})
        assert agent.state.status == "error"
        assert len(agent.state.errors) == 1
        assert "Intentional failure" in agent.state.errors[0]

    @pytest.mark.asyncio
    async def test_run_increments_count(self, agent):
        await agent.run({"action": "a"})
        await agent.run({"action": "b"})
        assert agent.state.run_count == 2

    @pytest.mark.asyncio
    async def test_emit_publishes_to_bus(self, agent, bus):
        await agent.emit("test.event", {"data": 42})
        history = bus.get_history()
        assert len(history) == 1
        assert history[0].source_agent == "test_agent"
        assert history[0].topic == "test.event"

    def test_system_prompt_set(self, agent):
        assert agent._system_prompt == "You are a test agent."


# ============================================================
# ORCHESTRATOR TESTS
# ============================================================

class TestOrchestrator:
    """Test multi-agent orchestration."""

    @pytest.fixture
    def orchestrator(self):
        return Orchestrator()

    @pytest.fixture
    def mock_agent(self):
        bus = MessageBus()
        with patch('harness.base_agent.AsyncOpenAI'):
            agent = ConcreteAgent(name="test_agent", message_bus=bus)
        return agent

    def test_register_agent(self, orchestrator, mock_agent):
        orchestrator.register_agent(mock_agent)
        assert "test_agent" in orchestrator.agents

    @pytest.mark.asyncio
    async def test_start_stop(self, orchestrator):
        await orchestrator.start()
        assert orchestrator._running is True
        await orchestrator.stop()
        assert orchestrator._running is False

    def test_get_agent_states(self, orchestrator, mock_agent):
        orchestrator.register_agent(mock_agent)
        states = orchestrator.get_agent_states()
        assert "test_agent" in states
        assert states["test_agent"]["status"] == "idle"
        assert states["test_agent"]["run_count"] == 0

    @pytest.mark.asyncio
    async def test_execute_plan_simple(self, orchestrator):
        bus = MessageBus()
        with patch('harness.base_agent.AsyncOpenAI'):
            agent = ConcreteAgent(name="account_manager", message_bus=bus)
        orchestrator.register_agent(agent)

        plan = TaskPlan(
            objective="test",
            steps=[TaskStep(id=1, agent="account_manager", action="analyze", params={})]
        )

        result = await orchestrator.execute_plan(plan)
        assert result["status"] == "completed"
        assert 1 in result["results"]

    @pytest.mark.asyncio
    async def test_execute_plan_with_dependencies(self, orchestrator):
        bus = MessageBus()
        with patch('harness.base_agent.AsyncOpenAI'):
            agent = ConcreteAgent(name="account_manager", message_bus=bus)
        orchestrator.register_agent(agent)

        plan = TaskPlan(
            objective="test deps",
            steps=[
                TaskStep(id=1, agent="account_manager", action="step1", params={}),
                TaskStep(id=2, agent="account_manager", action="step2", params={}, depends_on=[1]),
            ]
        )

        result = await orchestrator.execute_plan(plan)
        assert result["status"] == "completed"
        assert 1 in result["results"]
        assert 2 in result["results"]

    @pytest.mark.asyncio
    async def test_execute_plan_missing_agent(self, orchestrator):
        plan = TaskPlan(
            objective="test missing",
            steps=[TaskStep(id=1, agent="nonexistent", action="x", params={})]
        )

        result = await orchestrator.execute_plan(plan)
        assert result["status"] == "failed"

    @pytest.mark.asyncio
    async def test_execute_plan_handles_agent_error(self, orchestrator):
        bus = MessageBus()
        with patch('harness.base_agent.AsyncOpenAI'):
            agent = ConcreteAgent(name="account_manager", message_bus=bus)
        orchestrator.register_agent(agent)

        plan = TaskPlan(
            objective="test error",
            steps=[TaskStep(id=1, agent="account_manager", action="fail", params={})]
        )

        result = await orchestrator.execute_plan(plan)
        assert result["status"] == "failed"
        assert "error" in result["results"][1]


# ============================================================
# TASK PLAN MODEL TESTS
# ============================================================

class TestTaskModels:
    """Test Pydantic model validation."""

    def test_task_step_creation(self):
        step = TaskStep(id=1, agent="am", action="health", params={"account_id": "x"})
        assert step.status == "pending"
        assert step.depends_on == []
        assert step.result is None

    def test_task_plan_creation(self):
        plan = TaskPlan(objective="Test objective")
        assert plan.status == "pending"
        assert plan.steps == []
        assert plan.completed_at is None

    def test_agent_state_defaults(self):
        state = AgentState()
        assert state.status == "idle"
        assert state.run_count == 0
        assert state.memory == {}
