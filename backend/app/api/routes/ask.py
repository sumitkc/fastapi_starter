from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from openai import OpenAI, OpenAIError

from app.api.deps import get_openai_client
from app.core.config import settings
from app.schemas.chat import AskRequest

router = APIRouter(tags=["ask"])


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
