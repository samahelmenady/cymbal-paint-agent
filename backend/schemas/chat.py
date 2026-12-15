"""Session and chat HTTP schemas."""
from pydantic import BaseModel, Field


class SessionResponse(BaseModel):
    session_id: str
    mode: str
    label: str
    model: str | None = None
    agent_ready: bool = True
    catalog: dict = Field(default_factory=dict)
    reason: str | None = None


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    session_id: str
    text: str
    data: dict = Field(default_factory=dict)
    events: list[dict] = Field(default_factory=list)
    mode: str
