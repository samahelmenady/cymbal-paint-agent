"""Local Google ADK multi-agent runtime configured for the Gemini Developer API."""
from functools import cached_property

from google.adk.agents import Agent
from google.adk.models.google_llm import Gemini
from google.adk.models.registry import LLMRegistry
from google.adk.tools import AgentTool
from google.genai import Client, types
from pydantic import PrivateAttr

from paint_agent.agent import root_agent as vertex_root_agent
from paint_agent.agents.coverage_calculator import (
    coverage_calculator_agent as vertex_coverage_calculator,
)
from paint_agent.agents.room_planner import room_planner_agent as vertex_room_planner
from paint_agent.agents.search_agent import SEARCH_INSTRUCTIONS
from paint_agent.callback_logging import log_model_response, log_query_to_model
from paint_agent.retrieval.local_catalog import LocalCatalogAdapter
from paint_agent.tools.calculations import estimate_paint_cost, paint_coverage_calculator
from paint_agent.tools.planning import (
    compare_products,
    consult_colors,
    estimate_rooms,
    optimize_budget,
    remove_room,
    route_request,
    save_room,
    what_if_coats,
)
from paint_agent.tools.session_tools import get_paint_details, select_paint, set_session_value


class GeminiApiModel(Gemini):
    """Gemini ADK model explicitly bound to GOOGLE_API_KEY without Vertex AI."""

    _api_key: str = PrivateAttr(default="")

    def __init__(self, model: str, api_key: str):
        cleaned_model = (model or "").strip()
        cleaned_key = (api_key or "").strip()
        if not cleaned_model:
            raise ValueError("MODEL must not be blank")
        if not cleaned_key:
            raise ValueError("GOOGLE_API_KEY is required for gemini_api mode")
        super().__init__(
            model=cleaned_model,
            retry_options=types.HttpRetryOptions(
                attempts=2,
                initial_delay=1.5,
                max_delay=4.0,
                exp_base=2.0,
                jitter=0.2,
                http_status_codes=[500, 502, 503, 504],
            ),
        )
        self._api_key = cleaned_key

    @cached_property
    def api_client(self) -> Client:
        return Client(
            vertexai=False,
            api_key=self._api_key,
            http_options=types.HttpOptions(
                headers=self._tracking_headers,
                retry_options=self.retry_options,
            ),
        )


def verify_model_compatibility(model_name: str) -> str:
    """Confirm the configured model string resolves in the installed ADK registry."""
    cleaned = (model_name or "").strip()
    if not cleaned:
        raise ValueError("MODEL must not be blank")
    LLMRegistry.resolve(cleaned)
    return cleaned


def create_local_catalog_search_tool(catalog: LocalCatalogAdapter):
    """Create an ADK-compatible catalog search tool backed by LocalCatalogAdapter."""

    def search_catalog(query: str, limit: int = 10) -> dict:
        """Search the configured local paint catalog by product name, ID, or color.

        Args:
            query: Search query text, or 'all' to list available catalog products.
            limit: Maximum number of records to return (1-100).

        Returns:
            A structured retrieval result containing validated products and catalog metadata.
        """
        result = catalog.search(query, limit=limit)
        return {
            "status": result.status,
            "products": [record.to_dict() for record in result.records],
            "message": result.message,
            "errors": list(result.errors),
            "catalog": catalog.metadata(),
        }

    return search_catalog


def build_gemini_api_root_agent(*, api_key: str, model: str, catalog: LocalCatalogAdapter) -> Agent:
    """Build the full multi-agent hierarchy using Gemini Developer API and local retrieval."""
    verified_model = verify_model_compatibility(model)

    def make_model() -> GeminiApiModel:
        return GeminiApiModel(model=verified_model, api_key=api_key)

    search_catalog = create_local_catalog_search_tool(catalog)
    local_search_instructions = (
        f"{SEARCH_INSTRUCTIONS.strip()}\n"
        "You have the 'search_catalog' tool connected to the local validated paint catalog. "
        "Pass query='all' when the user asks to browse all available products. "
        "Preserve source_id and clearly label synthetic fixture records whenever synthetic is true."
    )
    local_search_agent = Agent(
        name="search_agent",
        model=make_model(),
        instruction=local_search_instructions,
        tools=[search_catalog],
    )
    coverage_agent = Agent(
        name="coverage_calculator_agent",
        model=make_model(),
        instruction=vertex_coverage_calculator.instruction,
        before_model_callback=log_query_to_model,
        after_model_callback=log_model_response,
        tools=[paint_coverage_calculator, estimate_paint_cost, get_paint_details, set_session_value],
    )
    planner_agent = Agent(
        name="room_planner_agent",
        model=make_model(),
        instruction=vertex_room_planner.instruction,
        sub_agents=[coverage_agent],
        tools=[save_room, remove_room, estimate_rooms, what_if_coats],
    )
    root_instructions = (
        f"{vertex_root_agent.instruction.strip()}\n"
        "When calling compare_products or optimize_budget, pass the sourced records returned "
        "by search_agent directly (source_id/source and coverage_rate/coverage are both accepted), "
        "and reuse records already retrieved in the conversation instead of repeating redundant searches."
    )
    return Agent(
        name="product_selector",
        model=make_model(),
        instruction=root_instructions,
        sub_agents=[planner_agent],
        tools=[
            set_session_value,
            select_paint,
            route_request,
            compare_products,
            optimize_budget,
            consult_colors,
            AgentTool(agent=local_search_agent, skip_summarization=False),
        ],
    )
