from typing import Literal

from pydantic import BaseModel, Field


class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class AskRequest(BaseModel):
    messages: list[Message] = Field(min_length=1)


class AskResult(BaseModel):
    answer: str
    tokens_used: int
    # None when the model has no known price in PRICING_PER_M_TOKENS
    cost_usd: float | None
    sources: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0, le=1)  # 0-1
