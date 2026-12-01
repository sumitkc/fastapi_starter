from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from openai import OpenAI, OpenAIError

from app.api.deps import get_openai_client
from app.core.config import settings
from app.schemas.chat import AskRequest, AskResult

router = APIRouter(tags=["ask"])

# USD per 1M tokens: (input, output). The API doesn't return prices, so add models here.
PRICING_PER_M_TOKENS = {
    "gpt-4o-mini": (0.15, 0.60),
}


@router.post("/ask/result", response_model=AskResult)
def ask_result(body: AskRequest, client: OpenAI = Depends(get_openai_client)):
    """Return the model's reply as JSON with token usage and cost."""
    try:
        response = client.chat.completions.create(
            model=settings.openai_model,
            messages=[m.model_dump() for m in body.messages],
        )
    except OpenAIError as exc:
        raise HTTPException(status_code=502, detail=f"OpenAI request failed: {exc}") from exc

    usage = response.usage
    prices = PRICING_PER_M_TOKENS.get(settings.openai_model)
    cost = (
        round((usage.prompt_tokens * prices[0] + usage.completion_tokens * prices[1]) / 1_000_000, 6)
        if prices
        else None
    )
    return AskResult(
        answer=response.choices[0].message.content or "",
        tokens_used=usage.total_tokens,
        cost_usd=cost,
    )


@router.post("/ask")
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
