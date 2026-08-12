# 🎨 Cymbal Paint Agent

A multi-agent AI assistant for "Cymbal Shops" paint department, built with the **Google Agent Development Kit (ADK)**, deployed on **Vertex AI Agent Engine**, and served through an interactive **Chainlit** chat UI.

The assistant helps users:
1. Discover available paint products (colors, price, coverage rate) through an intelligent search over the store's catalog (Vertex AI Search).
2. Provide their room dimensions (length, width, height, doors, and windows).
3. Automatically calculate the required number of paint buckets (2.5L each) and the total estimated cost.

---

## 🧠 Architecture

The project is built as a hierarchical **multi-agent system** using ADK, where each agent handles one specific task and then hands the conversation off to the next:

```
root_agent (product_selector)
│
├── search_agent            → Searches for paint products via Vertex AI Search
│
└── room_planner_agent      → Collects the room dimensions from the user
    │
    └── coverage_calculator_agent → Calculates wall area, bucket count, and cost
```

- **`product_selector` (root agent):** Greets the user, introduces Cymbal Shops' paint products via `search_agent`, and stores the user's selection (`SELECTED_PAINT`, `COVERAGE_RATE`, `PRICE`) in the session state.
- **`search_agent`:** Uses the `VertexAiSearchTool` to search the paint product catalog (Vertex AI Search Data Store).
- **`room_planner_agent`:** Receives the selected product's details and gathers the room dimensions from the user.
- **`coverage_calculator_agent`:** Uses a calculation tool (`paint_coverage_calculator`) to compute the net wall area (after subtracting doors and windows), then calculates the number of paint buckets and total cost based on the number of coats.

Every model call and response inside `coverage_calculator_agent` is logged to **Cloud Logging** via `callback_logging.py` for monitoring and debugging purposes.

---

## 📁 Project Structure

```
.
├── paint_agent/
│   ├── agent.py                     # Root agent (product_selector)
│   ├── tools.py                     # Session state helper (set_session_value)
│   ├── callback_logging.py          # Logs model requests/responses to Cloud Logging
│   └── sub_agents/
│       ├── search_agent/            # Product search agent
│       └── room_planner/            # Room planning agent
│           └── sub_agents/
│               └── coverage_calculator/  # Coverage & cost calculator agent
│
├── chainlit_ui/
│   └── app.py                       # Chat UI (Chainlit) connected to the Agent Engine
│
├── deploy.py                        # Deploys the agent to Vertex AI Agent Engine
├── list_engines.py                  # Lists all Agent Engines deployed under the project
├── Dockerfile                       # Runs the Chainlit UI on Cloud Run
├── requirements.txt
└── .env                             # Environment variables (not committed to GitHub)
```

---

## ⚙️ Requirements

- Python 3.12+
- A Google Cloud project with the following enabled:
  - Vertex AI API
  - Vertex AI Agent Engine
  - Vertex AI Search (Data Store + Search Engine for the paint catalog)
  - Cloud Storage (bucket for Agent Engine staging files)
  - Cloud Logging

---

## 🔑 Environment Variables (`.env`)

Create a `.env` file in the project root with:

```env
GOOGLE_GENAI_USE_VERTEXAI=TRUE
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_LOCATION=us-central1
RESOURCES_BUCKET=your-project-id-bucket
MODEL=gemini-2.5-flash
SEARCH_ENGINE_ID=your-search-engine-id
DATA_STORE_ID=your-data-store-id
AGENT_RESOURCE_NAME=projects/.../locations/.../reasoningEngines/...
```

> Note: `AGENT_RESOURCE_NAME` is filled in after the agent is successfully deployed (see next step).

---

## 🚀 Setup & Deployment

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Deploy the agent to Vertex AI Agent Engine
```bash
python deploy.py
```
This script wraps `root_agent` and deploys it to Agent Engine, then prints its `resource_name` — copy it into `AGENT_RESOURCE_NAME` in your `.env`.

### 3. (Optional) List all deployed Agent Engines
```bash
python list_engines.py
```

### 4. Run the chat UI locally (Chainlit)
```bash
chainlit run chainlit_ui/app.py -w
```

### 5. Deploy to Cloud Run via Docker
```bash
docker build -t cymbal-paint-agent .
docker run -p 8080:8080 --env-file .env cymbal-paint-agent
```
The Dockerfile serves the Chainlit UI on port `8080` and is ready to deploy directly to **Cloud Run**.

---

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| Google ADK (`google-adk`) | Building agents and orchestrating hand-offs between them |
| Vertex AI Agent Engine | Hosting and running the multi-agent system |
| Vertex AI Search | Intelligent search over the paint product catalog |
| Chainlit | Chat UI |
| BeautifulSoup4 | Converts `<img>` tags in agent responses into inline images in the UI |
| Cloud Logging | Logs model interactions for monitoring |
| Docker / Cloud Run | Deploys the UI as a web service |

---

## 🙏 Credits & References

- Built with the help of the Google Skills Boost lab:
  [Lab: Build a Multi-Agent System with ADK](https://www.skills.google/paths/3802/course_templates/1445/labs/629099)
- Used as a primary reference the repository:
  [`wkw8402/cymbal-paint-agentt`](https://github.com/wkw8402/cymbal-paint-agentt)

---

## 📌 Notes

- Make sure `.env` is never committed to GitHub (add it to `.gitignore`).
- After modifying any sub-agent, re-run `deploy.py` to update the deployed version on Agent Engine.