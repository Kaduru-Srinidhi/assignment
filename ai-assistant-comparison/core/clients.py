from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable

from openai import OpenAI

from assistants.local_responder import answer as local_answer
from core.formatting import ensure_non_empty_response, normalize_response


@dataclass(slots=True)
class GenerationResult:
    content: str
    provider: str
    latency: float
    tokens: dict[str, Any] | None = None
    raw_response: Any = None
    metadata: dict[str, Any] = field(default_factory=dict)


def _retry(callable_obj: Callable[[], Any], attempts: int = 3, base_delay: float = 0.5) -> Any:
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            return callable_obj()
        except Exception as exc:  # pragma: no cover - defensive network handling
            last_error = exc
            if attempt == attempts - 1:
                break
            time.sleep(base_delay * (2**attempt))

    if last_error is not None:
        raise last_error
    raise RuntimeError("Unexpected retry failure.")


def _extract_generation_text(raw_output: Any) -> str:
    if isinstance(raw_output, list) and raw_output:
        first_item = raw_output[0]
        if isinstance(first_item, dict):
            for key in ("generated_text", "text", "summary_text"):
                value = first_item.get(key)
                if isinstance(value, str) and value.strip():
                    return value
    if isinstance(raw_output, dict):
        for key in ("generated_text", "text"):
            value = raw_output.get(key)
            if isinstance(value, str) and value.strip():
                return value
    if isinstance(raw_output, str):
        return raw_output
    return ""


class LocalFallbackClient:
    provider = "local"

    def generate(self, user_message: str) -> GenerationResult:
        start = time.time()
        content = local_answer(user_message)
        return GenerationResult(
            content=ensure_non_empty_response(content, "I need a little more detail to answer that safely."),
            provider=self.provider,
            latency=time.time() - start,
            tokens=None,
        )


class OSSClient:
    provider = "oss"

    def __init__(self, model_name: str = "Qwen/Qwen2.5-0.5B-Instruct", hf_token: str | None = None) -> None:
        self.model_name = model_name
        self.hf_token = hf_token
        self._pipeline = None
        self.load_error: str | None = None

    def _load_pipeline(self):
        if self._pipeline is not None:
            return self._pipeline

        try:
            transformers_module = __import__("transformers", fromlist=["pipeline"])
            pipeline = transformers_module.pipeline
            pipeline_kwargs: dict[str, Any] = {
                "model": self.model_name,
                "device_map": "auto",
                "low_cpu_mem_usage": True,
            }
            if self.hf_token:
                pipeline_kwargs["token"] = self.hf_token
            self._pipeline = pipeline("text-generation", **pipeline_kwargs)
            self.load_error = None
        except Exception as exc:  # pragma: no cover - depends on local model availability
            self._pipeline = None
            self.load_error = str(exc)

        return self._pipeline

    def generate(
        self,
        prompt: str,
        temperature: float = 0.15,
        max_new_tokens: int = 256,
        fallback_message: str = "",
    ) -> GenerationResult:
        start = time.time()
        pipeline = self._load_pipeline()
        if pipeline is None:
            raise RuntimeError(self.load_error or "OSS model is unavailable.")

        def _invoke() -> Any:
            generation_kwargs: dict[str, Any] = {
                "max_new_tokens": max_new_tokens,
                "do_sample": temperature > 0.2,
                "temperature": max(0.1, temperature),
                "return_full_text": False,
            }
            return pipeline(prompt, **generation_kwargs)

        raw_output = _retry(_invoke)
        content = normalize_response(_extract_generation_text(raw_output))
        fallback_text = fallback_message or prompt
        return GenerationResult(
            content=ensure_non_empty_response(content, local_answer(fallback_text)),
            provider=self.provider,
            latency=time.time() - start,
            tokens=None,
            raw_response=raw_output,
            metadata={"load_error": self.load_error},
        )


class FrontierClient:
    provider = "frontier"

    def __init__(self, model_name: str = "gpt-4.1", openai_api_key: str | None = None) -> None:
        self.model_name = model_name
        self.openai_api_key = openai_api_key
        if not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY is not set.")
        self.client = OpenAI(api_key=self.openai_api_key)

    def _create_completion(self, messages: list[dict[str, str]], temperature: float, stream: bool = False):
        return self.client.chat.completions.create(
            model=self.model_name,
            messages=messages,
            temperature=temperature,
            stream=stream,
            timeout=30,
        )

    def generate(self, messages: list[dict[str, str]], temperature: float = 0.0) -> GenerationResult:
        start = time.time()

        def _invoke() -> Any:
            return self._create_completion(messages, temperature, stream=False)

        raw_response = _retry(_invoke)
        content = getattr(raw_response.choices[0].message, "content", "") or ""
        usage = getattr(raw_response, "usage", None)
        tokens = usage.model_dump() if hasattr(usage, "model_dump") else (usage.to_dict() if hasattr(usage, "to_dict") else None)
        return GenerationResult(
            content=ensure_non_empty_response(content, local_answer(messages[-1]["content"])),
            provider=self.provider,
            latency=time.time() - start,
            tokens=tokens,
            raw_response=raw_response,
        )

    def stream(self, messages: list[dict[str, str]], temperature: float = 0.0) -> Iterable[str]:
        stream = _retry(lambda: self._create_completion(messages, temperature, stream=True))
        for chunk in stream:
            delta = getattr(chunk.choices[0].delta, "content", None)
            if delta:
                yield delta