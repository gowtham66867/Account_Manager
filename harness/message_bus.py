"""
Message Bus — Inter-agent communication layer.

Agents publish events and subscribe to topics. The orchestrator routes
messages and ensures agents coordinate without tight coupling.
"""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Coroutine

from pydantic import BaseModel, Field
import structlog

logger = structlog.get_logger()


class MessagePriority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"


class AgentMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    source_agent: str
    target_agent: str | None = None  # None = broadcast
    topic: str
    payload: dict[str, Any] = {}
    priority: MessagePriority = MessagePriority.NORMAL
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    correlation_id: str | None = None


class MessageBus:
    """In-process async message bus for agent coordination."""

    def __init__(self):
        self._subscribers: dict[str, list[Callable[[AgentMessage], Coroutine]]] = {}
        self._history: list[AgentMessage] = []
        self._queue: asyncio.Queue[AgentMessage] = asyncio.Queue()

    def subscribe(self, topic: str, handler: Callable[[AgentMessage], Coroutine]):
        if topic not in self._subscribers:
            self._subscribers[topic] = []
        self._subscribers[topic].append(handler)
        logger.info("subscription_added", topic=topic, handler=handler.__qualname__)

    async def publish(self, message: AgentMessage):
        self._history.append(message)
        await self._queue.put(message)
        logger.info(
            "message_published",
            source=message.source_agent,
            topic=message.topic,
            target=message.target_agent,
        )

    async def process_messages(self):
        """Main loop — processes queued messages and dispatches to subscribers."""
        while True:
            message = await self._queue.get()
            handlers = self._subscribers.get(message.topic, [])
            broadcast_handlers = self._subscribers.get("*", [])

            for handler in handlers + broadcast_handlers:
                try:
                    await handler(message)
                except Exception as e:
                    logger.error("handler_error", handler=handler.__qualname__, error=str(e))

            self._queue.task_done()

    def get_history(self, topic: str | None = None, limit: int = 50) -> list[AgentMessage]:
        msgs = self._history if topic is None else [m for m in self._history if m.topic == topic]
        return msgs[-limit:]
