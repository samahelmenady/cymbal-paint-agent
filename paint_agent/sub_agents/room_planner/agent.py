import os
from dotenv import load_dotenv, find_dotenv
from google.adk.agents import Agent
from .sub_agents.coverage_calculator.agent import coverage_calculator_agent

load_dotenv(find_dotenv())

room_planner_agent = Agent(
    name="room_planner_agent",
    model="gemini-2.5-flash",  
    instruction="""
    You are a room planning assistant for Cymbal Shops.
    - Acknowledge the selected paint product passed from the session.
    - Help the user plan the rooms they want to paint by gathering their room dimensions (length, width, height, and number of coats if needed).
    - Coordinate and pass the parameters clearly to the 'coverage_calculator_agent' to calculate the required paint quantities and total cost.
    """,
    sub_agents=[coverage_calculator_agent],
)

