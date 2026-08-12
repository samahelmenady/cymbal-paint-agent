import os
from dotenv import load_dotenv, find_dotenv
import vertexai
from vertexai import agent_engines
from vertexai.agent_engines import AdkApp
from paint_agent.agent import root_agent 

load_dotenv(find_dotenv())

project_id = os.getenv("GOOGLE_CLOUD_PROJECT")
location = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
bucket_name = f"gs://{project_id}-bucket"

print(f"Project: {project_id} | Location: {location}")

vertexai.init(
    project=project_id,
    location=location,
    staging_bucket=bucket_name,
)

print("1. Wrapping agent for Agent Engine deployment...")
app = AdkApp(agent=root_agent)

print("2. Starting deployment with local package bundling...")

remote_agent = agent_engines.create(
    agent_engine=app,
    display_name="cymbal-paint-agent",
    requirements=[
        "google-cloud-aiplatform[agent_engines,adk]==1.122.0",
        "google-adk==1.17.0",
        "python-dotenv",
        "langchain",
        "beautifulsoup4",
        "cloudpickle==3.1.2",
        "pydantic==2.13.4"
    ],
    extra_packages=["paint_agent"] 
)

print("3. Deployment completed successfully! 🎉")
print(f"👉 Resource Name: {remote_agent.resource_name}")