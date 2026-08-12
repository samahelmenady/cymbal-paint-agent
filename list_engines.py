import os
from dotenv import load_dotenv, find_dotenv
import vertexai
from vertexai import agent_engines

load_dotenv(find_dotenv())

vertexai.init(
    project=os.getenv("GOOGLE_CLOUD_PROJECT"),
    location="us-central1"
)

print("Listing all deployed Agent Engines:")
engines = agent_engines.list()
for engine in engines:
    print(f"Name: {engine.resource_name}")