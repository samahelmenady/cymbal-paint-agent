"""Process-local demo and ADK session registry."""
import asyncio
import uuid
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ChatSession:
    session_id: str
    user_id: str
    messages: list[dict[str, str]] = field(default_factory=list)
    state: dict[str, Any] = field(default_factory=dict)
    adk_session_id: str | None = None


class SessionRegistry:
    """Isolate chat records by unguessable session ID within this process.

    For Agent Engine, ADK session persistence is delegated to the remote service.
    This registry only maps our opaque client ID to its agent session identifiers.
    """

    def __init__(self):
        self._sessions: dict[str, ChatSession] = {}
        self._lock = asyncio.Lock()

    async def create(self, *, user_id: str | None = None) -> ChatSession:
        session_id = str(uuid.uuid4())
        session = ChatSession(session_id=session_id, user_id=user_id or str(uuid.uuid4()))
        async with self._lock:
            self._sessions[session_id] = session
        return session

    async def get(self, session_id: str) -> ChatSession | None:
        async with self._lock:
            return self._sessions.get(session_id)

    async def delete(self, session_id: str) -> bool:
        async with self._lock:
            return self._sessions.pop(session_id, None) is not None
