"""Base agent class for biotech research agents."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Generic, TypeVar

T = TypeVar("T")


class AgentResult(Generic[T]):
    """Wrapper for agent output with metadata."""

    def __init__(self, data: T, source: str = "", note: str = ""):
        self.data = data
        self.source = source
        self.note = note


class BaseAgent(ABC, Generic[T]):
    """Abstract base class for all research agents."""

    name: str = "base"
    category: str = "general"

    @abstractmethod
    async def run(self, **kwargs: Any) -> AgentResult[T]:
        """Execute the agent and return a typed result."""
        ...
