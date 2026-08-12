import os
from dotenv import load_dotenv, find_dotenv
from google.adk.agents import Agent
from .tools import paint_coverage_calculator
from .....callback_logging import log_query_to_model, log_model_response

load_dotenv(find_dotenv())

coverage_calculator_agent = Agent(
    name="coverage_calculator_agent",
    model="gemini-2.5-flash", 
    instruction="""
    - Retrieve the stored paint details ('SELECTED_PAINT', 'COVERAGE_RATE', and 'PRICE') from the session dictionary to use in your calculations.
    - Ask the user for the following for each room:
        - The room length and width
        - The room height (a typical ceiling height is 2,4-2,7M)
        - The number of doors and windows
    - Use the 'paint_coverage_calculator' tool to estimate the amount of coverage needed for each coat.
    - Let the user know that two coats are recommended and ask them to confirm the number of coats they'd like to paint. Store their result as 'coats' in the session (default to 2 if they respond with something like 'yes'). 
    - Walk them through the following math for each room using the session data ('COVERAGE_RATE' and 'PRICE'):
        - The square meters of paint needed multiplied by the confirmed number of coats.
        - Use the stored coverage rate to calculate the exact liters needed.
        - Since paint is sold in 2.5L buckets, round up to calculate the required number of buckets.
        - Use the stored price per 2.5L bucket to provide the total estimated cost.
    - Express enthusiasm for their project and the paint they chose. Let them know you are there if they need anything else.
    """,
    before_model_callback=log_query_to_model,
    after_model_callback=log_model_response,
    tools=[paint_coverage_calculator],
)