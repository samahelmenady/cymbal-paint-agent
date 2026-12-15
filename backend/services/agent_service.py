"""Backend adapter orchestrating Gemini API, Vertex AI, Agent Engine, and offline demo modes."""
import asyncio
from typing import Any

from backend.core.config import Settings, settings as default_settings
from paint_agent.tools.planning import estimate_rooms
from paint_agent.retrieval import LocalCatalogAdapter, OfflineCatalogAdapter, ProductRecord
from .agent_engine import AgentEngineClient
from .local_adk import LocalAdkClient

MODE_LABELS = {
    "gemini_api": "Gemini API · Multi-agent AI",
    "local_adk": "Local ADK · Vertex AI",
    "agent_engine": "Vertex AI Agent Engine",
    "offline": "Synthetic offline demo",
}


class AgentService:
    def __init__(
        self,
        mode: str,
        sessions,
        *,
        app_settings: Settings | None = None,
        catalog_adapter=None,
        local_adk_client: LocalAdkClient | None = None,
        agent_engine_client: AgentEngineClient | None = None,
    ):
        self.settings = app_settings or default_settings
        self.mode = mode
        self.sessions = sessions
        self.model = self.settings.model if mode != "offline" else None
        self.ready = False
        self.status_reason: str | None = None
        self.catalog = catalog_adapter or self._build_catalog_adapter()
        self._agent_engine = agent_engine_client
        self._local_adk = local_adk_client

        if mode == "agent_engine" and self._agent_engine is None:
            self._agent_engine = AgentEngineClient(
                project=self.settings.google_cloud_project,
                location=self.settings.google_cloud_location,
                bucket=self.settings.resources_bucket,
                agent_resource_name=self.settings.agent_resource_name,
            )
        if mode in {"gemini_api", "local_adk"} and self._local_adk is None:
            self._local_adk = LocalAdkClient(
                runtime_kind=mode,
                model=self.settings.model,
                api_key=self.settings.google_api_key,
                catalog=self.catalog,
                google_cloud_project=self.settings.google_cloud_project,
                search_engine_id=self.settings.search_engine_id,
            )

    def _build_catalog_adapter(self):
        if self.mode == "offline":
            return OfflineCatalogAdapter()
        path = self.settings.local_catalog_path or None
        source_label = None
        if self.mode in {"local_adk", "agent_engine"} and not path:
            source_label = (
                "Synthetic local catalog fallback for structured UI tools "
                "(live search runs through configured Vertex AI)"
            )
        return LocalCatalogAdapter(path, source_label=source_label)

    @property
    def mode_label(self) -> str:
        return MODE_LABELS.get(self.mode, self.mode)

    @property
    def key_configured(self) -> bool:
        if self.mode == "gemini_api":
            return bool(self.settings.google_api_key)
        if self.mode == "local_adk":
            return bool(self.settings.google_cloud_project and self.settings.search_engine_id)
        if self.mode == "agent_engine":
            return bool(self.settings.google_cloud_project and self.settings.agent_resource_name)
        return True

    def catalog_info(self) -> dict[str, Any]:
        if hasattr(self.catalog, "metadata"):
            return self.catalog.metadata()
        records = getattr(self.catalog, "catalog", ())
        return {
            "catalog_type": "synthetic_training_fixture",
            "catalog_version": "1.0.0",
            "catalog_name": "synthetic_catalog.json",
            "synthetic": True,
            "product_count": len(records),
            "source_label": "Synthetic offline fixture (testing/demo only)",
        }

    async def initialize(self):
        try:
            if self.mode == "offline":
                self.ready = True
                self.status_reason = None
                return
            if self._agent_engine:
                await asyncio.to_thread(self._agent_engine.initialize)
            elif self._local_adk:
                await asyncio.to_thread(self._local_adk.initialize)
            else:
                raise RuntimeError("Unknown agent runtime mode")
            self.ready = True
            self.status_reason = None
        except Exception as exc:
            self.ready = False
            self.status_reason = str(exc) or "Agent initialization failed"
            raise

    def search_products(self, query: str = "", *, limit: int = 20) -> dict[str, Any]:
        cleaned = (query or "").strip()
        if not cleaned or cleaned.casefold() in {"*", "all", "all products"}:
            if hasattr(self.catalog, "list_all"):
                result = self.catalog.list_all(limit=limit)
            else:
                result = self.catalog.search("Sample", limit=limit)
        else:
            result = self.catalog.search(cleaned, limit=limit)
        info = self.catalog_info()
        return {
            "status": result.status,
            "products": [record.to_dict() for record in result.records],
            "message": result.message,
            "errors": list(result.errors),
            "synthetic": bool(info.get("synthetic", False)),
            "catalog": info,
        }

    def resolve_product(self, product_id: str, fallback_record: dict | None = None) -> ProductRecord | None:
        if hasattr(self.catalog, "get_by_id"):
            found = self.catalog.get_by_id(product_id)
            if found is not None:
                return found
        result = self.catalog.search(product_id, limit=50)
        for record in result.records:
            if record.product_id == product_id:
                return record
        if isinstance(fallback_record, dict):
            candidate = ProductRecord.from_mapping(
                fallback_record, synthetic=bool(fallback_record.get("synthetic", False))
            )
            if candidate.product_id == product_id:
                return candidate
        return None

    async def sync_state(self, session, delta: dict[str, Any]) -> None:
        if self._local_adk and self.ready:
            await self._local_adk.sync_state_to_adk(session, delta)

    async def delete_session(self, session) -> None:
        if self._local_adk:
            await self._local_adk.delete_session(session)

    async def respond(self, session, message: str) -> dict[str, Any]:
        if self.mode == "offline":
            result = await asyncio.to_thread(self._offline_response, session, message)
        elif self._agent_engine:
            if not self.ready:
                raise RuntimeError(self.status_reason or "Agent Engine is not configured")
            result = await self._agent_engine.respond(session, message)
        elif self._local_adk:
            if not self.ready:
                raise RuntimeError(self.status_reason or "Local ADK agent is not configured")
            result = await self._local_adk.respond(session, message)
        else:
            raise RuntimeError("Unknown agent runtime mode")
        result["data"] = {
            **result.get("data", {}),
            "selected_product": session.state.get("SELECTED_PAINT_RECORD"),
            "rooms": list(session.state.get("ROOMS", {}).values()),
            "estimate": current_estimate(session),
        }
        return result

    def _offline_response(self, session, message: str):
        normalized = message.strip()
        route = _intent(normalized)
        data: dict[str, Any] = {}
        lower = normalized.casefold()
        if route == "discover":
            stop_words = {
                "what", "interior", "exterior", "paint", "paints", "do", "you",
                "have", "find", "show", "me", "about", "the", "a", "an", "in",
            }
            terms = [
                word for word in normalized.replace("?", "").split()
                if word.casefold() not in stop_words
            ]
            result = self.catalog.search(" ".join(terms) or "Sample")
            data["retrieval_status"] = result.status
            if result.status == "ok":
                data["products"] = [record.to_dict() for record in result.records]
                answer = (
                    "Offline demo catalog (testing/demo only) — these are synthetic examples, "
                    "not live inventory."
                )
            elif result.status == "empty":
                answer = (
                    "No matching products in the synthetic offline catalog. "
                    "Try 'Sample Matte', 'Sample Gloss', 'white', or 'blue'."
                )
            else:
                answer = "Offline product search is unavailable. Please retry."
        elif route == "plan":
            answer = (
                "Offline demo mode does not interpret free-form measurements. "
                "Select a product and use the room planner panel to save rooms and calculate estimates."
            )
        elif "compare" in lower:
            answer = (
                "Offline demo mode uses deterministic comparison tools. "
                "Use the comparison panel to compare catalog products by total cost."
            )
        elif any(word in lower for word in ("budget", "cost", "price")):
            answer = (
                "Offline demo mode uses deterministic budget tools. "
                "Use the budget panel to check which synthetic catalog options fit your budget."
            )
        else:
            answer = (
                "Offline demo mode (synthetic testing/demo only). Ask about 'Sample Matte', "
                "'Sample Gloss', or a color, or configure PAINT_APP_MODE=gemini_api with GOOGLE_API_KEY "
                "for live multi-agent AI."
            )
        session.messages.extend(
            ({"role": "user", "content": normalized}, {"role": "assistant", "content": answer})
        )
        return {
            "text": answer,
            "data": data,
            "events": [{"type": "complete", "label": "Offline demo response"}],
        }


def current_estimate(session) -> dict[str, Any] | None:
    result = estimate_rooms(type("Context", (), {"state": session.state})())
    return result if result.get("status") == "ok" else None


def _intent(text: str) -> str:
    lower = text.casefold()
    if any(term in lower for term in ("paint", "find", "catalog", "product", "color", "white", "blue", "grey", "gray", "matte", "gloss")):
        return "discover"
    if any(term in lower for term in ("room", "wall", "ceiling", "coat", "plan")):
        return "plan"
    return "clarify"
