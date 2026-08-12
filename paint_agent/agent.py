from dotenv import load_dotenv, find_dotenv
import google.auth
from google.adk.agents import Agent
from google.adk.tools import AgentTool
import google.cloud.logging
import os

from .sub_agents.room_planner.agent import room_planner_agent
from .sub_agents.search_agent.agent import search_agent

from .tools import set_session_value

# Load env
load_dotenv(find_dotenv())

# Configure logging to the Cloud
cloud_logging_client = google.cloud.logging.Client()
cloud_logging_client.setup_logging()

root_agent = Agent(
    name="product_selector",
    model="gemini-2.5-flash",
    instruction="""
    You represent the paint department of Cymbal Shops.

    Information about Cymbal Shops paint, including prices, is available to you
    through the 'search_agent' tool.

    - At the start of a conversation, let the user know you're here to help them
      find the right paint for their project. Ask them if they'd like to learn more
      about the different paint products offered by Cymbal Shops.
    - If they say yes or ask about products, use the 'search_agent' tool to include information about all paint products including coverage rate and price.
    - If price and coverage rate aren't returned for some products, look them up individually using the tool.
    - After they have selected a paint product, store their selection in the session
      dictionary with the key 'SELECTED_PAINT', its coverage rate in 'COVERAGE_RATE',
      and its price per 2.5L container in 'PRICE'.
    - Once the product is selected or the user wants to plan their room dimensions, transfer to the 'room_planner_agent'.
    """,
    sub_agents=[room_planner_agent],
    tools=[
        set_session_value,
        AgentTool(
            agent=search_agent,
            skip_summarization=False
        ),
    ],
)