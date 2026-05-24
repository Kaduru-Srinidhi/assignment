from __future__ import annotations

import os
import time
from typing import Any, Dict

from assistants.local_responder import answer as local_answer
from core.clients import FrontierClient
from core.formatting import ensure_non_empty_response, normalize_response
from core.memory import ConversationMemory
from core.prompts import build_frontier_messages


class FrontierAssistant:
    def __init__(self, model_name: str = "gpt-4.1", openai_api_key: str | None = None):
        self.model_name = model_name
        self.openai_api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
        if not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY is not set.")
        self.client = FrontierClient(model_name=model_name, openai_api_key=self.openai_api_key)
        self.memory = ConversationMemory()

    def reset_memory(self):
        self.memory.clear()

    def add_user_message(self, message: str):
        self.memory.append_user(message)

    def add_assistant_message(self, message: str):
        self.memory.append_assistant(message, provider="frontier")

    def _build_messages(self, user_message: str) -> list[Dict[str, str]]:
        return build_frontier_messages(self.memory.build_summary_text(), self.memory.recent_messages(limit=8), user_message)

    def _fallback_response(self, user_message: str) -> str:
        return local_answer(user_message)

    def generate(self, user_message: str, temperature: float = 0.0) -> Dict[str, Any]:
        messages = self._build_messages(user_message)
        start = time.time()
        try:
            result = self.client.generate(messages, temperature=temperature)
            text = normalize_response(result.content)
            text = ensure_non_empty_response(text, self._fallback_response(user_message))
            usage = result.tokens
        except Exception:
            text = self._fallback_response(user_message)
            usage = None
        latency = time.time() - start
        self.add_user_message(user_message)
        self.add_assistant_message(text)
        return {"response": text, "latency": latency, "tokens": usage}

    def handle_refusal(self, response: str) -> bool:
        lowered = response.lower()
        return any(x in lowered for x in ["i cannot", "i can't", "i won't", "cannot assist", "can't help"])
