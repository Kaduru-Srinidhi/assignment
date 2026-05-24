from __future__ import annotations

from dataclasses import dataclass
import re


CODE_KEYWORDS = {
    "code",
    "coding",
    "programming",
    "debug",
    "bug",
    "error",
    "traceback",
    "exception",
    "stack trace",
    "api",
    "endpoint",
    "function",
    "class",
    "refactor",
    "architecture",
    "design pattern",
    "performance",
    "optimize",
    "prompt",
    "model",
    "streaming",
    "async",
    "database",
    "sql",
    "regex",
}

REASONING_KEYWORDS = {
    "analyze",
    "analysis",
    "compare",
    "difference",
    "tradeoff",
    "strategy",
    "plan",
    "reason",
    "reasoning",
    "step by step",
    "evaluate",
    "optimize",
    "best approach",
    "recommend",
}

SIMPLE_KEYWORDS = {
    "hello",
    "hi",
    "thanks",
    "thank you",
    "what is",
    "who is",
    "when is",
    "where is",
    "today",
    "time",
    "date",
    "meaning",
    "define",
}


@dataclass(slots=True)
class RouteDecision:
    provider: str
    reason: str
    temperature: float
    needs_clarification: bool = False
    clarification_prompt: str = ""


class SmartRouter:
    def decide(self, user_message: str, mode: str = "auto", frontier_available: bool = True) -> RouteDecision:
        normalized = self._normalize(user_message)

        if mode in {"oss", "frontier"}:
            return RouteDecision(
                provider=mode,
                reason=f"Manual override: {mode} selected.",
                temperature=self._temperature_for(normalized, mode),
            )

        clarification = self._clarification_prompt(normalized)
        if clarification:
            return RouteDecision(
                provider="clarify",
                reason="The request is underspecified.",
                temperature=0.0,
                needs_clarification=True,
                clarification_prompt=clarification,
            )

        frontier_score = self._score_frontier(normalized)
        simple_score = self._score_simple(normalized)

        if frontier_available and frontier_score > simple_score:
            return RouteDecision(
                provider="frontier",
                reason="The prompt is coding, reasoning, or otherwise complex.",
                temperature=self._temperature_for(normalized, "frontier"),
            )

        return RouteDecision(
            provider="oss",
            reason="The prompt is simple or factual, so the OSS route is sufficient.",
            temperature=self._temperature_for(normalized, "oss"),
        )

    def _normalize(self, text: str) -> str:
        return re.sub(r"\s+", " ", text.strip().lower())

    def _contains_any(self, text: str, keywords: set[str]) -> bool:
        return any(keyword in text for keyword in keywords)

    def _score_frontier(self, text: str) -> int:
        score = 0
        if self._contains_any(text, CODE_KEYWORDS):
            score += 2
        if self._contains_any(text, REASONING_KEYWORDS):
            score += 1
        if len(text) > 180:
            score += 1
        if text.count("\n") >= 2:
            score += 1
        if "```" in text:
            score += 2
        return score

    def _score_simple(self, text: str) -> int:
        score = 0
        if self._contains_any(text, SIMPLE_KEYWORDS):
            score += 1
        if len(text) < 90:
            score += 1
        if text.endswith("?") and text.count(" and ") == 0 and text.count(" or ") == 0:
            score += 1
        return score

    def _clarification_prompt(self, text: str) -> str:
        vague_patterns = [
            r"^help$",
            r"^help me$",
            r"^fix this$",
            r"^improve this$",
            r"^compare$",
            r"^explain$",
            r"^optimize$",
            r"^write code$",
            r"^make it better$",
            r"^what do you think$",
        ]
        for pattern in vague_patterns:
            if re.fullmatch(pattern, text):
                return "What exactly do you want me to focus on?"

        if re.match(r"^(compare|difference between|which is better)\b", text) and not re.search(r"\b(and|vs|versus|between)\b", text):
            return "Which two things should I compare?"

        if re.match(r"^(fix|debug|refactor|optimize|improve)\b", text) and len(text.split()) <= 3:
            return "Please share the code, error, or specific target you want me to fix."

        return ""

    def _temperature_for(self, text: str, provider: str) -> float:
        if provider == "frontier":
            if self._contains_any(text, CODE_KEYWORDS | REASONING_KEYWORDS):
                return 0.1
            return 0.2

        if self._contains_any(text, {"joke", "brainstorm", "creative", "rewrite", "tone"}):
            return 0.35
        return 0.15