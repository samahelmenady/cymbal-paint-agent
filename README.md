# Cymbal Paint Studio

A multi-agent AI application for paint discovery, multi-room planning, cost comparison, budget optimization, and PDF estimation. Built with Google Agent Development Kit (ADK), Gemini, FastAPI, and React + TypeScript, with optional Vertex AI Search and Agent Engine integrations.

---

## Demo

- **Demo Video:** _Add a link to the walkthrough video here once published._
- **Application Screenshots:** _Add committed screenshots here (e.g., under `docs/screenshots/`) showing:_
  - **Screen 1 — Discover & Assistant:** Catalog search, two-tone finish swatches, color palette filters, product selection, and live multi-agent chat with observed agent/tool events.
  - **Screen 2 — Plan & Estimate:** Room planning with add/delete controls, non-mutating what-if coat previews, product cost comparison, budget optimization, project estimate summary, and PDF report download.

---

## Overview

**Problem.** Planning a residential painting project requires combining three distinct workflows that generic chatbots handle poorly: retrieving accurate product specifications (coverage rate, container volume, price, currency, available colors), tracking room geometry and openings across multiple rooms, and performing exact container-rounded cost arithmetic without hallucinating numbers.

**Solution.** Cymbal Paint Studio separates natural-language orchestration, catalog retrieval, session memory, and deterministic numerical computation. A React two-screen workspace and a FastAPI backend share the same validated session state with a hierarchical Google ADK multi-agent system. The default runtime mode (`gemini_api`) executes real multi-agent orchestration locally using only `GOOGLE_API_KEY` and a local validated catalog adapter — no Google Cloud project required — while preserving Vertex AI Search and Agent Engine as optional cloud backends.

**Value.** Grounded product records carry explicit `source_id` references and `synthetic` provenance flags; all area, coverage, container rounding, comparison, and budget math runs in validated Python tools using `Decimal` arithmetic rather than inside the LLM.

---

## Key Features

- **Hierarchical Multi-Agent Orchestration:** Four specialized Google ADK agents (`product_selector`, `search_agent`, `room_planner_agent`, `coverage_calculator_agent`) with explicit routing and tool delegation.
- **Four Execution Modes:** Primary local Gemini API mode (`gemini_api`), optional Vertex AI local ADK (`local_adk`), optional deployed Vertex AI Agent Engine (`agent_engine`), and a visibly labeled deterministic `offline` mode for testing and demos.
- **Shared Validated Session State:** Bidirectional synchronization between REST UI actions and ADK `InMemorySessionService` via `EventActions(state_delta=...)`, compatible with ADK's `State` wrapper (`to_dict()` / `update()`).
- **Grounded Catalog Retrieval:** `LocalCatalogAdapter` validates owner-supplied JSON catalogs (`LOCAL_CATALOG_PATH`) or falls back transparently to `data/synthetic_catalog.json` (marked synthetic), supporting name, product ID, and color search across all modes.
- **Two-Screen Full-Viewport React Workspace:** Optimized for `1366×768` and `1920×1080` desktop viewports with zero vertical page scrolling, segmented tab navigation preserving session state, internal scrolling for dynamic lists, and bilingual English/Arabic RTL support.
- **Deterministic Planning & Export:** Multi-room wall-area calculation (subtracting doors and windows), room deletion, non-mutating what-if coat previews, same-currency product comparison, budget feasibility checks, and streamed ReportLab PDF estimate reports.
- **Backend-Only Secrets & Error Safety:** `GOOGLE_API_KEY` remains strictly in the backend environment, is never exposed in `VITE_*` or `/api/health`, and is redacted if echoed in upstream error text. AI modes return HTTP `503` instead of falling back to hardcoded responses.
- **Preserved Legacy Fallback:** Original Chainlit application retained under `legacy/chainlit_ui/` alongside Vertex deployment utilities under `scripts/`.

---

## System Architecture

```mermaid
flowchart TD
    User["User (Desktop / RTL or LTR)"] --> UI["React + TypeScript Two-Screen Studio"]

    subgraph Screens["React Frontend (Vite)"]
        S1["Screen 1: Discover & Assistant"]
        S2["Screen 2: Plan & Estimate"]
        Hook["usePaintStudio Hook"]
        S1 --> Hook
        S2 --> Hook
    end

    UI --> Screens
    Hook -->|"REST / JSON (CORS loopback)"| API["FastAPI Backend (backend/main.py)"]

    subgraph Backend["FastAPI Application"]
        Routes["Domain Routers: health, sessions, catalog, planning"]
        Service["AgentService Mode Coordinator"]
        State["SessionRegistry + Validated APP_STATE_KEYS"]
        PDF["ReportService (ReportLab PDF Stream)"]
        Routes --> Service
        Routes --> State
        Routes --> PDF
    end

    API --> Routes
    Service -->|"gemini_api (default)"| LocalADK["LocalAdkClient + GeminiApiModel (GOOGLE_API_KEY)"]
    Service -.->|"local_adk (optional)"| VertexADK["LocalAdkClient + Vertex AI (ADC)"]
    Service -.->|"agent_engine (optional)"| Engine["AgentEngineClient (async_stream_query)"]
    Service -.->|"offline (demo/tests)"| Offline["OfflineCatalogAdapter + Deterministic Replies"]

    LocalADK <-->|"Bidirectional state_delta"| State
    VertexADK <-->|"Bidirectional state_delta"| State

    LocalADK --> Catalog["LocalCatalogAdapter (JSON / Synthetic Fixture)"]
    VertexADK --> VSearch["Vertex AI Search"]
    LocalADK --> Tools["Deterministic Python Tools (Decimal Math)"]
    VertexADK --> Tools
```

All structured endpoints (`/api/products`, selection, comparison, budget, room CRUD, what-if previews, estimate, and PDF export) operate across all four modes without `501` mode gates.

---

## Multi-Agent Pipeline

```mermaid
flowchart LR
    U["User Message / UI State"] --> PS["product_selector (Root Agent)"]

    PS -->|"route_request(intent)"| R{"Intent Router"}
    R -->|"discover"| SA["search_agent (via AgentTool)"]
    R -->|"compare / budget / color"| PT["compare_products / optimize_budget / consult_colors"]
    R -->|"plan / revise / what_if"| RP["room_planner_agent (Sub-Agent)"]

    SA -->|"gemini_api"| SC["search_catalog (LocalCatalogAdapter)"]
    SA -.->|"local_adk"| VS["VertexAiSearchTool"]
    SC --> Rec["Validated ProductRecord + source_id"]
    VS --> Rec

    PS -->|"select_paint (atomic)"| Mem["Validated Session State (SELECTED_PAINT_RECORD, ROOMS)"]
    RP -->|"save_room / remove_room / estimate_rooms / what_if_coats"| Mem
    RP -->|"single-room math"| CC["coverage_calculator_agent"]
    CC -->|"paint_coverage_calculator / estimate_paint_cost / get_paint_details"| Calc["Decimal Calculation Tool"]
    CC -->|"metadata-only"| Log["callback_logging"]
    Calc --> Mem
    Mem --> Out["Grounded Response + Observed Events + Synced UI State"]
```

### Agent Responsibilities

| Agent | Module | Role & Tools |
| --- | --- | --- |
| `product_selector` | `paint_agent/agent.py` (Vertex) / `paint_agent/agents/local_runtime.py` (Gemini API) | Root orchestrator: `route_request`, `select_paint`, `set_session_value`, `compare_products`, `optimize_budget`, `consult_colors`, and `AgentTool(search_agent)`. |
| `search_agent` | `paint_agent/agents/search_agent.py` | Grounded catalog lookup using `search_catalog` (Gemini API mode) or `VertexAiSearchTool` (Vertex AI mode). Preserves `source_id` and `synthetic` labels; refuses to invent missing values. |
| `room_planner_agent` | `paint_agent/agents/room_planner.py` | Multi-room planning and non-mutating previews: `save_room`, `remove_room` (Gemini API runtime), `estimate_rooms`, `what_if_coats`; delegates single-room arithmetic to `coverage_calculator_agent`. |
| `coverage_calculator_agent` | `paint_agent/agents/coverage_calculator.py` | Single-room area and bucket calculation via `paint_coverage_calculator`, `estimate_paint_cost`, `get_paint_details`, and `set_session_value`, with metadata-only `before_model_callback` / `after_model_callback` logging. |

---

## Tech Stack

| Layer | Technologies & Versions (verified in workspace) |
| --- | --- |
| AI & Agent Framework | Google ADK (`1.17.0`), `google-genai` (`1.75.0`), Gemini API (tested with `gemini-3.5-flash-lite`), optional Vertex AI (`google-cloud-aiplatform 1.122.0`) |
| Backend API | Python 3.13 (3.12+ supported), FastAPI (`0.116.2`), Uvicorn (`0.57.0`), Pydantic (`2.14.4`), `python-dotenv` (`1.2.4`) |
| PDF Reporting | ReportLab (`4.4.4`) |
| Frontend UI | React (`19.1.0`), TypeScript (`~5.7.2`), Vite (`6.4.6`), Lucide React (`0.468.0`) |
| Testing & QA | `pytest`, Vitest (`5.1.2`), React Testing Library (`16.1.0`), `jsdom` (`25.0.1`), Edge DevTools Protocol (CDP) visual checks |
| Legacy Fallback | Chainlit (`2.7.1.1`), BeautifulSoup4 (`4.13.4`) under `legacy/chainlit_ui/` |
| Packaging | Docker (`python:3.12-slim`, currently targeting legacy Chainlit Cloud Run entrypoint), PowerShell launcher (`run_local.ps1`) |

---

## Execution Modes

| Mode (`PAINT_APP_MODE`) | Purpose | Required Backend Configuration | GCP Required |
| --- | --- | --- | --- |
| `gemini_api` _(default)_ | Real local Google ADK multi-agent orchestration with Gemini Developer API and `LocalCatalogAdapter`. | `GOOGLE_API_KEY`, `MODEL` (set to a model enabled for your key, e.g., `gemini-3.5-flash-lite`), optional `LOCAL_CATALOG_PATH` | No |
| `local_adk` _(optional)_ | Local Google ADK orchestration preserving `VertexAiSearchTool`. | `GOOGLE_GENAI_USE_VERTEXAI=TRUE`, `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`, `SEARCH_ENGINE_ID`, `MODEL`, and ADC credentials | Yes |
| `agent_engine` _(optional)_ | Connects to an already deployed Vertex AI Agent Engine resource via `async_stream_query`. | `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`, `AGENT_RESOURCE_NAME`, optional `RESOURCES_BUCKET`, and ADC credentials | Yes |
| `offline` _(testing/demo)_ | Deterministic synthetic catalog and scripted replies, clearly labeled `Synthetic offline demo`. | None | No |

- In `gemini_api`, when `LOCAL_CATALOG_PATH` is blank, the backend loads `data/synthetic_catalog.json` and labels all records and responses synthetic. Supply a validated JSON file with `"catalog_type": "local_catalog"` to serve real local catalog data.
- In `local_adk` and `agent_engine`, live product discovery in chat routes through Vertex AI; structured UI endpoints use `LOCAL_CATALOG_PATH` when provided, or transparently fall back to the labeled synthetic local fixture.
- In all AI modes, missing credentials set `agent_ready: false` in `/api/health` and return HTTP `503` on `/api/sessions/{id}/chat` rather than emitting hardcoded responses.

---

## Getting Started

### Prerequisites

- Windows 10/11 with PowerShell 5.1 or PowerShell 7+
- Python 3.12 or 3.13
- Node.js 20 LTS+ and npm
- A Gemini API key (`GOOGLE_API_KEY`) for the default `gemini_api` mode (no GCP required for local Gemini API execution)

### 1. Clone and Install Dependencies

```powershell
git clone https://github.com/samahelmenady/cymbal-paint-agent.git
cd cymbal-paint-agent

if (-not (Test-Path .\.venv\Scripts\python.exe)) { py -3.13 -m venv .venv }
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
# Optional exact freeze: pip install -r requirements-lock.txt
# Test tooling: pip install -r requirements-dev.txt

Set-Location frontend
npm install
Set-Location ..
```

### 2. Configure Environment

Copy `.env.example` to `.env` in the repository root and set your key (keep `.env` out of Git; never place API keys in `frontend/.env` or `VITE_*`):

```powershell
Copy-Item .env.example .env
```

Minimal `.env` for the default `gemini_api` mode:

```env
PAINT_APP_MODE=gemini_api
GOOGLE_API_KEY=your-gemini-api-key
MODEL=gemini-3.5-flash-lite
GOOGLE_GENAI_USE_VERTEXAI=FALSE
LOCAL_CATALOG_PATH=
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

See [docs/LOCAL_SETUP.md](docs/LOCAL_SETUP.md) for `local_adk`, `agent_engine`, and custom `LOCAL_CATALOG_PATH` JSON schema details.

### 3. Run Locally (PowerShell)

Single-command launcher (reads `.env` for keys and model):

```powershell
.\run_local.ps1 -Mode gemini_api
```

Or two separate terminals from the project root:

```powershell
# Terminal 1 — FastAPI backend (http://127.0.0.1:8000)
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

# Terminal 2 — React/Vite frontend (http://127.0.0.1:5173)
Set-Location frontend
npm run dev
```

Open `http://127.0.0.1:5173/` (or `http://localhost:5173/`). Health status is at `http://127.0.0.1:8000/api/health` and OpenAPI docs are at `http://127.0.0.1:8000/docs`.

Optional modes and utilities:

```powershell
# Offline demo / testing only
.\run_local.ps1 -Mode offline

# Optional Vertex AI modes (after setting GCP env vars and ADC)
.\run_local.ps1 -Mode local_adk
.\run_local.ps1 -Mode agent_engine

# Legacy Chainlit fallback (requires AGENT_RESOURCE_NAME)
.\.venv\Scripts\python.exe -m chainlit run legacy\chainlit_ui\app.py --host 127.0.0.1 --port 8080

# Vertex AI Agent Engine utilities (do not run unless deploying)
.\.venv\Scripts\python.exe scripts\deploy.py
.\.venv\Scripts\python.exe scripts\list_engines.py
```

---

## Testing & Evaluation

### Evaluation Methodology

- **Automated unit, integration, and regression tests** (`tests/` and `backend/tests/`): cover validated calculation math, decimal container rounding, retrieval record contracts, timeout/retry guards, atomic session-state validation, ADK `State` wrapper compatibility, bidirectional state sync, secret redaction, CORS origins, and mode-parity REST endpoints. An `autouse` socket fixture blocks external network access during `pytest` while allowing local loopback required by Windows `asyncio`.
- **Offline contract smoke harness** (`evals/run.py`): defines 10 scenario specifications in `evals/scenarios/initial_10.json` and executes 3 deterministic adapter checks (`01_discovery`, `02_no_match`, `10_retrieval_failure`). The remaining 7 scenarios are reported explicitly as `not_executed` (`model_routing_evaluated: false`) rather than simulated as model performance.
- **Frontend unit tests and visual QA**: Vitest + React Testing Library cover both screens, state preservation across tabs and language switches, comparison, budget checks, and unconfigured-key alerts. Visual layout, overflow, and console errors were verified in headless Microsoft Edge at 100% zoom (`1366×768` and `1920×1080`).

### Verified Results

| Command / Check | Observed Result |
| --- | --- |
| `.venv\Scripts\python.exe -m pytest tests backend\tests -q` | **89 passed, 1 warning** (Starlette `BlockingPortal` deprecation) in 9.47s |
| `.venv\Scripts\python.exe -m compileall -q paint_agent backend legacy\chainlit_ui scripts evals tests` | Passed (`EXIT=0`) |
| `.venv\Scripts\python.exe -m pip check` | `No broken requirements found.` (`EXIT=0`) |
| `.venv\Scripts\python.exe -m evals.run --suite smoke --backend offline` | `passed: 3, failed: 0, not_executed: 7` (`mocked_contract`, `EXIT=0`) |
| `frontend> npm test` | **6 passed** in 2.37s (Vitest 5.1.2, `EXIT=0`) |
| `frontend> npm run build` | Passed (`tsc -b && vite build`, 1,590 modules transformed, 2.96s, `EXIT=0`) |
| Edge CDP visual check (`1366×768` & `1920×1080`, 100% zoom) | Both Screen 1 and Screen 2: `scrollW == innerW`, `scrollH == innerH`, `0` console errors, minimum rendered font size `11px` |
| Live `gemini_api` verification (`MODEL=gemini-3.5-flash-lite`) | Verified 2 live turns against user-supplied `GOOGLE_API_KEY`: catalog discovery (`product_selector` → `route_request` → `search_agent`) and shared-state estimate (`room_planner_agent` → `estimate_rooms` reading UI-selected `Sample Matte (Synthetic)` and `Living Room`: `6 L`, `3 containers`, `60 TEST`). Executed prior to the structural reorganization and UI split; no live API call was repeated afterward. |

Re-run local checks:

```powershell
.\.venv\Scripts\python.exe -m pytest tests backend\tests -q
.\.venv\Scripts\python.exe -m compileall -q paint_agent backend legacy\chainlit_ui scripts evals tests
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m evals.run --suite smoke --backend offline
Push-Location frontend; npm test; npm run build; Pop-Location
```

---

## Project Structure

```text
cymbal-paint-agent-main/
├── backend/                        # FastAPI HTTP service
│   ├── api/
│   │   ├── dependencies.py         # Shared request helpers and error sanitization
│   │   └── routes/                 # health.py, sessions.py, catalog.py, planning.py
│   ├── core/                       # config.py (env settings), sessions.py (registry)
│   ├── schemas/                    # chat.py, catalog.py, planning.py
│   ├── services/                   # agent_service.py, local_adk.py, agent_engine.py, report_service.py
│   ├── tests/                      # API, mode-parity, state-sync, and ADK State tests
│   └── main.py                     # FastAPI app factory, CORS, and lifespan
├── paint_agent/                    # Google ADK multi-agent package
│   ├── agents/                     # search_agent, room_planner, coverage_calculator, local_runtime
│   ├── memory/                     # session.py (versioned validation, migration, ADK State adapter)
│   ├── retrieval/                  # contracts, adapters, local_catalog, offline, vertex
│   ├── tools/                      # calculations, planning, session_tools
│   ├── agent.py                    # Required ADK entry point (root_agent)
│   ├── callback_logging.py         # Metadata-only model logging callbacks
│   └── config.py                   # Model, key, catalog, and optional GCP settings
├── frontend/                       # React + TypeScript + Vite two-screen studio
│   └── src/
│       ├── assets/                 # Image/icon asset folders (placeholders pending real imagery)
│       ├── components/             # Header.tsx, ProductCard.tsx
│       ├── features/               # catalog/, chat/, comparison/, budget/, planning/
│       ├── hooks/                  # usePaintStudio.ts (state, API orchestration, screen state)
│       ├── i18n/                   # translations.ts (English LTR / Arabic RTL)
│       ├── services/               # api.ts (typed REST client)
│       ├── styles/                 # styles.css (full-viewport layout and design tokens)
│       ├── types/                  # paint.ts (shared TypeScript contracts)
│       ├── App.tsx                 # Two-screen layout shell
│       └── main.tsx                # Entry point
├── scripts/                        # deploy.py, list_engines.py (Vertex Agent Engine utilities)
├── legacy/
│   └── chainlit_ui/                # Preserved legacy Chainlit UI (app.py, chainlit.md, public/)
├── data/
│   └── synthetic_catalog.json      # Explicitly marked synthetic fixture catalog (TEST currency)
├── evals/                          # Offline mocked contract runner and 10 scenario specs
├── tests/                          # Unit, integration, regression, and eval harness tests
├── docs/                           # Phase 1–6 reports, LOCAL_SETUP.md, MASTER_DEVELOPMENT_PLAN.md
├── Dockerfile                      # Container definition targeting legacy/chainlit_ui/app.py
├── requirements.txt                # Runtime Python dependencies
├── requirements-dev.txt            # Runtime + pytest
├── requirements-lock.txt           # Pinned reproducible environment lockfile
├── run_local.ps1                   # PowerShell launcher for backend + frontend
└── .env.example                    # Placeholder configuration template (no secrets)
```

---

## Limitations

**Verified in this workspace:**
- Local `pytest` suite (89 tests), `compileall`, `pip check`, offline smoke evaluation (3/10 adapter contracts), Vitest frontend suite (6 tests), TypeScript + Vite production build, and headless Edge visual inspection at `1366×768` and `1920×1080`.
- Live `gemini_api` orchestration with `MODEL=gemini-3.5-flash-lite` (2 successful multi-agent turns prior to the directory reorganization and two-screen UI pass; note that `gemini-2.5-flash` returned `404 NOT_FOUND` on the test key and one call encountered a transient `503 UNAVAILABLE` spike from Google's API before succeeding on retry).

**Not verified / current constraints:**
- **Optional cloud modes (`local_adk`, `agent_engine`)** and live Vertex AI Search response normalization have not been executed or verified in this environment (no GCP credentials configured).
- **No deployment executed:** `Dockerfile` (currently configured for the legacy Chainlit UI on port `8080`), `scripts/deploy.py`, and Cloud Run hosting were not built or deployed.
- **Default catalog is synthetic:** `data/synthetic_catalog.json` uses `TEST` currency and is not live commercial inventory until replaced via `LOCAL_CATALOG_PATH`.
- **In-memory session persistence:** Sessions live per backend process and reset on server restart; no authentication, authorization, rate limiting, or public-network hardening is implemented (bind to loopback for local use).
- **PDF typography:** ReportLab uses standard Latin/English fonts; Arabic shaping is not implemented in the exported PDF (the web UI itself supports Arabic RTL).
- **Visual assets:** Product cards currently render CSS two-tone color gradients rather than approved product photography (see [docs/ASSETS_REQUIREMENTS.md](docs/ASSETS_REQUIREMENTS.md)).
- **Evaluation coverage:** Only 3 mocked adapter contracts are executed automatically; 7 of the 10 scenario specs in `evals/scenarios/initial_10.json` are not yet automated against a live agent runner. No latency, token-cost, or model-quality benchmark is claimed.
- **Phase 7** (production packaging, CI/CD, security hardening, and deployment verification) has not been started.

---

## Author & Acknowledgments

**Samah Elmenady** — Generative AI Engineer

[GitHub](https://github.com/samahelmenady) | [LinkedIn](https://www.linkedin.com/in/samah-elmenady-9937182a2/) | [Portfolio](https://samahelmenady.vercel.app/) | [Email](mailto:samahelmenady@gmail.com)

### References & Attribution

- [Google Agent Development Kit (ADK)](https://google.github.io/adk-docs/)
- [Vertex AI Agent Engine](https://cloud.google.com/vertex-ai/generative-ai/docs/agent-engine/overview)
- [Google Skills — Build a Multi-Agent System with ADK](https://www.skills.google/paths/3802/course_templates/1445/labs/629099)
- [Original Reference Implementation (`wkw8402/cymbal-paint-agentt`)](https://github.com/wkw8402/cymbal-paint-agentt)
