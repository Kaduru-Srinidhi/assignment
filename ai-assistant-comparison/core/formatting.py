from __future__ import annotations

import re


def normalize_response(text: str) -> str:
    cleaned = text.strip()
    cleaned = re.sub(r"^(?:assistant|response|answer)\s*:\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    cleaned = re.sub(r"[ \t]+\n", "\n", cleaned)
    return cleaned.strip()


def ensure_non_empty_response(text: str, fallback: str) -> str:
    cleaned = normalize_response(text)
    return cleaned if cleaned else fallback


def format_clarification(prompt: str) -> str:
    question = prompt.strip()
    if not question.endswith("?"):
        question += "?"
    return question