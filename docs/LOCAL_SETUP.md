# Local development setup

## Prerequisites

- Windows 10/11 with PowerShell 7 or Windows PowerShell 5.1.
- Python 3.12 or 3.13 (the existing `.venv` runs 3.13.3).
- Node.js 20 LTS or later and npm.
- Internet access is needed to install packages and to call Gemini API or Google Cloud services in AI modes.

## First-time setup (PowerShell)

Run in the project root:

```powershell
if (-not (Test-Path .\.venv\Scripts\python.exe)) { py -3.13 -m venv .venv }
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env -ErrorAction SilentlyContinue
Set-Location frontend
Copy-Item .env.example .env -ErrorAction SilentlyContinue
npm install
Set-Location ..
```

Keep API keys exclusively in the root `.env` (gitignored) or the backend PowerShell environment. Never put API keys in `frontend/.env` or any `VITE_*` variable.

## Runtime modes and required keys

| Mode (`PAINT_APP_MODE`) | Purpose | Required backend config / keys | GCP required? |
| --- | --- | --- | --- |
| `gemini_api` *(primary default)* | Real local Google ADK multi-agent orchestration with Gemini Developer API and local catalog retrieval | `GOOGLE_API_KEY`, `MODEL` (default `gemini-2.5-flash`), optional `LOCAL_CATALOG_PATH` | **No** |
| `local_adk` *(optional cloud)* | Real local Google ADK orchestration preserving `VertexAiSearchTool` | `GOOGLE_GENAI_USE_VERTEXAI=TRUE`, `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`, `SEARCH_ENGINE_ID`, `MODEL`, and ADC (`gcloud auth application-default login` or `GOOGLE_APPLICATION_CREDENTIALS`) | Yes |
| `agent_engine` *(optional cloud)* | Connects to a deployed Vertex AI Agent Engine instance | `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`, `AGENT_RESOURCE_NAME`, optional `RESOURCES_BUCKET`, and ADC credentials | Yes |
| `offline` *(testing/demo only)* | Deterministic synthetic catalog and scripted demo responses; clearly labeled in UI | None | **No** |

Structured catalog browsing, selection, comparison, room planning, what-if coat preview, budget optimization, estimate calculation, and PDF export are available in **all four modes** (no `501` mode gates).

- In `gemini_api` mode, if `LOCAL_CATALOG_PATH` is blank, the backend loads `data/synthetic_catalog.json` and explicitly marks it synthetic (not live store inventory). Supply a validated JSON file with `"catalog_type": "local_catalog"` to serve your own product catalog.
- In `local_adk` and `agent_engine` modes, live product search inside chat uses Vertex AI Search / Agent Engine. Structured UI endpoints use `LOCAL_CATALOG_PATH` when set, or transparently fall back to the labeled synthetic local fixture so UI tools remain usable without misrepresenting fixture records as live Vertex inventory.
- AI modes (`gemini_api`, `local_adk`, `agent_engine`) **never** return hardcoded demo chatbot responses. When required credentials are missing, `/api/health` reports `agent_ready: false` with a non-secret `reason`, and `/api/sessions/{id}/chat` returns HTTP `503`.

## Start services (PowerShell)

### Option A — Primary mode: Gemini API (`GOOGLE_API_KEY`, no Google Cloud)

One-command launcher:

```powershell
$env:GOOGLE_API_KEY = 'YOUR_GEMINI_API_KEY'
$env:MODEL = 'gemini-2.5-flash'
.\run_local.ps1 -Mode gemini_api
```

Or two separate terminals from the project root:

```powershell
# Terminal 1 — FastAPI backend on 127.0.0.1:8000
$env:PAINT_APP_MODE = 'gemini_api'
$env:GOOGLE_API_KEY = 'YOUR_GEMINI_API_KEY'
$env:GOOGLE_GENAI_USE_VERTEXAI = 'FALSE'
$env:MODEL = 'gemini-2.5-flash'
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

```powershell
# Terminal 2 — React/Vite frontend on 127.0.0.1:5173
Set-Location frontend
npm run dev
```

### Option B — Optional Vertex AI local ADK mode

```powershell
$env:PAINT_APP_MODE = 'local_adk'
$env:GOOGLE_GENAI_USE_VERTEXAI = 'TRUE'
$env:GOOGLE_CLOUD_PROJECT = 'your-project-id'
$env:GOOGLE_CLOUD_LOCATION = 'us-central1'
$env:SEARCH_ENGINE_ID = 'your-search-engine-id'
$env:MODEL = 'gemini-2.5-flash'
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

### Option C — Optional Vertex AI Agent Engine mode

```powershell
$env:PAINT_APP_MODE = 'agent_engine'
$env:GOOGLE_CLOUD_PROJECT = 'your-project-id'
$env:GOOGLE_CLOUD_LOCATION = 'us-central1'
$env:AGENT_RESOURCE_NAME = 'projects/.../locations/.../reasoningEngines/...'
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

### Option D — Offline demo / testing mode only

```powershell
.\run_local.ps1 -Mode offline
```

Open `http://127.0.0.1:5173/` (or `http://localhost:5173/`; both origins are permitted by default `CORS_ORIGINS`). API health is `http://127.0.0.1:8000/api/health`; interactive docs are `http://127.0.0.1:8000/docs`.

## Local catalog JSON format (`LOCAL_CATALOG_PATH`)

```json
{
  "catalog_type": "local_catalog",
  "catalog_version": "1.0.0",
  "products": [
    {
      "product_id": "matte-ivory",
      "name": "Matte Ivory",
      "coverage_rate": 10,
      "container_litres": 2.5,
      "price": 32.0,
      "currency": "USD",
      "source_id": "local-catalog:matte-ivory",
      "source_title": "Owner-supplied catalog",
      "colors": ["white", "cream"]
    }
  ]
}
```

## Tests, checks, and build

```powershell
.\.venv\Scripts\python.exe -m pytest tests backend\tests -q
.\.venv\Scripts\python.exe -m compileall -q paint_agent backend legacy\chainlit_ui scripts evals tests
.\.venv\Scripts\python.exe -m pip check
Set-Location frontend
npm test
npm run build
```

## Legacy Chainlit fallback

The original Chainlit application remains at `legacy/chainlit_ui/app.py` as a fallback requiring `AGENT_RESOURCE_NAME`.

```powershell
.\.venv\Scripts\python.exe -m chainlit run legacy\chainlit_ui\app.py --host 127.0.0.1 --port 8080
```

## Known limitations

- Process-local session state is stored in memory and lost on backend restart.
- No authentication, rate limiting, or public deployment hardening is included; bind locally to loopback only.
- PDF output uses ReportLab standard fonts (English/Latin text only; Arabic shaping is not yet bundled).
- Live Gemini API, Vertex AI Search, and Agent Engine calls require real credentials and are not claimed verified until executed successfully against the live service.
