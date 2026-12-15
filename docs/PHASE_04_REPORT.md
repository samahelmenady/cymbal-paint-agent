# Phase 04 Report — RAG & Memory

## Outcome and scope

Phase 4 completed locally before Phase 5 work began. No live model, Vertex AI,
GCP, Agent Engine, deployment, or external network call was made. The original
source backup at `backups/pre_phase_02` was left untouched. No new dependencies
were installed. Work and validation used the existing `.venv` on Windows,
Python 3.13.3.

## Implemented

- Added validated `ProductRecord` and `RetrievalResult` contracts. Records require
  stable IDs, names, and source IDs; optional numeric fields are range checked,
  price requires both currency and container size, links must be HTTPS, and
  optional freshness timestamps must be ISO-formatted. Missing coverage/price
  remain explicitly unknown. Mixed valid/invalid results preserve valid records
  and return invalid-record diagnostics.
- Added a common retrieval result contract, deterministic mock adapter, and a
  bounded Vertex adapter wrapper with query/limit validation, timeout handling,
  bounded retries for transient exceptions, and explicit empty/error states.
  SDK invocation is injected because the installed ADK version's runtime tool
  calling/response normalization has not been verified against authorized
  Vertex fixtures. `build_vertex_adapter` is a callable wrapper and is not yet
  wired into the agent's model-mediated `AgentTool` path.
- Added a versioned synthetic catalog, clearly labeled as synthetic and not
  live inventory, plus an offline search adapter. No synthetic values can be
  described as live inventory.
- Updated search-agent instructions to treat retrieval as untrusted data, avoid
  unsupported product, coverage, container, price, currency, and inventory
  claims, identify sources, mark missing data unknown, and report no-match and
  retrieval-failure outcomes safely.
- Added state schema versioning, migration/reset helpers, atomic sourced-product
  selection, consistency checks across `SELECTED_PAINT`, `COVERAGE_RATE`,
  `PRICE`, and the associated selected record, plus room-state validation.
  Product changes preserve room entries and update all selected-product fields
  together. Room planner updates validate candidate session state before
  applying it. Cost calculations now use a selected record's known container
  size (falling back to the existing 2.5 L assumption only when unavailable),
  and carry currency/source identifiers into results.
- Preserved root/search/planner/calculator agent topology and existing Vertex
  search-tool construction. Existing selection call contract now expects a
  complete sourced record; ungrounded name/number-only selections are rejected.
- Added retrieval, state, integration, and baseline regression tests.

## Phase 4 verification

Commands ran from the project root with `.venv/Scripts/python`:

| Command | Result |
| --- | --- |
| `.venv/Scripts/python -m pytest tests/test_retrieval.py tests/test_state.py tests/test_evaluation_harness.py -q` | 26 passed in 0.19s |
| `.venv/Scripts/python -m pytest tests/test_planning.py -q` | 25 passed in 0.24s |
| `.venv/Scripts/python -m pytest tests -q` | 77 passed in 0.22s at the Phase 4 gate |
| `.venv/Scripts/python -m evals.run --suite smoke --backend offline` | Exit 0; 3 mocked contract checks passed, 0 failed, 7 scenario specifications not executed. No model routing evaluated. |
| `.venv/Scripts/python -m compileall -q paint_agent chainlit_ui evals tests` | Passed |
| `.venv/Scripts/python -m pip check` | `No broken requirements found.` |

There was one interim smoke failure because discovery queried a term absent
from the deliberately small offline fixture; the runner was corrected to query
an included product. The final recorded run passed as shown above.

The whole-tree ad-hoc AST parsing attempt timed out while recursively scanning
`.venv`; it produced no result. `compileall` over application, evaluation, and
test source directories passed. No claim of whole-environment AST parsing is
made.

## Limitations and blockers

- Live Vertex retrieval remains unverified: no authorized response fixture was
  available. Adapter consumers must normalize SDK-specific results to mappings
  matching `ProductRecord`; actual SDK response grounding and tool calling need
  a later opt-in integration check.
- Agent Engine/ADK persistence, resumed sessions, state isolation across actual
  service sessions, retention/deletion, and cross-process durability were not
  exercised. The implementation relies on ADK session-scoped `ToolContext.state`
  and adds no separate persistence backend.
- Existing tests use mock state objects; ADK tool schema/invocation tests from
  Phase 3 remain, but the full agent routing path does not run with a model.
- UI source rendering of citations has not changed (Phase 6 scope); grounding
  instructions and source fields are present at retrieval/tool level.
- Session state version 1 migrates unversioned state by adding the schema marker
  and room mapping. Unsupported future schema versions fail closed. No deployed
  data migration was possible to verify.
- Offline smoke is a mocked adapter/contract test, not agent conversation
  execution. Seven of the ten scripts remain executable specifications only.

## Phase 4 gate

Phase 4 work and targeted/full local checks are complete. The exact final suite
at the Phase 4 gate was **77 passed**. Phase 5 began only after that verification.
No Phase 6 work was started.
