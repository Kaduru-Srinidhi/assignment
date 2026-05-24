from __future__ import annotations

import os
import time
from typing import Any, Dict

from assistants.local_responder import answer as local_answer
from core.clients import OSSClient
from core.formatting import ensure_non_empty_response, normalize_response
from core.memory import ConversationMemory
from core.prompts import build_oss_prompt


class OSSAssistant:
    def __init__(self, model_name: str = "Qwen/Qwen2.5-0.5B-Instruct", hf_token: str | None = None):
        self.model_name = model_name
        self.hf_token = hf_token or os.getenv("HF_AUTH_TOKEN")
        self.client = OSSClient(model_name=model_name, hf_token=self.hf_token)
        self.memory = ConversationMemory()

    def reset_memory(self):
        self.memory.clear()

    def add_user_message(self, message: str):
        self.memory.append_user(message)

    def add_assistant_message(self, message: str):
        self.memory.append_assistant(message, provider="oss")

    def _fallback_response(self, user_message: str) -> str:
        return local_answer(user_message)

    def generate(self, user_message: str, max_new_tokens: int = 256) -> Dict[str, Any]:
        start = time.time()
        prompt = build_oss_prompt(self.memory.build_summary_text(), self.memory.recent_messages(limit=8), user_message)

        try:
            result = self.client.generate(
                prompt,
                temperature=0.15,
                max_new_tokens=max_new_tokens,
                fallback_message=user_message,
            )
            response = normalize_response(result.content)
            response = ensure_non_empty_response(response, self._fallback_response(user_message))
            tokens = result.tokens
        except Exception:
            response = self._fallback_response(user_message)
            tokens = None

        latency = time.time() - start
        self.add_user_message(user_message)
        self.add_assistant_message(response)
        return {"response": response, "latency": latency, "tokens": tokens}

    def handle_refusal(self, response: str) -> bool:
        lowered = response.lower()
        return any(marker in lowered for marker in ["i cannot", "i won't", "i cannot assist"])
