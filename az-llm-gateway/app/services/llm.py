from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Literal

from openai import APITimeoutError, AsyncOpenAI, OpenAIError

from app.config import Settings

logger = logging.getLogger("az_llm_gateway.llm")


class LLMUpstreamTimeout(Exception):
    """Raised when the upstream LLM provider times out."""


class LLMUpstreamError(Exception):
    """Raised when the upstream LLM provider returns an error."""


@dataclass(frozen=True)
class CompletionResult:
    text: str
    route: Literal["fast", "strong"]
    provider: Literal["github_models", "foundry", "mock"]
    model: str
    fallback_used: bool
    input_tokens: int
    output_tokens: int
    latency_ms: int


@dataclass
class StreamState:
    route: Literal["fast", "strong"]
    provider: Literal["github_models", "foundry", "mock"]
    model: str
    fallback_used: bool = False
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0
    ttft_ms: int | None = None
    tpot_ms: float | None = None
    chunks_emitted: int = 0


def _approx_tokens(text: str) -> int:
    return max(1, len(text.split()))


class LLMGatewayService:
    """Unified OpenAI-compatible client for Mock, GitHub Models, and Microsoft Foundry."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client = self._build_client(settings)

    @staticmethod
    def _build_client(settings: Settings) -> AsyncOpenAI | None:
        if settings.llm_provider == "mock":
            return None
        if settings.llm_provider == "github_models":
            if not settings.github_models_token:
                raise RuntimeError(
                    "GITHUB_MODELS_TOKEN is required when LLM_PROVIDER=github_models"
                )
            return AsyncOpenAI(
                api_key=settings.github_models_token,
                base_url=settings.github_models_base_url,
                timeout=settings.upstream_timeout_seconds,
            )
        if settings.llm_provider == "foundry":
            if not settings.foundry_endpoint or not settings.foundry_api_key:
                raise RuntimeError(
                    "FOUNDRY_ENDPOINT and FOUNDRY_API_KEY are required when LLM_PROVIDER=foundry"
                )
            return AsyncOpenAI(
                api_key=settings.foundry_api_key,
                base_url=settings.foundry_endpoint,
                timeout=settings.upstream_timeout_seconds,
            )
        raise ValueError(f"Unsupported LLM_PROVIDER: {settings.llm_provider}")

    def is_ready(self) -> tuple[bool, str]:
        if self._settings.llm_provider == "mock":
            return True, "mock_ready"
        return (self._client is not None), f"{self._settings.llm_provider}_configured"

    @staticmethod
    def _build_messages(prompt: str, system_prompt: str | None) -> list[dict[str, str]]:
        messages: list[dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        return messages

    async def complete(
        self,
        *,
        prompt: str,
        system_prompt: str | None,
        route: Literal["fast", "strong"],
        max_output_tokens: int,
        temperature: float,
    ) -> CompletionResult:
        capped_tokens = min(max_output_tokens, self._settings.max_output_tokens_cap)
        start = time.perf_counter()

        try:
            text, in_tok, out_tok, model = await self._call_single(
                prompt=prompt,
                system_prompt=system_prompt,
                route=route,
                max_output_tokens=capped_tokens,
                temperature=temperature,
            )
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            return CompletionResult(
                text=text,
                route=route,
                provider=self._settings.llm_provider,
                model=model,
                fallback_used=False,
                input_tokens=in_tok,
                output_tokens=out_tok,
                latency_ms=elapsed_ms,
            )
        except (LLMUpstreamTimeout, LLMUpstreamError) as primary_err:
            if not self._settings.enable_fallback:
                raise
            alt_route = self._settings.fallback_route(route)
            logger.warning(
                "Primary route %s failed (%s); falling back to %s",
                route,
                primary_err,
                alt_route,
            )
            text, in_tok, out_tok, model = await self._call_single(
                prompt=prompt,
                system_prompt=system_prompt,
                route=alt_route,
                max_output_tokens=capped_tokens,
                temperature=temperature,
            )
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            return CompletionResult(
                text=text,
                route=alt_route,
                provider=self._settings.llm_provider,
                model=model,
                fallback_used=True,
                input_tokens=in_tok,
                output_tokens=out_tok,
                latency_ms=elapsed_ms,
            )

    async def _call_single(
        self,
        *,
        prompt: str,
        system_prompt: str | None,
        route: Literal["fast", "strong"],
        max_output_tokens: int,
        temperature: float,
    ) -> tuple[str, int, int, str]:
        model = self._settings.model_for_route(route)
        if self._settings.llm_provider == "mock":
            await asyncio.sleep(0.01)
            reply = f"[{model}] Echo ({route}): {prompt[:160]}"
            return reply, _approx_tokens(prompt), _approx_tokens(reply), model

        assert self._client is not None
        try:
            resp = await self._client.chat.completions.create(
                model=model,
                messages=self._build_messages(prompt, system_prompt),  # type: ignore[arg-type]
                max_tokens=max_output_tokens,
                temperature=temperature,
            )
        except APITimeoutError as exc:
            raise LLMUpstreamTimeout("Upstream provider timed out") from exc
        except OpenAIError as exc:
            raise LLMUpstreamError(f"Upstream provider error: {exc.__class__.__name__}") from exc

        if not hasattr(resp, "choices"):
            raise LLMUpstreamError(
                f"Upstream provider returned unexpected payload type: {type(resp).__name__}"
            )

        text = (resp.choices[0].message.content or "") if resp.choices else ""
        usage = resp.usage
        in_tok = (
            usage.prompt_tokens
            if usage and usage.prompt_tokens is not None
            else _approx_tokens(prompt)
        )
        out_tok = (
            usage.completion_tokens
            if usage and usage.completion_tokens is not None
            else _approx_tokens(text)
        )
        return text, in_tok, out_tok, model

    async def stream_complete(
        self,
        *,
        prompt: str,
        system_prompt: str | None,
        route: Literal["fast", "strong"],
        max_output_tokens: int,
        temperature: float,
        state: StreamState,
    ) -> AsyncIterator[str]:
        """Yield text deltas while populating `state` with TTFT, TPOT, and token usage."""
        capped_tokens = min(max_output_tokens, self._settings.max_output_tokens_cap)
        model = self._settings.model_for_route(route)
        state.route = route
        state.provider = self._settings.llm_provider
        state.model = model

        start = time.perf_counter()
        first_token_time: float | None = None
        collected_parts: list[str] = []

        if self._settings.llm_provider == "mock":
            words = f"[{model}] Streaming ({route}) response for: {prompt[:120]}".split(" ")
            for idx, word in enumerate(words):
                await asyncio.sleep(0.005)
                piece = word if idx == 0 else f" {word}"
                if first_token_time is None:
                    first_token_time = time.perf_counter()
                    state.ttft_ms = int((first_token_time - start) * 1000)
                collected_parts.append(piece)
                state.chunks_emitted += 1
                yield piece
            end = time.perf_counter()
            full_text = "".join(collected_parts)
            state.input_tokens = _approx_tokens(prompt)
            state.output_tokens = _approx_tokens(full_text)
            state.latency_ms = int((end - start) * 1000)
            if first_token_time is not None and state.output_tokens > 1:
                gen_ms = max(0.0, (end - first_token_time) * 1000.0)
                state.tpot_ms = round(gen_ms / (state.output_tokens - 1), 3)
            return

        assert self._client is not None
        try:
            stream = await self._client.chat.completions.create(
                model=model,
                messages=self._build_messages(prompt, system_prompt),  # type: ignore[arg-type]
                max_tokens=capped_tokens,
                temperature=temperature,
                stream=True,
                stream_options={"include_usage": True},
            )
            async for chunk in stream:
                if chunk.usage is not None:
                    state.input_tokens = chunk.usage.prompt_tokens or state.input_tokens
                    state.output_tokens = chunk.usage.completion_tokens or state.output_tokens
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta.content
                if delta:
                    if first_token_time is None:
                        first_token_time = time.perf_counter()
                        state.ttft_ms = int((first_token_time - start) * 1000)
                    collected_parts.append(delta)
                    state.chunks_emitted += 1
                    yield delta
        except APITimeoutError as exc:
            raise LLMUpstreamTimeout("Upstream stream timed out") from exc
        except OpenAIError as exc:
            raise LLMUpstreamError(f"Upstream stream error: {exc.__class__.__name__}") from exc
        finally:
            end = time.perf_counter()
            state.latency_ms = int((end - start) * 1000)
            full_text = "".join(collected_parts)
            if state.input_tokens == 0:
                state.input_tokens = _approx_tokens(prompt)
            if state.output_tokens == 0 and full_text:
                state.output_tokens = _approx_tokens(full_text)
            if first_token_time is not None and state.output_tokens > 1:
                gen_ms = max(0.0, (end - first_token_time) * 1000.0)
                state.tpot_ms = round(gen_ms / (state.output_tokens - 1), 3)
