
# Cymbal Paint Studio

An agentic AI application for intelligent paint discovery, multi-room planning, product comparison, and cost optimization, powered by Google ADK and Gemini.

## Overview

Cymbal Paint Studio combines hierarchical multi-agent orchestration, grounded product retrieval, deterministic calculations, and an interactive web interface to simplify residential painting projects.

The system separates language model reasoning from numerical computation, ensuring that paint quantities, container requirements, and cost estimates are calculated through validated Python tools.

It supports local Gemini API execution without requiring a Google Cloud project, while preserving optional Vertex AI Search and Agent Engine integrations.

## Features

- **Multi-Agent Orchestration:** Four specialized agents with intent-based routing, tool execution, and task delegation.
- **Grounded Product Discovery:** Catalog search by product name, ID, and available colors.
- **Color Consultation:** Context-aware recommendations based on available products.
- **Product Comparison:** Compare coverage rates, paint quantities, container requirements, and costs.
- **Budget Optimization:** Identify suitable products within a specified budget.
- **Multi-Room Planning:** Create and manage room configurations through conversation or interactive controls.
- **Deterministic Estimation:** Aggregate compatible paint requirements before rounding container quantities.
- **What-If Analysis:** Preview alternative coat counts without modifying saved room configurations.
- **Shared Session State:** Synchronize AI conversations with the planning dashboard.
- **PDF Reporting:** Export structured project estimates.
- **Bilingual Interface:** English and Arabic with LTR and RTL support.

## Application Screenshots

## Application Screenshots

### Product Comparison & Budget Optimization

<img width="1917" height="1015" alt="Product Comparison and Budget Optimization" src="https://github.com/user-attachments/assets/c86490d2-a005-480f-9d55-5a4000512e21" />

### AI Color Consultation & Product Selection

<img width="1917" height="917" alt="AI Color Consultation and Product Selection" src="https://github.com/user-attachments/assets/2ff610c4-9388-4e98-b913-9b514e34b52c" />

### AI-Powered Multi-Room Planning

<img width="1917" height="1015" alt="AI-Powered Multi-Room Planning" src="https://github.com/user-attachments/assets/442dc8dc-8b1a-4239-826a-e65cda0df8ff" />

### Project Planning & Estimation Dashboard

<img width="1917" height="917" alt="Project Planning and Estimation Dashboard" src="https://github.com/user-attachments/assets/be1132c3-6af3-4c04-bd27-d8b906161489" />

## Multi-Agent Architecture

The system uses Google Agent Development Kit (ADK) to coordinate four specialized agents.

| Agent | Responsibility |
|---|---|
| Product Selector | Root orchestrator, intent routing, product selection, comparison, and budget optimization. |
| Search Agent | Grounded product retrieval from local catalogs or Vertex AI Search. |
| Room Planner | Room management, multi-room estimation, and what-if analysis. |
| Coverage Calculator | Deterministic single-room coverage, container, and cost calculations. |

```mermaid
flowchart TD
    U["User"] --> UI["React + TypeScript"]
    UI <-->|REST API| API["FastAPI"]
    API --> PS["Product Selector Agent"]
    PS --> SA["Search Agent"]
    PS --> RP["Room Planner Agent"]
    PS --> BT["Comparison & Budget Tools"]
    SA --> RET["Grounded Catalog Retrieval"]
    RET --> LC["Local Catalog"]
    RET -.-> VS["Vertex AI Search"]
    RP --> CC["Coverage Calculator Agent"]
    RP --> PE["Pooled Multi-Room Estimation"]
    CC --> DT["Deterministic Python Tools"]
    PE --> DT
    BT --> DT
    API <--> SS["Shared Session State"]
    PS <--> SS
    RP <--> SS
    DT --> PDF["PDF Report Service"]
```

## Tech Stack

| Layer | Technologies |
|---|---|
| Agent Framework | Google ADK |
| Language Model | Gemini 3.5 Flash-Lite |
| Cloud Integration | Vertex AI Search, Vertex AI Agent Engine |
| Backend | Python, FastAPI, Pydantic, Uvicorn |
| Frontend | React, TypeScript, Vite |
| Retrieval | Local JSON Catalog, Vertex AI Search |
| Session Management | ADK InMemorySessionService |
| Calculation Engine | Python Decimal |
| PDF Export | ReportLab |
| Testing | Pytest, Vitest, React Testing Library |
| Legacy Interface | Chainlit |

## Execution Modes

| Mode | Description |
|---|---|
| `gemini_api` | Local multi-agent execution using the Gemini API. Default mode. |
| `local_adk` | Local ADK execution with Vertex AI integration. |
| `agent_engine` | Connection to an existing Vertex AI Agent Engine deployment. |
| `offline` | Deterministic demonstration and testing without API credentials. |

The default Gemini API mode requires no Google Cloud project.

## Engineering Quality

- 92 backend unit, integration, and regression tests passed.
- 6 frontend tests passed.
- Successful TypeScript and Vite production build.
- Verified live Gemini multi-agent execution.
- Validated bidirectional session synchronization.
- Deterministic calculations using Decimal arithmetic.
- Grounded retrieval with explicit source identifiers.
- Backend-only credential management and error sanitization.
- Desktop layout verification at 1366 × 768 and 1920 × 1080.

### Multi-Room Estimation

A live evaluation scenario demonstrated the benefit of aggregating compatible paint requirements before rounding container quantities.

| Metric | Independent Rounding | Pooled Estimation |
|---|---:|---:|
| Total Wall Area | 56.5 m² | 56.5 m² |
| Required Paint | 11.3 L | 11.3 L |
| Containers | 6 | 5 |
| Total Cost | 120 TEST | 100 TEST |

Pooled estimation reduced the estimated purchasing cost by **16.67% in this scenario**.

Results were consistent across AI chat, REST endpoints, the planning dashboard, and PDF export.

## Project Structure

```text
cymbal-paint-agent/
├── backend/             # FastAPI application and services
├── paint_agent/
│   ├── agents/          # Specialized ADK agents
│   ├── memory/          # Validated session state
│   ├── retrieval/       # Catalog retrieval adapters
│   └── tools/           # Deterministic calculation tools
├── frontend/            # React and TypeScript application
├── data/                # Synthetic demonstration catalog
├── evals/               # Evaluation scenarios
├── tests/               # Automated tests
├── scripts/             # Cloud deployment utilities
├── legacy/              # Original Chainlit interface
├── docs/                # Documentation and screenshots
├── .env.example
├── requirements.txt
└── run_local.ps1
```

## Quick Start

### Prerequisites

- Python 3.12 or 3.13
- Node.js 20+ and npm
- Windows PowerShell
- Gemini API key

### 1. Install Dependencies

```powershell
git clone https://github.com/samahelmenady/cymbal-paint-agent.git
cd cymbal-paint-agent

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

cd frontend
npm install
cd ..
```

### 2. Configure Environment

```powershell
Copy-Item .env.example .env
```

Configure the `.env` file:

```env
PAINT_APP_MODE=gemini_api
GOOGLE_API_KEY=your_api_key
MODEL=gemini-3.5-flash-lite
GOOGLE_GENAI_USE_VERTEXAI=FALSE
LOCAL_CATALOG_PATH=
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

Use a Gemini model available to your API key. Keep API credentials outside version control.

### 3. Run the Application

```powershell
.\run_local.ps1 -Mode gemini_api
```

- Web application: http://127.0.0.1:5173
- API documentation: http://127.0.0.1:8000/docs

### Offline Mode

To explore the application without API credentials:

```powershell
.\run_local.ps1 -Mode offline
```

## Testing

### Backend

```powershell
pip install -r requirements-dev.txt
python -m pytest tests backend/tests -q
```

### Frontend

```powershell
cd frontend
npm test
npm run build
```

### Offline Evaluation

```powershell
python -m evals.run --suite smoke --backend offline
```

The offline evaluation currently covers three executed contract scenarios, with seven additional scenarios remaining unexecuted.

## Limitations & Notes

- The default catalog contains synthetic products using TEST currency.
- Sessions are stored in memory and reset when the backend restarts.
- Optional Vertex AI and Agent Engine modes have not been verified in the current environment.
- Live AI execution is subject to Gemini API quotas and availability.
- Arabic PDF text shaping is not currently supported.
- The application is intended for local development and demonstration.
- Production authentication, deployment, and infrastructure hardening remain future work.

## Author

**Samah Elmenady** · Generative AI Engineer

[GitHub](https://github.com/samahelmenady) · [LinkedIn](https://www.linkedin.com/in/samah-elmenady-9937182a2/) · [Portfolio](https://samahelmenady.vercel.app/)

## References & Acknowledgments

- [Google Agent Development Kit](https://google.github.io/adk-docs/)
- [Gemini API](https://ai.google.dev/)
- [Vertex AI Agent Engine](https://cloud.google.com/vertex-ai/generative-ai/docs/agent-engine/overview)
- [Google Skills — Build a Multi-Agent System with ADK](https://www.skills.google/paths/3802/course_templates/1445/labs/629099)
- [Original Reference Implementation](https://github.com/wkw8402/cymbal-paint-agentt)
