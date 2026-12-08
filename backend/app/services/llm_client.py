from __future__ import annotations

import random
import time
from dataclasses import dataclass
from typing import Protocol

from app.core.config import settings


@dataclass
class LLMResponse:
    output: str
    input_tokens: int
    output_tokens: int
    latency_ms: float
    cost_usd: float


class LLMClient(Protocol):
    def generate(self, prompt: str, model: str) -> LLMResponse: ...


# Approximate USD per 1M tokens (input, output). Used for cost estimation only.
MODEL_PRICING: dict[str, tuple[float, float]] = {
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4o": (2.50, 10.00),
    "claude-3-5-haiku-latest": (0.80, 4.00),
    "claude-3-5-sonnet-latest": (3.00, 15.00),
    "mock-small": (0.0, 0.0),
    "mock-large": (0.0, 0.0),
}


def estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    in_price, out_price = MODEL_PRICING.get(model, (0.50, 1.50))
    return (input_tokens / 1_000_000) * in_price + (output_tokens / 1_000_000) * out_price


def rough_token_count(text: str) -> int:
    # Simple heuristic: ~4 chars per token, minimum 1.
    return max(1, len(text) // 4)


class MockLLMClient:
    """Deterministic-ish mock client for local dev and CI (no API keys)."""

    def generate(self, prompt: str, model: str) -> LLMResponse:
        start = time.perf_counter()
        # Simulate small latency variance; keep it fast.
        simulated_ms = 40 + (len(prompt) % 60) + random.randint(0, 20)
        time.sleep(min(simulated_ms, 120) / 1000.0)

        input_tokens = rough_token_count(prompt)
        # Produce a stable "answer" that can match expected when expected is provided.
        normalized = " ".join(prompt.strip().split())
        output = f"[{model}] mock response: {normalized[:200]}"
        output_tokens = rough_token_count(output)
        latency_ms = (time.perf_counter() - start) * 1000.0
        cost = estimate_cost(model, input_tokens, output_tokens)
        return LLMResponse(
            output=output,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
            cost_usd=cost,
        )


class OpenAIClient:
    def __init__(self, api_key: str) -> None:
        from openai import OpenAI

        self._client = OpenAI(api_key=api_key)

    def generate(self, prompt: str, model: str) -> LLMResponse:
        start = time.perf_counter()
        resp = self._client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
        )
        latency_ms = (time.perf_counter() - start) * 1000.0
        output = (resp.choices[0].message.content or "").strip()
        usage = resp.usage
        input_tokens = usage.prompt_tokens if usage else rough_token_count(prompt)
        output_tokens = usage.completion_tokens if usage else rough_token_count(output)
        return LLMResponse(
            output=output,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
            cost_usd=estimate_cost(model, input_tokens, output_tokens),
        )


class AnthropicClient:
    def __init__(self, api_key: str) -> None:
        from anthropic import Anthropic

        self._client = Anthropic(api_key=api_key)

    def generate(self, prompt: str, model: str) -> LLMResponse:
        start = time.perf_counter()
        resp = self._client.messages.create(
            model=model,
            max_tokens=512,
            messages=[{"role": "user", "content": prompt}],
        )
        latency_ms = (time.perf_counter() - start) * 1000.0
        output = "".join(block.text for block in resp.content if hasattr(block, "text")).strip()
        input_tokens = getattr(resp.usage, "input_tokens", rough_token_count(prompt))
        output_tokens = getattr(resp.usage, "output_tokens", rough_token_count(output))
        return LLMResponse(
            output=output,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
            cost_usd=estimate_cost(model, input_tokens, output_tokens),
        )


def get_client_for_model(model: str) -> LLMClient:
    if settings.mock_mode or model.startswith("mock"):
        return MockLLMClient()
    if model.startswith("claude"):
        if not settings.anthropic_api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is not configured")
        return AnthropicClient(settings.anthropic_api_key)
    if model.startswith("gpt") or model.startswith("o1") or model.startswith("o3"):
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is not configured")
        return OpenAIClient(settings.openai_api_key)
    # Default to mock for unknown models in dev-safe way.
    return MockLLMClient()
