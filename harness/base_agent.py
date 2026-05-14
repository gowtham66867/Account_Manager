"""
Base Agent — Abstract foundation for all specialized agents.

Every agent in the harness inherits from this class. It provides:
- LLM integration (Google Gemini / OpenAI)
- Message bus connectivity
- State management
- Structured logging
- Tool registration pattern
"""

from __future__ import annotations

import abc
import asyncio
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field
import structlog

from harness.config import config
from harness.message_bus import AgentMessage, MessageBus, MessagePriority

logger = structlog.get_logger()


class AgentState(BaseModel):
    """Tracks agent lifecycle and working memory."""
    status: str = "idle"  # idle | running | waiting | error
    last_run: datetime | None = None
    run_count: int = 0
    memory: dict[str, Any] = {}
    errors: list[str] = []


class AgentTool(BaseModel):
    """A tool/function the agent can invoke."""
    name: str
    description: str
    parameters: dict[str, Any] = {}
    handler: Any = None  # callable

    class Config:
        arbitrary_types_allowed = True


class BaseAgent(abc.ABC):
    """Abstract base for all harness agents."""

    def __init__(self, name: str, message_bus: MessageBus):
        self.name = name
        self.message_bus = message_bus
        self.state = AgentState()
        self.tools: list[AgentTool] = []
        self._provider = config.llm.provider
        self._init_llm_client()
        self._system_prompt = self._build_system_prompt()

        # Subscribe to messages directed at this agent
        self.message_bus.subscribe(f"agent.{self.name}", self._handle_message)
        self.message_bus.subscribe("broadcast", self._handle_message)

    def _init_llm_client(self):
        """Initialize the LLM client based on configured provider."""
        if self._provider == "gemini":
            import google.generativeai as genai
            genai.configure(api_key=config.llm.google_api_key)
            self._gemini_model = genai.GenerativeModel(config.llm.model)
        else:
            from openai import AsyncOpenAI
            self._client = AsyncOpenAI(api_key=config.llm.api_key)

    @abc.abstractmethod
    def _build_system_prompt(self) -> str:
        """Each agent defines its own persona and instructions."""
        ...

    @abc.abstractmethod
    async def execute(self, task: dict[str, Any]) -> dict[str, Any]:
        """Core execution logic for the agent."""
        ...

    def register_tool(self, tool: AgentTool):
        self.tools.append(tool)
        logger.info("tool_registered", agent=self.name, tool=tool.name)

    async def think(self, prompt: str, context: dict[str, Any] | None = None) -> str:
        """Invoke LLM with agent's system prompt + user prompt."""
        if self._provider == "gemini":
            return await self._think_gemini(prompt, context)
        else:
            return await self._think_openai(prompt, context)

    async def _think_gemini(self, prompt: str, context: dict[str, Any] | None = None) -> str:
        """Use Google Gemini for inference."""
        full_prompt = f"{self._system_prompt}\n\n"
        if context:
            full_prompt += f"Context: {context}\n\n"
        full_prompt += prompt

        try:
            response = await asyncio.to_thread(
                self._gemini_model.generate_content,
                full_prompt,
                generation_config={
                    "temperature": config.llm.temperature,
                    "max_output_tokens": config.llm.max_tokens,
                },
            )
            return response.text
        except Exception as e:
            logger.error("gemini_error", agent=self.name, error=str(e))
            raise RuntimeError(f"Gemini API error: {e}")

    async def _think_openai(self, prompt: str, context: dict[str, Any] | None = None) -> str:
        """Use OpenAI for inference."""
        from openai import RateLimitError, AuthenticationError, APIError

        messages = [
            {"role": "system", "content": self._system_prompt},
        ]
        if context:
            messages.append({"role": "system", "content": f"Context: {context}"})
        messages.append({"role": "user", "content": prompt})

        try:
            response = await self._client.chat.completions.create(
                model=config.llm.model,
                messages=messages,
                temperature=config.llm.temperature,
                max_tokens=config.llm.max_tokens,
            )
            return response.choices[0].message.content
        except RateLimitError as e:
            logger.error("llm_rate_limit", agent=self.name, error=str(e))
            raise RuntimeError(f"OpenAI quota exceeded. Details: {e}")
        except AuthenticationError as e:
            logger.error("llm_auth_error", agent=self.name, error=str(e))
            raise RuntimeError(f"OpenAI auth failed. Details: {e}")
        except APIError as e:
            logger.error("llm_api_error", agent=self.name, error=str(e))
            raise RuntimeError(f"OpenAI API error: {e}")

    async def emit(self, topic: str, payload: dict[str, Any], target: str | None = None,
                   priority: MessagePriority = MessagePriority.NORMAL):
        """Publish a message to the bus."""
        msg = AgentMessage(
            source_agent=self.name,
            target_agent=target,
            topic=topic,
            payload=payload,
            priority=priority,
        )
        await self.message_bus.publish(msg)

    async def _handle_message(self, message: AgentMessage):
        """Default message handler — can be overridden by subclasses."""
        logger.info("message_received", agent=self.name, topic=message.topic)
        if message.topic == f"agent.{self.name}.execute":
            result = await self.execute(message.payload)
            await self.emit(
                topic=f"agent.{self.name}.result",
                payload=result,
                target=message.source_agent,
            )

    async def run(self, task: dict[str, Any]) -> dict[str, Any]:
        """Lifecycle wrapper around execute."""
        self.state.status = "running"
        self.state.last_run = datetime.utcnow()
        self.state.run_count += 1

        try:
            result = await self.execute(task)
            self.state.status = "idle"
            return result
        except Exception as e:
            self.state.status = "error"
            self.state.errors.append(str(e))
            logger.error("agent_error", agent=self.name, error=str(e))
            raise
