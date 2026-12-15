"""Environment-derived HTTP backend settings."""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

VALID_MODES = ("gemini_api", "local_adk", "agent_engine", "offline")


@dataclass(frozen=True)
class Settings:
    mode: str = os.getenv("PAINT_APP_MODE", "gemini_api").strip().lower()
    cors_origins: tuple[str, ...] = tuple(
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
        if origin.strip()
    )
    api_host: str = os.getenv("API_HOST", "127.0.0.1")
    api_port: int = int(os.getenv("API_PORT", "8000"))
    max_message_chars: int = int(os.getenv("MAX_MESSAGE_CHARS", "4000"))
    pdf_output_dir: Path = Path(os.getenv("PDF_OUTPUT_DIR", str(ROOT / "runtime" / "reports")))
    model: str = os.getenv("MODEL", "gemini-2.5-flash").strip()
    google_api_key: str = os.getenv("GOOGLE_API_KEY", "").strip()
    local_catalog_path: str = os.getenv("LOCAL_CATALOG_PATH", "").strip()
    google_cloud_project: str = os.getenv("GOOGLE_CLOUD_PROJECT", "").strip()
    google_cloud_location: str = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1").strip()
    search_engine_id: str = os.getenv("SEARCH_ENGINE_ID", "").strip()
    resources_bucket: str = os.getenv("RESOURCES_BUCKET", "").strip()
    agent_resource_name: str = os.getenv("AGENT_RESOURCE_NAME", "").strip()

    def __post_init__(self):
        if self.mode not in VALID_MODES:
            raise ValueError(
                "PAINT_APP_MODE must be one of: gemini_api, local_adk, agent_engine, offline"
            )
        if not self.model:
            raise ValueError("MODEL must not be blank")
        if not 1 <= self.api_port <= 65535 or self.max_message_chars < 1:
            raise ValueError("API port or message size setting is invalid")


settings = Settings()
