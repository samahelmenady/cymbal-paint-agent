# Cymbal Paint Agent — Master Development Plan

## Status and boundaries

Updated after the Phase 6 architecture and integration remediation. The primary
application mode is now real local **Google ADK multi-agent orchestration via
Gemini Developer API (`gemini_api` with `GOOGLE_API_KEY`)** with local
validated catalog retrieval — no Google Cloud project required. Optional Vertex
AI (`local_adk`) and Agent Engine (`agent_engine`) integrations are preserved,
and `offline` mode is strictly for testing/demos (visibly labeled). Phase 7 is
**not started** and requires separate approval. No live model calls,
deployments, commits, or pushes occurred because no API keys or GCP credentials
No live deployments, commits, or pushes occurred. The pre-Phase 2 backup was
moved outside the publishable source tree to `E:\Cymbol\cymbal-paint-agent-backups`.

## Phase dependencies and approval tracker

| Phase | Depends on | Status | Approval |
| --- | --- | --- | --- |
| 1 Audit | None | Complete locally ([report](PHASE_01_REPORT.md)) | Completed |
| 2 Foundation | 1 baseline | Complete locally, 21 tests passed ([report](PHASE_02_REPORT.md)) | Completed |
| 3 Multi-agent | 2 contracts and tools | Complete locally, 46 tests passed ([report](PHASE_03_REPORT.md)) | Completed |
| 4 RAG and memory | 2 contracts, 3 routing design | Complete locally, 77 tests passed; remote retrieval/persistence unverified ([report](PHASE_04_REPORT.md)) | Completed |
| 5 Evaluation | Baseline from 1, 2–4 behavior | Complete locally, 77 tests; three mocked smoke checks, seven scenario specs not executed ([report](PHASE_05_REPORT.md)) | Completed |
| 6 UI & Multi-Agent Integration | 2–4 result and state contracts, 5 checks | Complete & live-verified for `gemini_api` (`gemini-3.5-flash-lite`): 89 Python tests, 6 frontend tests, build, Edge check, and live ADK multi-agent turns passed; Vertex/Agent Engine unverified without GCP creds ([report](PHASE_06_REPORT.md)) | Remediated & Gemini API live-verified; Phase 7 pending approval |
| 7 Operations and docs | 2–6 verified behavior | Planned; not started | Pending separate approval |

## Architecture

```mermaid
flowchart TD
  U[User] --> R[React TypeScript UI]
  R --> F[FastAPI Backend API]
  F --> S[Validated Session State]
  F --> P[Catalog, Compare, Budget, Rooms, What-If & PDF]
  F --> G[Local ADK — Gemini API Mode]
  G --> L[LocalCatalogAdapter]
  F -. optional cloud .-> V[Local ADK — Vertex AI Mode]
  V --> VS[Vertex AI Search]
  F -. optional cloud .-> E[Vertex AI Agent Engine]
  F -. test/demo only .-> O[Offline Synthetic Demo]
  C[Legacy Chainlit UI] -. fallback .-> E
```

The primary UI is React + TypeScript calling FastAPI. All structured endpoints
(catalog browse/search, selection, comparison, budget optimization, room
planning/removal, what-if coats, estimate, PDF report) work across all four
modes with zero `501` mode gates. Chat and UI actions share bidirectional
validated session state in `gemini_api` and `local_adk` modes. AI modes never
return hardcoded demo responses. Setup and keys: [LOCAL_SETUP.md](LOCAL_SETUP.md).

## Phase 4 — RAG & Memory

**Outcome.** Added source-backed structured product records and shared retrieval
result contracts, offline synthetic catalog/mock adapter, bounded Vertex
wrapper, source-safe search instructions, versioned state, product/state
consistency checks, and room isolation logic. Test and cloud limitations are in
[PHASE_04_REPORT.md](PHASE_04_REPORT.md).

**Verification:** 77 tests passed at Phase 4 gate; offline contract smoke: 3
passed, 7 scenarios not executed. Live Vertex response mapping and remote
session persistence remain unverified.

## Phase 5 — Testing & Evaluation

**Outcome.** Retained existing tests, added unit/integration/regression tests,
documented ten scenario specifications, and added an offline smoke runner. No
model performance is claimed. See [PHASE_05_REPORT.md](PHASE_05_REPORT.md) and
[evals/README.md](../evals/README.md).

**Verification:** 77 tests passed at Phase 5 gate. Smoke runs three mocked
adapter contracts; seven scenario scripts remain unexecuted. No equivalent
model-driven baseline exists.

## Phase 6 — React, FastAPI & Real Multi-Agent Integration

**Outcome.** Replaced the offline-only primary design with `gemini_api` mode
(Google ADK + `GOOGLE_API_KEY` + `LocalCatalogAdapter`) as default, preserved
Vertex AI (`local_adk`), `agent_engine`, and `offline` (testing/demo only),
removed all `501` endpoint limitations, added bidirectional ADK ↔ API state
sync, fixed the `ChatPanel` `useEffect` white-screen bug and default CORS for
`127.0.0.1:5173`, fixed session reset on language switch, and wired catalog
search, comparison, budget planning, room deletion, what-if coat preview,
observed agent/tool event pills, and enriched PDF reports. All API keys remain
backend-only.

**Verification:**
- `.venv\Scripts\python.exe -m pytest tests backend\tests -q`: **89 passed, 1 warning** (5.04s).
- `compileall` and `pip check`: passed (`EXIT=0`).
- `frontend> npm test`: **6 passed** (3.05s).
- `frontend> npm run build`: passed (`EXIT=0`, 1587 modules).
- Live backend (`gemini_api`, `MODEL=gemini-3.5-flash-lite`) + headless Edge check on `http://127.0.0.1:5173/`:
  `EXIT=0`, zero console/CORS errors, `Ready when you are`, all panels rendered.
- Live `gemini_api` multi-agent verification: catalog discovery (`product_selector` → `route_request` → `search_agent`) and shared-state estimation (`product_selector` → `route_request` → `transfer_to_agent` → `room_planner_agent` → `estimate_rooms`: 6 L, 3 containers, 60 TEST) both returned `200 OK` after fixing `google.adk.sessions.state.State` compatibility.
- Cloud modes (`local_adk`, `agent_engine`): **not yet verified** — requires GCP credentials.

**Limitations:** Local state is in-memory; default local catalog uses the
labeled synthetic fixture until `LOCAL_CATALOG_PATH` is set; PDF Arabic shaping,
production auth, deployment hardening, and approved product imagery remain
outstanding.

## Phase 7 — Deployment & Operations (not started)

Requires separate authorization. Do not deploy. Planned work remains
packaging/CI/runbooks, logging/privacy review, deployment security, GCP
operational verification, and evidence-based README updates.

## Current local verification commands

Run from the repository root with Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pytest tests backend\tests -q
.\.venv\Scripts\python.exe -m compileall -q paint_agent backend legacy\chainlit_ui scripts evals tests
.\.venv\Scripts\python.exe -m pip check
Push-Location frontend; npm test; npm run build; Pop-Location
```

No Phase 7 or deployment actions are authorized by this tracker update.
