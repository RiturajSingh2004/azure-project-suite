from __future__ import annotations

import json
import time
import uuid
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from app.config import Settings, get_settings
from app.core.auth import verify_api_key
from app.schemas import (
    ChatRequest,
    ChatResponse,
    GatewayEvent,
    RouteInfo,
    TokenUsage,
    estimate_cost_usd,
    hash_prompt,
)
from app.services.llm import (
    LLMGatewayService,
    LLMUpstreamError,
    LLMUpstreamTimeout,
    StreamState,
)
from app.services.ratelimit import TokenBucketRateLimiter
from app.services.safety import ContentSafetyService
from app.services.telemetry import EventEmitter

router = APIRouter(prefix="/v1", tags=["chat"], dependencies=[Depends(verify_api_key)])


@router.get("/routes", response_model=list[RouteInfo])
async def list_routes(settings: Settings = Depends(get_settings)) -> list[RouteInfo]:
    return [
        RouteInfo(
            route="fast",
            provider=settings.llm_provider,
            model=settings.model_for_route("fast"),
        ),
        RouteInfo(
            route="strong",
            provider=settings.llm_provider,
            model=settings.model_for_route("strong"),
        ),
    ]


@router.post("/chat", response_model=ChatResponse)
async def chat(
    body: ChatRequest,
    request: Request,
    settings: Settings = Depends(get_settings),
) -> ChatResponse:
    request_id = f"req_{uuid.uuid4().hex[:16]}"
    start = time.perf_counter()
    prompt_hash = hash_prompt(body.prompt)
    emitter: EventEmitter = request.app.state.event_emitter
    limiter: TokenBucketRateLimiter = request.app.state.rate_limiter
    safety: ContentSafetyService = request.app.state.safety_service
    llm: LLMGatewayService = request.app.state.llm_service

    if len(body.prompt) > settings.max_prompt_chars:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Prompt exceeds max length of {settings.max_prompt_chars} characters",
        )

    if not await limiter.allow():
        emitter.emit(
            GatewayEvent(
                request_id=request_id,
                route=body.route,
                provider=settings.llm_provider,
                model=settings.model_for_route(body.route),
                stream=False,
                prompt_chars=len(body.prompt),
                prompt_sha256=prompt_hash,
                latency_ms=int((time.perf_counter() - start) * 1000),
                safety_verdict="skipped",
                outcome="rate_limited",
                http_status=status.HTTP_429_TOO_MANY_REQUESTS,
                error_code="rate_limit_exceeded",
                dataset_tag=body.dataset_tag,
            )
        )
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded",
        )

    safety_res = await safety.check_prompt(body.prompt)
    if safety_res.verdict == "block":
        emitter.emit(
            GatewayEvent(
                request_id=request_id,
                route=body.route,
                provider=settings.llm_provider,
                model=settings.model_for_route(body.route),
                stream=False,
                prompt_chars=len(body.prompt),
                prompt_sha256=prompt_hash,
                latency_ms=int((time.perf_counter() - start) * 1000),
                safety_verdict="block",
                outcome="blocked",
                http_status=status.HTTP_400_BAD_REQUEST,
                error_code=safety_res.reason or "content_safety_blocked",
                dataset_tag=body.dataset_tag,
            )
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Prompt rejected by content safety policy",
        )

    try:
        result = await llm.complete(
            prompt=body.prompt,
            system_prompt=body.system_prompt,
            route=body.route,
            max_output_tokens=body.max_output_tokens,
            temperature=body.temperature,
        )
    except LLMUpstreamTimeout as exc:
        emitter.emit(
            GatewayEvent(
                request_id=request_id,
                route=body.route,
                provider=settings.llm_provider,
                model=settings.model_for_route(body.route),
                stream=False,
                prompt_chars=len(body.prompt),
                prompt_sha256=prompt_hash,
                latency_ms=int((time.perf_counter() - start) * 1000),
                safety_verdict=safety_res.verdict,
                outcome="timeout",
                http_status=status.HTTP_504_GATEWAY_TIMEOUT,
                error_code="upstream_timeout",
                dataset_tag=body.dataset_tag,
            )
        )
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Upstream model provider timed out",
        ) from exc
    except LLMUpstreamError as exc:
        emitter.emit(
            GatewayEvent(
                request_id=request_id,
                route=body.route,
                provider=settings.llm_provider,
                model=settings.model_for_route(body.route),
                stream=False,
                prompt_chars=len(body.prompt),
                prompt_sha256=prompt_hash,
                latency_ms=int((time.perf_counter() - start) * 1000),
                safety_verdict=safety_res.verdict,
                outcome="upstream_error",
                http_status=status.HTTP_502_BAD_GATEWAY,
                error_code="upstream_error",
                dataset_tag=body.dataset_tag,
            )
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Upstream model provider failed",
        ) from exc

    cost = estimate_cost_usd(result.model, result.input_tokens, result.output_tokens)
    emitter.emit(
        GatewayEvent(
            request_id=request_id,
            route=result.route,
            provider=result.provider,
            model=result.model,
            fallback_used=result.fallback_used,
            stream=False,
            prompt_chars=len(body.prompt),
            prompt_sha256=prompt_hash,
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens,
            latency_ms=result.latency_ms,
            cost_estimate_usd=cost,
            safety_verdict=safety_res.verdict,
            outcome="ok",
            http_status=status.HTTP_200_OK,
            dataset_tag=body.dataset_tag,
        )
    )

    return ChatResponse(
        request_id=request_id,
        text=result.text,
        route=result.route,
        provider=result.provider,
        model=result.model,
        fallback_used=result.fallback_used,
        usage=TokenUsage(input_tokens=result.input_tokens, output_tokens=result.output_tokens),
        latency_ms=result.latency_ms,
        cost_estimate_usd=cost,
        safety_verdict=safety_res.verdict,
    )


@router.post("/chat/stream")
async def chat_stream(
    body: ChatRequest,
    request: Request,
    settings: Settings = Depends(get_settings),
) -> StreamingResponse:
    request_id = f"req_{uuid.uuid4().hex[:16]}"
    start = time.perf_counter()
    prompt_hash = hash_prompt(body.prompt)
    emitter: EventEmitter = request.app.state.event_emitter
    limiter: TokenBucketRateLimiter = request.app.state.rate_limiter
    safety: ContentSafetyService = request.app.state.safety_service
    llm: LLMGatewayService = request.app.state.llm_service

    if len(body.prompt) > settings.max_prompt_chars:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Prompt exceeds max length of {settings.max_prompt_chars} characters",
        )

    if not await limiter.allow():
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded",
        )

    safety_res = await safety.check_prompt(body.prompt)
    if safety_res.verdict == "block":
        emitter.emit(
            GatewayEvent(
                request_id=request_id,
                route=body.route,
                provider=settings.llm_provider,
                model=settings.model_for_route(body.route),
                stream=True,
                prompt_chars=len(body.prompt),
                prompt_sha256=prompt_hash,
                latency_ms=int((time.perf_counter() - start) * 1000),
                safety_verdict="block",
                outcome="blocked",
                http_status=status.HTTP_400_BAD_REQUEST,
                error_code=safety_res.reason or "content_safety_blocked",
                dataset_tag=body.dataset_tag,
            )
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Prompt rejected by content safety policy",
        )

    state = StreamState(
        route=body.route,
        provider=settings.llm_provider,
        model=settings.model_for_route(body.route),
    )

    async def sse_generator() -> AsyncIterator[str]:
        outcome: str = "ok"
        http_status = status.HTTP_200_OK
        error_code: str | None = None
        try:
            async for delta in llm.stream_complete(
                prompt=body.prompt,
                system_prompt=body.system_prompt,
                route=body.route,
                max_output_tokens=body.max_output_tokens,
                temperature=body.temperature,
                state=state,
            ):
                yield f"event: delta\ndata: {json.dumps({'delta': delta})}\n\n"
            cost = estimate_cost_usd(state.model, state.input_tokens, state.output_tokens)
            done_payload = {
                "request_id": request_id,
                "model": state.model,
                "input_tokens": state.input_tokens,
                "output_tokens": state.output_tokens,
                "latency_ms": state.latency_ms,
                "ttft_ms": state.ttft_ms,
                "tpot_ms": state.tpot_ms,
                "cost_estimate_usd": cost,
            }
            yield f"event: done\ndata: {json.dumps(done_payload)}\n\n"
        except LLMUpstreamTimeout:
            outcome = "timeout"
            http_status = status.HTTP_504_GATEWAY_TIMEOUT
            error_code = "upstream_timeout"
            yield f"event: error\ndata: {json.dumps({'error': 'upstream_timeout'})}\n\n"
        except LLMUpstreamError:
            outcome = "upstream_error"
            http_status = status.HTTP_502_BAD_GATEWAY
            error_code = "upstream_error"
            yield f"event: error\ndata: {json.dumps({'error': 'upstream_error'})}\n\n"
        finally:
            cost = estimate_cost_usd(state.model, state.input_tokens, state.output_tokens)
            emitter.emit(
                GatewayEvent(
                    request_id=request_id,
                    route=state.route,
                    provider=state.provider,
                    model=state.model,
                    fallback_used=state.fallback_used,
                    stream=True,
                    prompt_chars=len(body.prompt),
                    prompt_sha256=prompt_hash,
                    input_tokens=state.input_tokens,
                    output_tokens=state.output_tokens,
                    latency_ms=state.latency_ms or int((time.perf_counter() - start) * 1000),
                    ttft_ms=state.ttft_ms,
                    tpot_ms=state.tpot_ms,
                    cost_estimate_usd=cost,
                    safety_verdict=safety_res.verdict,
                    outcome=outcome,  # type: ignore[arg-type]
                    http_status=http_status,
                    error_code=error_code,
                    dataset_tag=body.dataset_tag,
                )
            )

    return StreamingResponse(sse_generator(), media_type="text/event-stream")
