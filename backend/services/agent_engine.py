"""Optional Google Vertex AI Agent Engine runtime connection."""


class AgentEngineClient:
    def __init__(
        self,
        *,
        project: str = "",
        location: str = "us-central1",
        bucket: str = "",
        agent_resource_name: str = "",
        agent=None,
    ):
        self.project = project
        self.location = location
        self.bucket = bucket
        self.agent_resource_name = agent_resource_name
        self.agent = agent

    def initialize(self):
        if self.agent is not None:
            return
        import vertexai
        from vertexai import agent_engines

        if not self.agent_resource_name:
            raise RuntimeError("AGENT_RESOURCE_NAME is required for agent_engine mode")
        if not self.project:
            raise RuntimeError("GOOGLE_CLOUD_PROJECT is required for agent_engine mode")
        vertexai.init(
            project=self.project,
            location=self.location,
            staging_bucket=self.bucket or None,
        )
        self.agent = agent_engines.get(self.agent_resource_name)

    async def respond(self, session, message: str):
        if self.agent is None:
            raise RuntimeError("Agent Engine is not initialized")
        if not session.adk_session_id:
            created = await self.agent.async_create_session(user_id=session.user_id)
            session.adk_session_id = created["id"]
        events = self.agent.async_stream_query(
            user_id=session.user_id, session_id=session.adk_session_id, message=message
        )
        chunks, trace = [], []
        async for event in events:
            text = _event_text(event)
            if text:
                chunks.append(text)
            trace.extend(_event_progress(event))
        response = "".join(chunks).strip()
        if not response:
            raise RuntimeError("Agent Engine returned an empty response. Please retry.")
        session.messages.extend(
            ({"role": "user", "content": message}, {"role": "assistant", "content": response})
        )
        return {
            "text": response,
            "data": {},
            "events": trace or [{"type": "complete", "label": "Response ready"}],
        }


def _event_text(event):
    if not isinstance(event, dict):
        return ""
    content = event.get("content")
    if isinstance(content, dict):
        return "".join(
            part.get("text", "")
            for part in content.get("parts", [])
            if isinstance(part, dict) and isinstance(part.get("text"), str)
        )
    text = event.get("text")
    return text if isinstance(text, str) else ""


def _event_progress(event):
    if not isinstance(event, dict):
        return []
    author = event.get("author")
    return [{"type": "agent", "label": author}] if isinstance(author, str) and author else []
