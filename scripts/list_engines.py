"""List deployed Vertex AI Agent Engine instances."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import find_dotenv, load_dotenv
import vertexai
from vertexai import agent_engines

from paint_agent.config import LOCATION, PROJECT

load_dotenv(find_dotenv())


def main():
    vertexai.init(project=PROJECT, location=LOCATION)
    print("Listing all deployed Agent Engines:")
    for engine in agent_engines.list():
        print(f"Name: {engine.resource_name}")


if __name__ == "__main__":
    main()
