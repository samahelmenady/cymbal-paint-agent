# Phase 06 Report — React Paint Studio & Real Multi-Agent ADK Runtime

## Outcome and scope

Phase 6 delivers the React + TypeScript primary frontend and FastAPI backend
integrating real local **Google ADK multi-agent orchestration via Gemini API
(`GOOGLE_API_KEY`)** as the primary default mode, while preserving Vertex AI
Search (`local_adk`), Vertex AI Agent Engine (`agent_engine`), offline demo
(`offline`), and the legacy Chainlit UI (`chainlit_ui/app.py`).

All existing agents (`product_selector`, `search_agent`, `room_planner_agent`,
`coverage_calculator_agent`), tools, state validation contracts, and tests are
preserved. No deployment, commit, push, or Phase 7 work was performed. Live
Gemini API verification subsequently succeeded with a user-supplied
`GOOGLE_API_KEY` using `MODEL=gemini-3.5-flash-lite` (Vertex AI and Agent
Engine remain unverified without GCP credentials). The backup at
`backups/pre_phase_02` remains untouched.

## Architecture and runtime fixes

### 1. Primary Gemini API mode (`PAINT_APP_MODE=gemini_api`)
- Added `paint_agent/local_runtime.py`:
  - `GeminiApiModel` subclasses `google.adk.models.google_llm.Gemini` and binds
    `google.genai.Client(vertexai=False, api_key=...)` using backend-only
    `GOOGLE_API_KEY` without mutating global Vertex env flags or exposing keys.
  - `verify_model_compatibility` validates `MODEL` (default `gemini-2.5-flash`)
    against `google.adk.models.registry.LLMRegistry` (`google-adk 1.17.0`,
    `google-genai 1.75.0`).
  - `build_gemini_api_root_agent` constructs the full hierarchical topology
    (`product_selector` → `search_agent`, `room_planner_agent` →
    `coverage_calculator_agent`), reusing the existing instructions, callbacks,
    and deterministic tools while keeping `paint_agent/agent.py` (Vertex AI)
    unmutated.
- Added `paint_agent/retrieval/local_catalog.py`:
  - `LocalCatalogAdapter` loads either an owner-supplied `LOCAL_CATALOG_PATH`
    JSON (`catalog_type: "local_catalog"`, `synthetic: false`) or defaults to
    `data/synthetic_catalog.json` (`synthetic: true`, explicitly labeled).
  - Supports `list_all`, `get_by_id`, and tokenized search across product name,
    ID, and colors (also added color matching to `OfflineCatalogAdapter`).
  - Exposed to Gemini ADK via the `search_catalog` tool returning validated
    `ProductRecord` dicts and catalog metadata.

### 2. Optional cloud modes & offline demo mode
- **`local_adk`**: preserves `paint_agent.agent.root_agent` with
  `VertexAiSearchTool`; requires `GOOGLE_CLOUD_PROJECT`, `SEARCH_ENGINE_ID`,
  and ADC credentials.
- **`agent_engine`**: preserves `AgentEngineClient` (`async_stream_query`);
  requires `GOOGLE_CLOUD_PROJECT` and `AGENT_RESOURCE_NAME`.
- **`offline`**: strictly for testing and demonstrations, visibly labeled
  `Synthetic offline demo`.
- AI modes (`gemini_api`, `local_adk`, `agent_engine`) **never** return
  hardcoded chatbot responses. Missing configuration reports
  `agent_ready: false` in `/api/health` and returns HTTP `503` on `/chat`.
- Upstream error strings are sanitized to redact `GOOGLE_API_KEY` if present.

### 3. Shared validated session state & removal of `501` limitations
- Added bidirectional ADK ↔ API state synchronization in
  `backend/services/local_adk.py`:
  - UI actions (`products/select`, `rooms`, `DELETE /rooms/{name}`) validate
    against `paint_agent/state/session.py` and append `EventActions(state_delta=...)`
    to `InMemorySessionService`.
  - Chat turns sync any updated `APP_STATE_KEYS` back from ADK after
    validation and return `selected_product`, `rooms`, `estimate`, and any
    `search_catalog` products returned during the turn.
- Added `remove_room` in `paint_agent/planning.py`.
- Fixed ADK `State` compatibility in `paint_agent/state/session.py` and
  `paint_agent/planning.py`: Google ADK passes `google.adk.sessions.state.State`
  (which exposes `.to_dict()`, not `dict`/`Mapping`), so `_as_dict` ensures
  `validate_session_state`, `select_product_state`, `migrate_state`, and
  `what_if_coats` read live ADK state accurately.
- Enabled all REST endpoints across all four runtime modes (zero `501` mode
  gates):
  - `GET /api/products?q=...&limit=...`
  - `POST /api/sessions/{id}/products/select`
  - `POST /api/sessions/{id}/compare` (reusing `compare_products`)
  - `POST /api/sessions/{id}/budget` (reusing `optimize_budget`)
  - `POST /api/sessions/{id}/rooms`
  - `DELETE /api/sessions/{id}/rooms/{room_name}`
  - `POST /api/sessions/{id}/rooms/what-if` (non-mutating `what_if_coats`)
  - `GET /api/sessions/{id}/estimate`
  - `GET /api/sessions/{id}/report.pdf` (enriched with mode, catalog source,
    selected product details, per-room breakdown, and synthetic notice)
- Fixed default `CORS_ORIGINS` in `backend/core/config.py` to include both
  `http://localhost:5173` and `http://127.0.0.1:5173`.

### 4. Frontend fixes and full feature wiring
- Fixed the white-screen crash in `frontend/src/components/ChatPanel.tsx`:
  wrapped `endRef.current?.scrollIntoView?.(...)` in a block body so
  `useEffect` does not implicitly return a non-function value
  (`Uncaught TypeError: destroy is not a function` in Edge/Chromium).
- Fixed locale toggle recreating the backend session in `frontend/src/App.tsx`
  by decoupling `useEffect` from `t` via `localeRef`.
- Added `ComparisonPanel.tsx`, `BudgetPanel.tsx`, catalog search bar, palette
  color filtering across modes, room deletion, non-mutating what-if coat
  preview, observed agent/tool event pills, explicit mode/model badge,
  synthetic fixture disclosure badge, and honest unconfigured-key alert.
- Kept API keys exclusively in the backend environment (no keys in `VITE_*` or
  frontend source).

## Verification results (exact)

| Command / Check | Result |
| --- | --- |
| `.venv\Scripts\python.exe -m pytest tests backend\tests -q` | **89 passed, 1 warning** (Starlette `BlockingPortal` deprecation) in 5.04s (77 original project tests + 5 original API tests + 7 new tests including ADK `State` wrapper compatibility). |
| `.venv\Scripts\python.exe -m compileall -q paint_agent backend chainlit_ui evals tests` | Passed (`EXIT=0`). |
| `.venv\Scripts\python.exe -m pip check` | `No broken requirements found.` (`EXIT=0`). |
| `frontend> npm test` | **6 passed** (1 test file, Vitest 5.1.2) in 3.05s (includes `afterEach(cleanup)` isolation, compare/budget, chat state sync, Arabic toggle preserving session, and unconfigured Gemini banner). |
| `frontend> npm run build` | Passed (`EXIT=0`): `tsc -b` + Vite 6.4.6 (`1587 modules transformed`). |
| Live backend (`gemini_api` with `MODEL=gemini-3.5-flash-lite`) | `GET /api/health` returned `agent_ready: true`, `key_configured: true`; all structured endpoints (`products`, `select`, `rooms`, `what-if`, `compare`, `budget`, `report.pdf`) returned `200 OK`. *(Initial test with `gemini-2.5-flash` returned `404 NOT_FOUND` for new API users; switched local `.env` to `gemini-3.5-flash-lite`.)* |
| Live Gemini API multi-agent chat verification | **Verified (2 live turns passed):** catalog discovery ran `product_selector` → `route_request` → `search_agent` returning grounded catalog specs; shared-state estimation ran `product_selector` → `route_request` → `transfer_to_agent` → `room_planner_agent` → `estimate_rooms` reading UI-selected `Sample Matte (Synthetic)` and `Living Room` (6 L, 3 containers, 60 TEST). *(One intermediate call hit a transient Gemini `503 UNAVAILABLE` high-demand spike before succeeding on retry.)* |
| Headless Microsoft Edge check on `http://127.0.0.1:5173/` against ready `gemini_api` backend | `EXIT=0`, zero console/React/CORS errors, rendered `app-shell`, `gemini-3.5-flash-lite`, `Ready when you are`, and no missing-key warning. |
| Cloud modes (`local_adk` / `agent_engine`) | **NOT verified** — GCP credentials (`GOOGLE_CLOUD_PROJECT`, `SEARCH_ENGINE_ID`, `AGENT_RESOURCE_NAME`) are not configured. |

## Required API keys and external configuration

- **`gemini_api` (primary default, no GCP):**
  - Required: `GOOGLE_API_KEY` (backend `.env` or environment only).
  - Configurable: `MODEL` (default `gemini-2.5-flash`), `LOCAL_CATALOG_PATH`
    (optional real local JSON catalog; defaults to labeled synthetic fixture).
- **`local_adk` (optional Vertex AI):**
  - Required: `GOOGLE_GENAI_USE_VERTEXAI=TRUE`, `GOOGLE_CLOUD_PROJECT`,
    `GOOGLE_CLOUD_LOCATION`, `SEARCH_ENGINE_ID`, `MODEL`, and ADC credentials.
- **`agent_engine` (optional deployed cloud runtime):**
  - Required: `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`,
    `AGENT_RESOURCE_NAME`, optional `RESOURCES_BUCKET`, and ADC credentials.
- **`offline` (testing/demo only):** none required.

## Remaining limitations

- Live model responses (Gemini Developer API, Vertex AI Search, Agent Engine)
  have not been verified against real credentials.
- Default local catalog remains `data/synthetic_catalog.json` until an
  owner-supplied `LOCAL_CATALOG_PATH` catalog JSON is provided.
- Session state is in-memory per backend process and lost on restart.
- ReportLab PDF output uses standard Latin/English fonts (no Arabic shaping).
- No auth, rate limiting, or production deployment hardening (keep bound to
  loopback during local development).
- Phase 7 has not been started.

## Files added/changed

- Added: `paint_agent/local_runtime.py`, `paint_agent/retrieval/local_catalog.py`,
  `backend/tests/test_modes_and_features.py`,
  `frontend/src/components/ComparisonPanel.tsx`,
  `frontend/src/components/BudgetPanel.tsx`.
- Updated: `paint_agent/config.py`, `paint_agent/planning.py`,
  `paint_agent/retrieval/offline.py`, `paint_agent/retrieval/__init__.py`,
  `backend/core/config.py`, `backend/main.py`, `backend/api/schemas.py`,
  `backend/api/routes.py`, `backend/services/local_adk.py`,
  `backend/services/agent_engine.py`, `backend/services/agent_service.py`,
  `frontend/src/lib/api.ts`, `frontend/src/i18n/translations.ts`,
  `frontend/src/components/ProductCard.tsx`,
  `frontend/src/components/RoomPlanner.tsx`,
  `frontend/src/components/ChatPanel.tsx`, `frontend/src/App.tsx`,
  `frontend/src/styles.css`, `frontend/src/App.test.tsx`, `.env.example`,
  `run_local.ps1`, `docs/LOCAL_SETUP.md`, `docs/PHASE_06_REPORT.md`,
  `docs/MASTER_DEVELOPMENT_PLAN.md`.

## Phase gate

Phase 6 architecture remediation, backend/frontend integration, ADK `State`
compatibility fix, regression/integration tests, production build, live loopback
browser check, and live `gemini_api` (`gemini-3.5-flash-lite`) multi-agent
verification are complete. Vertex AI / Agent Engine remain opt-in and unverified
without GCP credentials. Phase 7 is **not started** and requires separate
approval.
