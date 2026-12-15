"""FastAPI application factory."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.routes import router
from backend.core.config import Settings, settings
from backend.core.sessions import SessionRegistry
from backend.services.agent_service import AgentService


def sanitize_error_message(message: str, app_settings: Settings) -> str:
    cleaned = message or "Assistant is temporarily unavailable. Please retry."
    if app_settings.google_api_key and app_settings.google_api_key in cleaned:
        cleaned = cleaned.replace(app_settings.google_api_key, "[REDACTED]")
    return cleaned


def create_app(
    *,
    mode: str | None = None,
    app_settings: Settings | None = None,
    sessions=None,
    agent_service=None,
    catalog_adapter=None,
    local_adk_client=None,
    agent_engine_client=None,
):
    selected_settings = app_settings or settings
    selected_mode = mode or selected_settings.mode
    registry = sessions or SessionRegistry()
    service = agent_service or AgentService(
        selected_mode,
        registry,
        app_settings=selected_settings,
        catalog_adapter=catalog_adapter,
        local_adk_client=local_adk_client,
        agent_engine_client=agent_engine_client,
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.agent_ready = False
        app.state.agent_error = None
        try:
            await service.initialize()
            app.state.agent_ready = True
        except Exception as exc:
            app.state.agent_error = sanitize_error_message(str(exc), selected_settings)
            app.state.logger.warning(
                "Agent mode '%s' is not ready: %s", selected_mode, app.state.agent_error
            )
        yield

    app = FastAPI(title="Cymbal Paint Studio API", version="2.0.0", lifespan=lifespan)
    app.state.settings = selected_settings
    app.state.mode = selected_mode
    app.state.sessions = registry
    app.state.agent_service = service
    app.state.logger = logging.getLogger("cymbal.api")
    app.state.max_message_chars = selected_settings.max_message_chars
    app.state.agent_ready = False
    app.state.agent_error = None
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(selected_settings.cors_origins),
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type"],
    )
    app.include_router(router)
    return app


app = create_app()
