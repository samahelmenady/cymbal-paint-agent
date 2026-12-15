"""Coverage and paint cost calculation specialist agent."""
from google.adk.agents import Agent

from paint_agent.callback_logging import log_model_response, log_query_to_model
from paint_agent.config import MODEL
from paint_agent.tools.calculations import estimate_paint_cost, paint_coverage_calculator
from paint_agent.tools.session_tools import get_paint_details, set_session_value

coverage_calculator_agent = Agent(
    name="coverage_calculator_agent",
    model=MODEL,
    instruction="""
    - Retrieve the stored paint details ('SELECTED_PAINT', 'COVERAGE_RATE', and 'PRICE') from the session dictionary to use in your calculations.
    - Ask the user for the following for each room:
        - The room length and width
        - The room height (a typical ceiling height is 2,4-2,7M)
        - The number of doors and windows
    - Use the 'paint_coverage_calculator' tool to estimate the amount of coverage needed for each coat.
    - Let the user know that two coats are recommended and ask them to confirm the number of coats they'd like to paint. Store their result as 'coats' in the session (default to 2 if they respond with something like 'yes').
    - Always call get_paint_details before estimating. Call estimate_paint_cost for single-room quantity and cost arithmetic. Never calculate these values yourself.
    - For MULTIPLE rooms sharing the same compatible product and color, NEVER round containers per room and add them together. Pool exact unrounded litres across compatible rooms FIRST and round containers ONCE for the pool (or transfer back to room_planner_agent to call estimate_rooms for saved multi-room plans).
    - Explain tool results clearly using the session data ('COVERAGE_RATE' and 'PRICE'):
        - The square meters of wall area per coat and multiplied by the confirmed number of coats.
        - The exact unrounded litres required per room (and pooled litres for multi-room totals).
        - Container count rounded up ONCE per compatible product/color pool (never summed from individually rounded rooms).
        - Total estimated cost using the stored price per container.
    - Express enthusiasm for their project and the paint they chose. Let them know you are there if they need anything else.
    """,
    before_model_callback=log_query_to_model,
    after_model_callback=log_model_response,
    tools=[paint_coverage_calculator, estimate_paint_cost, get_paint_details, set_session_value],
)
