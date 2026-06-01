"""Base classes for the AI agent team."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..generation.content_engine import ContentEngine


@dataclass
class AgentResult:
    agent: str
    summary: str
    artifacts: list = field(default_factory=list)
    data: dict[str, Any] = field(default_factory=dict)


class Agent:
    """Base agent.

    Each specialized agent owns a slice of the pre-sales / solutioning value
    chain. Agents share a :class:`ContentEngine` and emit :class:`AgentResult`
    objects the orchestrator collects.
    """

    name: str = "Agent"
    role: str = "Generic agent"

    def __init__(self, content: ContentEngine | None = None) -> None:
        self.content = content or ContentEngine()

    def run(self, **kwargs) -> AgentResult:  # pragma: no cover - overridden
        raise NotImplementedError

    def __repr__(self) -> str:  # pragma: no cover
        return f"<{self.__class__.__name__} name={self.name!r}>"
