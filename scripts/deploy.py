"""Deploy the Vertex AI Agent Engine package."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import find_dotenv, load_dotenv
import vertexai
from vertexai import agent_engines
from vertexai.agent_engines import AdkApp

from paint_agent.agent import root_agent
from paint_agent.config import BUCKET, LOCATION, PROJECT

load_dotenv(find_dotenv())


def main():
    if not PROJECT or not BUCKET:
        raise ValueError("GOOGLE_CLOUD_PROJECT and RESOURCES_BUCKET are required")
    print(f"Project: {PROJECT} | Location: {LOCATION}")

    vertexai.init(
        project=PROJECT,
        location=LOCATION,
        staging_bucket=BUCKET,
    )

    print("1. Wrapping agent for Agent Engine deployment...")
    app = AdkApp(agent=root_agent)

    print("2. Starting deployment with local package bundling...")
    remote_agent = agent_engines.create(
        agent_engine=app,
        display_name="cymbal-paint-agent",
        requirements=(ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines(),
        extra_packages=["paint_agent"],
    )

    print("3. Deployment completed successfully!")
    print(f"Resource Name: {remote_agent.resource_name}")


if __name__ == "__main__":
    main()
