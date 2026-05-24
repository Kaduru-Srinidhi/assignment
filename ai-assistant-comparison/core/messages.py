from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal


Role = Literal["system", "user", "assistant"]


@dataclass(slots=True)
class ChatMessage:
    role: Role
    content: str
    provider: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class AssistantReply:
    content: str
    provider: str
    route: str
    reason: str
    latency: float
    temperature: float
    tokens: dict[str, Any] | None = None
    fallback_used: bool = False
    clarification: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)