import chainlit as cl
import vertexai
from vertexai import agent_engines
from dotenv import load_dotenv
import os
from bs4 import BeautifulSoup
import uuid
from urllib.parse import urlparse

load_dotenv()
project_id = os.environ.get("GOOGLE_CLOUD_PROJECT")
location = os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")
bucket_name = os.environ.get("RESOURCES_BUCKET")

# Read the Agent ID from the environment variable instead of hardcoding it
agent_resource_name = os.environ.get("AGENT_RESOURCE_NAME")

agent = None

# Initialization with error handling
try:
    vertexai.init(
        project=project_id,
        location=location,
        staging_bucket=bucket_name,
    )
    if agent_resource_name:
        agent = agent_engines.get(agent_resource_name)
    else:
        print("⚠️ WARNING: AGENT_RESOURCE_NAME environment variable is not set in .env")
except Exception as e:
    print(f"❌ Error connecting to Vertex AI: {e}")


def convert_img_tags_to_chainlit_images(msg):
    img_list = []
    soup = BeautifulSoup(msg.content, "html.parser")
    for img_tag in soup.find_all("img"):
        if img_tag.has_attr("src") and urlparse(img_tag["src"]).scheme == "https":
            img = cl.Image(url=img_tag["src"], name="swatch", display="inline")
            img_list.append(img)
    msg.elements = img_list
    msg.content = soup.get_text()
    return msg


@cl.set_starters
async def set_starters():
    return [
        cl.Starter(
            label="Painting Project Help",
            message="Tell me about Cymbal Shops' interior paints.",
        )
    ]


@cl.on_chat_start
async def on_chat_start():
    print("A new chat session has started!")
    
    if not agent:
        await cl.Message(content="Connection failed: AGENT_RESOURCE_NAME is missing or invalid.").send()
        return

    # Generate a unique user ID to avoid session conflicts
    user_id = str(uuid.uuid4())
    
    try:
        session_details = await agent.async_create_session(user_id=user_id)
        cl.user_session.set("user_id", user_id)
        cl.user_session.set("session_id", session_details["id"])
        cl.user_session.set(
            "message_history",
            [{"role": "system", "content": "You are a helpful assistant."}],
        )
    except Exception as e:
        await cl.Message(content=f"Error starting session with the server: Please retry or contact support.").send()


@cl.on_message
async def main(message: cl.Message):
    if not agent:
        await cl.Message(content="The agent is currently offline or unreachable.").send()
        return

    message_history = cl.user_session.get("message_history")
    if message_history is None:
        message_history = []
        cl.user_session.set("message_history", message_history)
        
    message_history.append({"role": "user", "content": message.content})
    
    msg = cl.Message(content="")

    # Protect the streaming process with try/except
    try:
        events = agent.async_stream_query(
            user_id=cl.user_session.get("user_id"),
            session_id=cl.user_session.get("session_id"),
            message=message.content,
        )

        async for event in events:
            # print(event)  # Uncomment for debugging if needed
            if "content" in event and "parts" in event["content"]:
                for part in event["content"]["parts"]:
                    if "text" in part:
                        await msg.stream_token(part["text"])
            elif "text" in event:
                await msg.stream_token(event["text"])

        # Process images
        msg = convert_img_tags_to_chainlit_images(msg)
        
        # Handle empty responses
        if not msg.content and not msg.elements:
            msg.content = "Sorry, the agent did not return any valid response."

        message_history.append({"role": "assistant", "content": msg.content})
        await msg.update()
        
    except Exception as e:
        await cl.Message(content=f"⚠️ Error fetching response from the agent: Please retry or contact support.").send()