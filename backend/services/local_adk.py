"""Local runner for Google ADK multi-agent orchestration (Gemini API or Vertex AI)."""
from copy import deepcopy
import logging
from typing import Any
from uuid import uuid4

from google.genai import types

from paint_agent.retrieval.contracts import ProductRecord
from paint_agent.memory import APP_STATE_KEYS, validate_session_state

logger = logging.getLogger("cymbal.adk")


class LocalAdkClient:
    """Manage a local Google ADK Runner with bidirectional validated session state sync."""

    def __init__(
        self,
        *,
        runtime_kind: str = "gemini_api",
        model: str = "gemini-2.5-flash",
        api_key: str = "",
        catalog=None,
        google_cloud_project: str = "",
        search_engine_id: str = "",
        root_agent=None,
        runner=None,
        session_service=None,
    ):
        self.runtime_kind = runtime_kind
        self.model = model
        self._api_key = api_key
        self.catalog = catalog
        self.google_cloud_project = google_cloud_project
        self.search_engine_id = search_engine_id
        self._injected_agent = root_agent
        self.runner = runner
        self.session_service = session_service
        self.app_name = (
            "cymbal_paint_gemini_api" if runtime_kind == "gemini_api" else "cymbal_paint_local"
        )

    def initialize(self):
        if self.runner is not None and self.session_service is not None:
            return
        from google.adk.runners import Runner
        from google.adk.sessions import InMemorySessionService

        agent = self._injected_agent
        if agent is None:
            if self.runtime_kind == "gemini_api":
                if not self._api_key:
                    raise RuntimeError(
                        "GOOGLE_API_KEY is required for gemini_api mode. "
                        "Set it in .env or the backend environment."
                    )
                from paint_agent.agents.local_runtime import build_gemini_api_root_agent
                from paint_agent.retrieval.local_catalog import LocalCatalogAdapter

                catalog = self.catalog or LocalCatalogAdapter()
                agent = build_gemini_api_root_agent(
                    api_key=self._api_key,
                    model=self.model,
                    catalog=catalog,
                )
            elif self.runtime_kind == "local_adk":
                if not self.google_cloud_project or not self.search_engine_id:
                    raise RuntimeError(
                        "GOOGLE_CLOUD_PROJECT and SEARCH_ENGINE_ID are required for local_adk "
                        "(Vertex AI) mode. Use PAINT_APP_MODE=gemini_api for GOOGLE_API_KEY mode."
                    )
                from paint_agent.agents.local_runtime import verify_model_compatibility
                from paint_agent.agent import root_agent as vertex_root_agent

                verify_model_compatibility(self.model)
                agent = vertex_root_agent
            else:
                raise RuntimeError(f"Unsupported ADK runtime_kind: {self.runtime_kind}")

        self.session_service = self.session_service or InMemorySessionService()
        self.runner = Runner(
            agent=agent,
            app_name=self.app_name,
            session_service=self.session_service,
        )

    async def _ensure_adk_session(self, session):
        adk_session = (
            await self.session_service.get_session(
                app_name=self.app_name,
                user_id=session.user_id,
                session_id=session.adk_session_id,
            )
            if session.adk_session_id
            else None
        )
        if adk_session is None:
            initial_state = _extract_app_state(session.state)
            adk_session = await self.session_service.create_session(
                app_name=self.app_name,
                user_id=session.user_id,
                state=initial_state,
            )
            session.adk_session_id = adk_session.id
        return adk_session

    async def sync_state_to_adk(self, session, delta: dict[str, Any]) -> None:
        if not delta or self.session_service is None or not session.adk_session_id:
            return
        from google.adk.events import Event, EventActions

        adk_session = await self._ensure_adk_session(session)
        safe_delta = {k: deepcopy(v) for k, v in delta.items() if k in APP_STATE_KEYS}
        if not safe_delta:
            return
        event = Event(
            invocation_id=f"ui-{uuid4().hex}",
            author="ui",
            actions=EventActions(state_delta=safe_delta),
        )
        await self.session_service.append_event(session=adk_session, event=event)

    async def delete_session(self, session) -> None:
        if self.session_service is None or not session.adk_session_id:
            return
        try:
            await self.session_service.delete_session(
                app_name=self.app_name,
                user_id=session.user_id,
                session_id=session.adk_session_id,
            )
        except Exception:
            logger.debug("Ignoring ADK session cleanup error", exc_info=True)

    async def respond(self, session, message: str) -> dict[str, Any]:
        if self.runner is None or self.session_service is None:
            raise RuntimeError(
                "GOOGLE_API_KEY is required for gemini_api mode. "
                "Set it in .env or the backend environment."
                if self.runtime_kind == "gemini_api"
                else "Local ADK agent is not initialized."
            )
        adk_session = await self._ensure_adk_session(session)
        current_app_state = _extract_app_state(session.state)
        delta = {
            key: value
            for key, value in current_app_state.items()
            if adk_session.state.get(key) != value
        }
        chunks: list[str] = []
        progress: list[dict[str, str]] = []
        discovered_products: list[dict[str, Any]] = []
        seen_product_ids: set[str] = set()

        async for event in self.runner.run_async(
            user_id=session.user_id,
            session_id=session.adk_session_id,
            new_message=types.Content(role="user", parts=[types.Part(text=message)]),
            state_delta=delta or None,
        ):
            if getattr(event, "author", None):
                entry = {"type": "agent", "label": event.author}
                if not progress or progress[-1] != entry:
                    progress.append(entry)
            _collect_tool_events(event, progress, discovered_products, seen_product_ids)
            is_final = event.is_final_response() if hasattr(event, "is_final_response") else False
            content = getattr(event, "content", None)
            if is_final and content and getattr(content, "parts", None):
                chunks.extend(
                    part.text for part in content.parts if getattr(part, "text", None)
                )

        await self._sync_state_from_adk(session)
        response = "\n".join(chunks).strip()
        if not response:
            raise RuntimeError("The model returned an empty response. Please retry.")
        session.messages.extend(
            ({"role": "user", "content": message}, {"role": "assistant", "content": response})
        )
        data: dict[str, Any] = {}
        if discovered_products:
            data["products"] = discovered_products
        return {
            "text": response,
            "data": data,
            "events": progress + [{"type": "complete", "label": "Response ready"}],
        }

    async def _sync_state_from_adk(self, session) -> None:
        updated = await self.session_service.get_session(
            app_name=self.app_name,
            user_id=session.user_id,
            session_id=session.adk_session_id,
        )
        if updated is None:
            return
        candidate = _extract_app_state(updated.state)
        try:
            validate_session_state(candidate)
        except ValueError as exc:
            logger.warning("Skipping invalid ADK session state sync: %s", exc)
            return
        for key in APP_STATE_KEYS:
            if key in candidate:
                session.state[key] = candidate[key]


def _extract_app_state(state: dict[str, Any]) -> dict[str, Any]:
    return {key: deepcopy(state[key]) for key in APP_STATE_KEYS if key in state}


def _collect_tool_events(event, progress, discovered_products, seen_product_ids):
    calls = event.get_function_calls() if hasattr(event, "get_function_calls") else ()
    for call in calls or ():
        name = getattr(call, "name", None)
        if name:
            progress.append({"type": "tool", "label": name})
    responses = event.get_function_responses() if hasattr(event, "get_function_responses") else ()
    for resp in responses or ():
        if getattr(resp, "name", None) != "search_catalog":
            continue
        payload = getattr(resp, "response", None)
        if not isinstance(payload, dict) or payload.get("status") != "ok":
            continue
        for raw in payload.get("products", []):
            try:
                record = ProductRecord.from_mapping(
                    raw, synthetic=bool(raw.get("synthetic", False))
                )
            except (ValueError, TypeError, AttributeError):
                continue
            if record.product_id not in seen_product_ids:
                seen_product_ids.add(record.product_id)
                discovered_products.append(record.to_dict())
