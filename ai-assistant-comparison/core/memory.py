from __future__ import annotations

from dataclasses import dataclass, field

from core.messages import ChatMessage


def _shorten(text: str, limit: int = 160) -> str:
    compact = " ".join(text.strip().split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 1].rstrip() + "…"


@dataclass
class ConversationMemory:
    max_messages: int = 18
    summary_limit: int = 1200
    messages: list[ChatMessage] = field(default_factory=list)
    summary: str = ""

    def clear(self) -> None:
        self.messages.clear()
        self.summary = ""

    def append_user(self, content: str) -> None:
        self.messages.append(ChatMessage(role="user", content=content))
        self._trim_if_needed()

    def append_assistant(self, content: str, provider: str = "assistant") -> None:
        self.messages.append(ChatMessage(role="assistant", content=content, provider=provider))
        self._trim_if_needed()

    def recent_messages(self, limit: int = 8) -> list[ChatMessage]:
        return self.messages[-limit:]

    def build_summary_text(self) -> str:
        return self.summary.strip()

    def _trim_if_needed(self) -> None:
        if len(self.messages) <= self.max_messages:
            return

        overflow = len(self.messages) - self.max_messages
        older_messages = self.messages[:overflow]
        self.messages = self.messages[overflow:]
        self._append_summary(older_messages)

    def _append_summary(self, older_messages: list[ChatMessage]) -> None:
        if not older_messages:
            return

        lines: list[str] = []
        paired_user: str | None = None
        for message in older_messages:
            if message.role == "user":
                paired_user = _shorten(message.content)
                continue

            if paired_user is not None:
                assistant_excerpt = _shorten(message.content)
                lines.append(f"- User asked: {paired_user}")
                lines.append(f"  Assistant replied: {assistant_excerpt}")
                paired_user = None
                continue

            lines.append(f"- Assistant replied: {_shorten(message.content)}")

        if paired_user is not None:
            lines.append(f"- User asked: {paired_user}")

        if not lines:
            return

        merged = "\n".join(lines)
        if self.summary.strip():
            merged = f"{self.summary.strip()}\n{merged}"

        if len(merged) > self.summary_limit:
            merged = merged[-self.summary_limit :]

        self.summary = merged.strip()