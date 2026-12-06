import json
import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from openai import OpenAI, OpenAIError

from app.api.deps import get_openai_client
from app.core.config import settings
from app.schemas.chat import AskRequest, AskResult

logger = logging.getLogger(__name__)
router = APIRouter(tags=["ask"])

# USD per 1M tokens: (input, output). The API doesn't return prices, so add models here.
PRICING_PER_M_TOKENS = {
    "gpt-4o-mini": (0.15, 0.60),
}

RESULT_INSTRUCTIONS = (
    "Reply with a JSON object with exactly these keys: "
    '"answer" (string), '
    '"sources" (array of strings naming where the answer comes from; use [] if you have none, '
    "never invent URLs or citations), "
    '"confidence" (number from 0 to 1: how sure you are the answer is correct).'
)


def parse_result(content: str) -> tuple[str, list[str], float]:
    """Pull answer, sources and confidence out of the model's JSON reply.

    Falls back to the raw text with no sources and confidence 0 if the reply isn't valid JSON.
    """
    try:
        data = json.loads(content)
        answer = str(data["answer"])
        sources = [str(x) for x in data.get("sources") or []]
        confidence = min(1.0, max(0.0, float(data.get("confidence", 0.0))))
    except (ValueError, KeyError, TypeError, AttributeError):
        return content, [], 0.0
    return answer, sources, confidence


@router.post("/ask/result", response_model=AskResult)
def ask_result(body: AskRequest, client: OpenAI = Depends(get_openai_client)):
    """Return the model's reply as JSON with token usage and cost."""
    try:
        response = client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": RESULT_INSTRUCTIONS},
                *(m.model_dump() for m in body.messages),
            ],
            response_format={"type": "json_object"},
        )
    except OpenAIError as exc:
        logger.exception("OpenAI request failed: %s: %s", type(exc).__name__, exc)
        return AskResult(
            answer="Sorry, I couldn't find the answer at the moment.",
            tokens_used=0,
            cost_usd=None,
            sources=[],
            confidence=0.0,
        )

    answer, sources, confidence = parse_result(response.choices[0].message.content or "")
    usage = response.usage
    prices = PRICING_PER_M_TOKENS.get(settings.openai_model)
    cost = (
        round((usage.prompt_tokens * prices[0] + usage.completion_tokens * prices[1]) / 1_000_000, 6)
        if prices
        else None
    )
    return AskResult(
        answer=answer,
        tokens_used=usage.total_tokens,
        cost_usd=cost,
        sources=sources,
        confidence=confidence,
    )


@router.post("/ask/streaming", response_class=StreamingResponse)
def ask(body: AskRequest, client: OpenAI = Depends(get_openai_client)):
    """Stream the model's reply to a conversation as plain text."""
    try:
        stream = client.chat.completions.create(
            model=settings.openai_model,
            messages=[m.model_dump() for m in body.messages],
            stream=True,
        )
    except OpenAIError as exc:
        raise HTTPException(status_code=502, detail=f"OpenAI request failed: {exc}") from exc

    def token_stream():
        for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    return StreamingResponse(token_stream(), media_type="text/plain; charset=utf-8")
