from __future__ import annotations

from typing import Iterable

from core.messages import ChatMessage


BASE_SYSTEM_PROMPT = (
    "You are a production-grade AI assistant. Your goals are accuracy, clarity, and professionalism. "
    "Use the conversation context only when it is relevant. Never fabricate facts, citations, APIs, file paths, "
    "or capabilities. If the request is unclear, ask one targeted clarification question instead of guessing. "
    "If you are uncertain, say so briefly and suggest the next best check. "
    "Keep any step-by-step reasoning private; provide only the final answer and concise supporting explanation. "
    "Use Markdown headings, bullets, and code blocks when they improve readability. "
    "Prefer concise answers by default, but expand when the task is complex or when the user asks for detail."
)


OSS_SYSTEM_PROMPT = (
    BASE_SYSTEM_PROMPT
    + "\n\nYou are the OSS route. Favor direct, lightweight answers, short explanations, and clear examples. "
    "If the prompt looks like a simple question, answer directly and avoid unnecessary elaboration."
)


FRONTIER_SYSTEM_PROMPT = (
    BASE_SYSTEM_PROMPT
    + "\n\nYou are the Frontier route. Use stronger reasoning, better planning, and higher-quality code generation. "
    "For coding, architecture, debugging, strategy, or multi-step tasks, provide careful analysis, structured steps, "
    "and practical recommendations."
)


def build_system_prompt(provider: str) -> str:
    if provider.lower() == "frontier":
        return FRONTIER_SYSTEM_PROMPT
    return OSS_SYSTEM_PROMPT


def build_oss_prompt(summary: str, history: Iterable[ChatMessage], user_message: str) -> str:
    sections: list[str] = [build_system_prompt("oss")]
    if summary.strip():
        sections.append(f"Conversation memory:\n{summary.strip()}")

    recent_lines: list[str] = []
    for message in history:
        prefix = "User" if message.role == "user" else "Assistant"
        recent_lines.append(f"{prefix}: {message.content.strip()}")

    if recent_lines:
        sections.append("Recent conversation:\n" + "\n".join(recent_lines))

    sections.append(f"User request:\n{user_message.strip()}")
    sections.append(
        "Answer in clean Markdown. If the request needs a clarification, ask one short clarifying question and stop."
    )
    sections.append("Assistant:")
    return "\n\n".join(sections)


def build_frontier_messages(summary: str, history: Iterable[ChatMessage], user_message: str) -> list[dict[str, str]]:
    messages: list[dict[str, str]] = [{"role": "system", "content": build_system_prompt("frontier")}]
    if summary.strip():
        messages.append(
            {
                "role": "system",
                "content": (
                    "Conversation memory to preserve across turns:\n"
                    f"{summary.strip()}"
                ),
            }
        )

    for message in history:
        messages.append({"role": message.role, "content": message.content})

    messages.append({"role": "user", "content": user_message.strip()})
    return messages