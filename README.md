# Cymbal Paint Agent

A cloud-native, multi-agent AI shopping assistant for paint product discovery, room planning, and automated cost estimation.

Built with **Google Agent Development Kit (ADK)**, powered by **Gemini**, and deployed on **Vertex AI Agent Engine**.

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Google ADK](https://img.shields.io/badge/Google%20ADK-4285F4?style=flat-square&logo=google&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-8E75B2?style=flat-square&logo=googlegemini&logoColor=white)
![Google Cloud](https://img.shields.io/badge/Google%20Cloud-4285F4?style=flat-square&logo=googlecloud&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)

---

## Overview

Cymbal Paint Agent transforms the traditional paint shopping experience into an intelligent, conversational workflow.

The system combines hierarchical agent orchestration, retrieval-grounded product recommendations, shared session state, and deterministic calculation tools to guide customers from product selection to purchase planning.

## Key Features

- **Multi-Agent Orchestration:** Specialized agents coordinated through Google ADK.
- **Retrieval-Augmented Generation (RAG):** Product recommendations grounded in a paint catalog indexed by Vertex AI Search.
- **Function Calling:** Deterministic paint coverage, quantity, and cost calculations.
- **Session State Management:** Context sharing across agents throughout the conversation.
- **Cloud Deployment:** Managed agent execution through Vertex AI Agent Engine.
- **Observability:** Model interaction logging through Google Cloud Logging.
- **Interactive Interface:** Chainlit-based conversational UI with product image rendering.

---

## System Architecture

```mermaid
flowchart TD
    U[User] --> UI[Chainlit Interface]
    UI --> AE[Vertex AI Agent Engine]
    AE --> PS[Product Selector - Root Agent]

    PS --> SA[Search Agent]
    PS --> RP[Room Planner Agent]

    SA --> VS[Vertex AI Search]
    VS --> PC[(Paint Product Catalog)]

    RP --> CC[Coverage Calculator Agent]
    CC --> CT[Python Calculation Tool]
    CC --> CL[Cloud Logging]

    PS <--> SS[(Session State)]
    RP <--> SS
```

### Agent Responsibilities

| Agent | Responsibility |
|---|---|
| **Product Selector** | Root agent responsible for conversation orchestration, product selection, and session state management. |
| **Search Agent** | Retrieves relevant product information using Vertex AI Search. |
| **Room Planner** | Collects room dimensions, doors, windows, and painting requirements. |
| **Coverage Calculator** | Executes calculation tools to determine net wall area, required paint buckets, and estimated cost. |

The architecture separates language understanding, information retrieval, and numerical computation into specialized components.

---

## AI Engineering

| Component | Implementation |
|---|---|
| Agent Architecture | Hierarchical multi-agent system |
| Agent Framework | Google Agent Development Kit |
| Foundation Model | Google Gemini |
| Retrieval | Vertex AI Search |
| Tool Integration | Python function calling |
| Context Management | ADK session state |
| Agent Hosting | Vertex AI Agent Engine |
| Observability | Google Cloud Logging |

Product information is retrieved from the catalog rather than generated from model knowledge, while numerical calculations are handled by dedicated Python tools.

---

## Project Structure

```text
cymbal-paint-agent/
├── paint_agent/
│   ├── agent.py
│   ├── tools.py
│   ├── callback_logging.py
│   └── sub_agents/
│       ├── search_agent/
│       └── room_planner/
│           └── sub_agents/
│               └── coverage_calculator/
├── chainlit_ui/
│   └── app.py
├── deploy.py
├── list_engines.py
├── Dockerfile
├── requirements.txt
└── README.md
```

---

## Getting Started

### Prerequisites

- Python 3.12+
- Google Cloud project with billing enabled
- Vertex AI and Vertex AI Agent Engine
- Vertex AI Search data store and search engine
- Cloud Storage staging bucket
- Google Cloud authentication

### 1. Installation

```bash
git clone https://github.com/samahelmenady/cymbal-paint-agent.git
cd cymbal-paint-agent
pip install -r requirements.txt
```

### 2. Environment Configuration

Create a `.env` file in the project root:

```env
GOOGLE_GENAI_USE_VERTEXAI=TRUE
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_LOCATION=us-central1
RESOURCES_BUCKET=your-staging-bucket
MODEL=gemini-2.5-flash
SEARCH_ENGINE_ID=your-search-engine-id
DATA_STORE_ID=your-data-store-id
AGENT_RESOURCE_NAME=your-agent-resource-name
```

Use a Gemini model available in your Google Cloud project and region. Never commit credentials or environment secrets to version control.

### 3. Deploy the Agent

```bash
python deploy.py
```

Copy the generated resource name into `AGENT_RESOURCE_NAME`.

To list deployed agent instances:

```bash
python list_engines.py
```

### 4. Run the Interface

```bash
chainlit run chainlit_ui/app.py -w
```

### 5. Docker

```bash
docker build -t cymbal-paint-agent .
docker run -p 8080:8080 --env-file .env cymbal-paint-agent
```

The containerized interface is designed for deployment on Google Cloud Run.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| AI & Agent Orchestration | Gemini, Google ADK |
| Retrieval & Grounding | Vertex AI Search |
| Backend | Python |
| User Interface | Chainlit, BeautifulSoup4 |
| Cloud Infrastructure | Vertex AI Agent Engine, Cloud Storage, Cloud Run |
| Deployment | Docker |
| Monitoring | Google Cloud Logging |

---

## References

- [Google Agent Development Kit](https://google.github.io/adk-docs/)
- [Vertex AI Agent Engine](https://cloud.google.com/vertex-ai/generative-ai/docs/agent-engine/overview)
- [Google Skills — Build a Multi-Agent System with ADK](https://www.skills.google/paths/3802/course_templates/1445/labs/629099)
- [Reference Implementation](https://github.com/wkw8402/cymbal-paint-agentt)

---

## Author

**Samah Elmenady** | Generative AI Engineer

[GitHub](https://github.com/samahelmenady) |
[LinkedIn](https://www.linkedin.com/in/samah-elmenady-9937182a2/) |
[Portfolio](https://samahelmenady.vercel.app/) |
[Email](mailto:samahelmenady@gmail.com)
