"""Central settings. Model availability must be checked in the target project."""
import os
from dotenv import load_dotenv

load_dotenv()
MODEL = os.getenv("MODEL", "gemini-2.5-flash").strip()
if not MODEL:
    raise ValueError("MODEL must not be blank")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "").strip()
LOCAL_CATALOG_PATH = os.getenv("LOCAL_CATALOG_PATH", "").strip()
PROJECT = os.getenv("GOOGLE_CLOUD_PROJECT", "")
LOCATION = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
BUCKET = os.getenv("RESOURCES_BUCKET", "")
SEARCH_ENGINE_ID = os.getenv("SEARCH_ENGINE_ID", "")
AGENT_RESOURCE_NAME = os.getenv("AGENT_RESOURCE_NAME", "")


def require_gemini_api_settings():
    api_key = os.getenv("GOOGLE_API_KEY", "").strip()
    if not api_key:
        raise ValueError("GOOGLE_API_KEY is required for gemini_api mode")
    return api_key


def require_cloud_settings():
    if not PROJECT or not SEARCH_ENGINE_ID:
        raise ValueError("GOOGLE_CLOUD_PROJECT and SEARCH_ENGINE_ID are required")
