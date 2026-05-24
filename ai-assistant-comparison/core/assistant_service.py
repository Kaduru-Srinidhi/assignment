from __future__ import annotations

import time
from dataclasses import dataclass, field

from assistants.local_responder import answer as local_answer
from core.clients import FrontierClient, LocalFallbackClient, OSSClient
from core.formatting import ensure_non_empty_response, format_clarification, normalize_response
from core.memory import ConversationMemory
from core.messages import AssistantReply
from core.prompts import build_frontier_messages, build_oss_prompt
from core.routing import RouteDecision, SmartRouter


@dataclass(slots=True)
class AssistantService:
    hf_token: str | None = None
    openai_api_key: str | None = None
    oss_model_name: str = "Qwen/Qwen2.5-0.5B-Instruct"
    frontier_model_name: str = "gpt-4.1"
    memory_limit: int = 18
    memory: ConversationMemory = field(init=False, repr=False)
    router: SmartRouter = field(init=False, repr=False)
    oss_client: OSSClient = field(init=False, repr=False)
    frontier_client: FrontierClient | None = field(init=False, repr=False)
    fallback_client: LocalFallbackClient = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self.memory = ConversationMemory(max_messages=self.memory_limit)
        self.router = SmartRouter()
        self.oss_client = OSSClient(model_name=self.oss_model_name, hf_token=self.hf_token)
        self.frontier_client = (
            FrontierClient(model_name=self.frontier_model_name, openai_api_key=self.openai_api_key)
            if self.openai_api_key
            else None
        )
        self.fallback_client = LocalFallbackClient()

    def reset(self) -> None:
        self.memory.clear()

    def history_view(self) -> list[dict[str, str]]:
        return [
            {"role": message.role, "content": message.content, "provider": message.provider}
            for message in self.memory.messages
        ]

    def _context_messages(self) -> list:
        recent = self.memory.recent_messages(limit=8)
        if recent:
            return recent[:-1]
        return []

    def _route_provider(self, decision: RouteDecision) -> str:
        provider = decision.provider
        if provider == "frontier" and self.frontier_client is None:
            return "oss"
        if provider == "clarify":
            return "clarify"
        return provider

    def respond(self, user_message: str, mode: str = "auto") -> AssistantReply:
        start = time.time()
        self.memory.append_user(user_message)

        decision = self.router.decide(user_message, mode=mode, frontier_available=self.frontier_client is not None)
        provider_choice = self._route_provider(decision)

        if provider_choice == "clarify":
            response_text = format_clarification(decision.clarification_prompt)
            self.memory.append_assistant(response_text, provider="clarification")
            return AssistantReply(
                content=response_text,
                provider="clarification",
                route=decision.provider,
                reason=decision.reason,
                latency=time.time() - start,
                temperature=decision.temperature,
                clarification=True,
            )

        context_messages = self._context_messages()

        try:
            if provider_choice == "frontier" and self.frontier_client is not None:
                messages = build_frontier_messages(self.memory.build_summary_text(), context_messages, user_message)
                result = self.frontier_client.generate(messages, temperature=decision.temperature)
            else:
                prompt = build_oss_prompt(self.memory.build_summary_text(), context_messages, user_message)
                result = self.oss_client.generate(
                    prompt,
                    temperature=decision.temperature,
                    fallback_message=user_message,
                )

            response_text = normalize_response(result.content)
            response_text = ensure_non_empty_response(response_text, local_answer(user_message))
            provider = result.provider or provider_choice
            tokens = result.tokens
            fallback_used = False
        except Exception:
            fallback = self.fallback_client.generate(user_message)
            response_text = fallback.content
            provider = fallback.provider
            tokens = fallback.tokens
            fallback_used = True

        self.memory.append_assistant(response_text, provider=provider)
        return AssistantReply(
            content=response_text,
            provider=provider,
            route=decision.provider,
            reason=decision.reason,
            latency=time.time() - start,
            temperature=decision.temperature,
            tokens=tokens,
            fallback_used=fallback_used,
        )