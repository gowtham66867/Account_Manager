"""
Orchestrator — The brain of the Agent Harness.

Coordinates multi-agent workflows:
1. Receives high-level objectives (e.g., "run renewal playbook for account X")
2. Decomposes into sub-tasks
3. Delegates to specialized agents
4. Aggregates results
5. Handles failures and retries

This is the core agent harness powering the multi-agent system.
"""

from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field
import structlog

from harness.base_agent import BaseAgent
from harness.message_bus import AgentMessage, MessageBus, MessagePriority
from harness.config import config

logger = structlog.get_logger()


class TaskPlan(BaseModel):
    """A decomposed plan of sub-tasks for agents."""
    objective: str
    steps: list[TaskStep] = []
    status: str = "pending"  # pending | in_progress | completed | failed
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None


class TaskStep(BaseModel):
    """A single step in a task plan."""
    id: int
    agent: str
    action: str
    params: dict[str, Any] = {}
    depends_on: list[int] = []
    status: str = "pending"
    result: dict[str, Any] | None = None


class Orchestrator:
    """
    Multi-agent orchestrator.
    
    Manages agent lifecycle, task decomposition, parallel execution,
    and result aggregation across:
    - AccountManagerAgent (playbook, renewals, diagnostics)
    - QBRAgent (quarterly reviews, dashboards, metrics)
    - GTMAgent (top-of-funnel, outreach, campaigns)
    """

    def __init__(self):
        self.message_bus = MessageBus()
        self.agents: dict[str, BaseAgent] = {}
        self.plans: list[TaskPlan] = []
        self._running = False

    def register_agent(self, agent: BaseAgent):
        self.agents[agent.name] = agent
        logger.info("agent_registered", name=agent.name)

    async def start(self):
        """Start the orchestrator and message processing loop."""
        self._running = True
        logger.info("orchestrator_started", agents=list(self.agents.keys()))
        asyncio.create_task(self.message_bus.process_messages())

    async def stop(self):
        self._running = False
        logger.info("orchestrator_stopped")

    async def _call_llm(self, prompt: str) -> str:
        """Provider-agnostic LLM call for orchestrator planning."""
        if config.llm.provider == "gemini":
            import google.generativeai as genai
            genai.configure(api_key=config.llm.google_api_key)
            model = genai.GenerativeModel(config.llm.model)
            response = await asyncio.to_thread(
                model.generate_content,
                prompt,
                generation_config={"temperature": 0.1, "max_output_tokens": 4096},
            )
            return response.text
        else:
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=config.llm.api_key)
            response = await client.chat.completions.create(
                model=config.llm.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
            )
            return response.choices[0].message.content

    async def plan(self, objective: str, context: dict[str, Any] | None = None) -> TaskPlan:
        """
        Decompose a high-level objective into a multi-agent plan.
        Uses LLM to determine which agents to invoke and in what order.
        """
        available_agents = "\n".join(
            f"- {name}: {agent._build_system_prompt()[:200]}"
            for name, agent in self.agents.items()
        )

        planning_prompt = f"""You are a task planner for a multi-agent system managing SaaS accounts.

Available agents:
{available_agents}

Objective: {objective}
Context: {context or 'None'}

Decompose this objective into ordered steps. Each step should specify:
- which agent handles it
- what action to take
- parameters needed
- dependencies on prior steps

Return as JSON array of steps:
[{{"id": 1, "agent": "agent_name", "action": "action_name", "params": {{}}, "depends_on": []}}]
"""
        raw_content = await self._call_llm(planning_prompt)

        import json
        import re
        try:
            # Strip markdown code fences if present
            json_match = re.search(r'```(?:json)?\s*([\s\S]*?)```', raw_content)
            json_str = json_match.group(1).strip() if json_match else raw_content.strip()
            steps_raw = json.loads(json_str)
            if isinstance(steps_raw, dict) and "steps" in steps_raw:
                steps_raw = steps_raw["steps"]
            steps = [TaskStep(**s) for s in steps_raw]
        except (json.JSONDecodeError, KeyError, TypeError, Exception) as e:
            logger.error("plan_parse_error", error=str(e), raw=raw_content[:500] if 'raw_content' in dir() else "")
            steps = [TaskStep(id=1, agent="account_manager", action="analyze", params={"objective": objective})]

        plan = TaskPlan(objective=objective, steps=steps)
        self.plans.append(plan)
        return plan

    async def execute_plan(self, plan: TaskPlan) -> dict[str, Any]:
        """Execute a task plan, respecting dependencies."""
        plan.status = "in_progress"
        results: dict[int, dict[str, Any]] = {}

        # Group steps by dependency level for parallel execution
        executed = set()
        while len(executed) < len(plan.steps):
            ready = [
                step for step in plan.steps
                if step.id not in executed
                and all(dep in executed for dep in step.depends_on)
            ]

            if not ready:
                logger.error("plan_deadlock", plan=plan.objective)
                plan.status = "failed"
                break

            # Execute ready steps in parallel
            tasks = []
            for step in ready:
                agent = self.agents.get(step.agent)
                if agent:
                    task_input = {
                        "action": step.action,
                        "params": step.params,
                        "prior_results": {dep: results.get(dep) for dep in step.depends_on},
                    }
                    tasks.append((step, agent.run(task_input)))
                else:
                    logger.warning("agent_not_found", agent=step.agent)
                    step.status = "failed"
                    executed.add(step.id)

            # Await all parallel tasks
            for step, coro in tasks:
                try:
                    result = await coro
                    step.status = "completed"
                    step.result = result
                    results[step.id] = result
                except Exception as e:
                    step.status = "failed"
                    step.result = {"error": str(e)}
                    results[step.id] = step.result
                    logger.error("step_failed", step_id=step.id, error=str(e))
                executed.add(step.id)

        all_completed = all(s.status == "completed" for s in plan.steps)
        plan.status = "completed" if all_completed else "failed"
        plan.completed_at = datetime.utcnow()

        return {
            "objective": plan.objective,
            "status": plan.status,
            "results": results,
        }

    async def run_objective(self, objective: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        """High-level entry: plan + execute in one call."""
        plan = await self.plan(objective, context)
        return await self.execute_plan(plan)

    def get_agent_states(self) -> dict[str, dict]:
        """Return health/status of all agents."""
        return {
            name: {
                "status": agent.state.status,
                "last_run": agent.state.last_run.isoformat() if agent.state.last_run else None,
                "run_count": agent.state.run_count,
                "error_count": len(agent.state.errors),
            }
            for name, agent in self.agents.items()
        }
