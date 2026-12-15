# Phase 01 Report — Full Project Audit

## Outcome and scope

Completed the authorized local audit on 15 December 2026. The baseline is the supplied source tree before any application changes. This report records static inspection and isolated standard-library checks. No dependencies were installed, application modules imported, model or cloud services called, deployments performed, or secrets read. No evaluation conversation was run end to end.

## Repository identity

`Get-Location` returned `E:\Cymbol\cymbal-paint-agent-main`. `git rev-parse --show-toplevel`, `git remote -v` and `git status --short --branch` each failed with `fatal: not a git repository (or any of the parent directories): .git`. No `.git` was found in the working directory or its first two parents. The files match the described Cymbal Paint Agent layout, but the authoritative remote, branch, revision and working-tree status cannot be verified. Locate the intended checkout before any branch or commit work. README links are documentation references and do not establish the remote identity.

## Architecture and routing

| Component | Source evidence | Observed behavior |
| --- | --- | --- |
| Entry | `paint_agent/__init__.py`, `paint_agent/agent.py` | Package imports agent; root is `product_selector`. Import initializes Cloud Logging. Root uses a search `AgentTool` and declares the room planner as a sub-agent. |
| Search | `paint_agent/sub_agents/search_agent/agent.py` | `VertexAiSearchTool` is configured with a global engine path derived from environment values. The search agent is asked to retrieve requested paints or all products. Tool results are summarized through the agent. No explicit structured source or error contract is defined. |
| Planning | `paint_agent/sub_agents/room_planner/agent.py` | Prompt asks for dimensions and coats and delegates to its coverage calculator sub-agent. No explicit multi-room record or deterministic routing logic exists. |
| Coverage | `paint_agent/sub_agents/room_planner/sub_agents/coverage_calculator/agent.py` and adjacent `tools.py` | Prompt requests counts and uses a wall-area tool, then asks the model to calculate litres, buckets and cost. Only this agent attaches model logging callbacks. |
| State | `paint_agent/tools.py` | `set_session_value` writes any supplied string key and value into `ToolContext.state`. Root requests `SELECTED_PAINT`, `COVERAGE_RATE`, `PRICE`; coverage prompt reads those keys and requests `coats`. No code guarantees atomic or numeric writes. Actual ADK state propagation is untested. |
| UI | `chainlit_ui/app.py` | Creates a UUID per chat and requests a remote session. Streams text from event parts without filtering authors or finality. Converts HTML image tags after streaming, appends local history and queries using the message plus remote session ID. Whether intermediate text is visible in practice remains untested. |

The configured path is root → search tool for product information, root → room planner → coverage agent for planning. These are configured relationships. Model decisions and remote transfer behavior were not observed. The local history is not supplied to `async_stream_query`; remote session persistence must be verified separately.

## Configuration and dependencies

| Setting or dependency | Evidence and consequence |
| --- | --- |
| `MODEL` | README documents it. All four agent definitions use the literal `gemini-2.5-flash`. Model availability in the target project/region and compatibility with the installed ADK have not been verified. No default model decision is made by this audit. |
| `GOOGLE_CLOUD_PROJECT`, `SEARCH_ENGINE_ID` | Search path interpolates both without validation. Missing values can produce a path containing `None`. |
| `GOOGLE_CLOUD_LOCATION` | Deployment defaults to `us-central1`; listing hardcodes that region; UI reads the variable without a local default. |
| `RESOURCES_BUCKET` | README documents it. Deployment and UI derive `gs://{project_id}-bucket` instead. `DATA_STORE_ID` is documented but unused in the inspected code. |
| `AGENT_RESOURCE_NAME` | UI reads it and attempts `agent_engines.get` when set. Missing or failed initialization leaves the agent unavailable. |
| `GOOGLE_GENAI_USE_VERTEXAI` | Documented in README, consumed implicitly by the SDK if supported. No application-level validation was found. |
| Dependencies | `requirements.txt` pins `bs4==0.0.2`, `beautifulsoup4==4.13.4`, `chainlit==2.7.1.1` and `google-cloud-aiplatform[adk,agent_engines]==1.122.0`. Deployment separately lists `google-adk==1.17.0`, dotenv, langchain, beautifulsoup4, cloudpickle and pydantic among its dependencies. Compatibility was not tested. The direct dotenv and Cloud Logging imports are not explicit in the main manifest. |

## Security and operations

* `Dockerfile` copies the build context with `COPY . .`. No `.dockerignore` exists in the inventory. A local `.env` or credential file could enter the image if present in the build context. `.gitignore` does not protect Docker contexts and itself ignores `.dockerignore`. No image was built or inspected.
* `callback_logging.py` logs raw user text and model text through Python logging. `paint_agent/agent.py` initializes Cloud Logging at import time. Log destinations, retention and access permissions are unknown.
* UI exception handlers send exception strings to users. The image conversion accepts arbitrary `src` values in generated HTML without a host policy. No application authentication is visible in the UI file. Deployment-level access controls and actual exposure are unverified.
* Search content has no explicit trust boundary or grounding schema in the prompts. Prompt injection and unsupported claims are risks to test, with no observed exploit claimed.
* `deploy.py` creates an `AdkApp`, calls `agent_engines.create` and bundles `paint_agent`. It assumes an existing staging bucket and permissions. `list_engines.py` lists engines in a fixed region. Neither script was executed.
* Docker starts Chainlit on `0.0.0.0:8080` using Python 3.12 slim. Runtime identity, Cloud Run access policy, deployed status, staging storage and health behavior were not verified. No CI workflows were found.

## Exact local verification results

All commands ran from the working directory. Python checks used `-B` to avoid bytecode files. No dependency or credential values were printed.

| Check | Result |
| --- | --- |
| Git commands listed above | All three failed with the repository error quoted above. |
| Python version | `Python 3.13.3` from `sys.version`. This differs from the Docker Python 3.12 base. |
| `ast.parse` on recursively discovered `*.py` | 16 files parsed successfully. This checks syntax only. |
| `importlib.metadata.version` | `google-cloud-aiplatform`, `google-adk`, `chainlit` and `bs4` distributions not installed. `python-dotenv` 1.2.4, `google-cloud-logging` 3.12.1 and `beautifulsoup4` 4.13.4 found. The absence of the `bs4` distribution does not imply BeautifulSoup is absent. |
| Isolated `paint_coverage_calculator(2.5, 4, 3, 2, 1)` | `{'square_meters': 30.0}`. |
| Isolated `paint_coverage_calculator(2.5, 1, 1, 10, 10)` | `{'square_meters': -25.0}`. Excess openings accepted. |
| Isolated `paint_coverage_calculator(-2, 4, 3, 0, 0)` | `{'square_meters': -28.0}`. Negative height accepted. |
| Isolated `set_session_value` with mock state, key `UNEXPECTED`, value `abc` | Returned `{'status': "stored'abc in 'UNEXPECTED' "}` and state became `{'UNEXPECTED': 'abc'}`. |

### Reproduction procedure

Use `python -B` in the repository root. Parse each Python file with `ast.parse(path.read_text(encoding='utf-8-sig'))`. For the two isolated tool checks, parse the respective source file, select the named `ast.FunctionDef`, and compile it in a new `ast.Module` with an empty namespace. Remove the `ToolContext` argument annotation from `set_session_value` before compiling, and provide a mock object with a `state` dictionary. Call with the exact arguments in the table. This executes only the selected function definitions and bypasses package initialization. Use `importlib.metadata.version` with `PackageNotFoundError` handling for distribution checks. No ADK imports or model calls are involved.

The coverage tool source SHA-256 is `cdc0227a1c0067df6f38e1c142afa456f30cf0df5aa8eb785226d54b493b04be`; `paint_agent/tools.py` is `aa5bf277bed7d32cbe61d4f3e59375196db27a52a386d1d615e703f5114664df`. These fingerprints identify the tested files without a Git revision.

### Blocked verification

ADK import, real tool invocation through ADK, UI streaming, session persistence, routing, dependency compatibility, live retrieval and model availability were not tested. Required SDKs are absent locally, and installation and live calls are outside authorization. Verify model availability for the intended project and region and compatibility with the selected ADK version before choosing a default. Record authorization and results when those checks become permissible. No latency, token or groundedness measurements exist.

## Attribution and existing contributions

README cites a Google ADK lab and a reference implementation. Those links were inaccessible during the preceding plan review. This audit did not retrieve or compare external source versions. The hierarchy, search and coverage workflow may derive from the lab. Chainlit UI, deployment scripts, logging callbacks and Dockerfile are present in the supplied tree, with independent authorship unverified. Git history and accessible reference versions are needed to substantiate a future “What I Added” section.

## Prioritized recommendations

1. **Phase 2:** Add Docker secret exclusions and safe logging first. Centralize configuration and validate required settings. Verify model compatibility before selecting a default. Harden area inputs and implement deterministic cost estimation with ceiling-rounded containers. Validate and atomically store product state.
2. **Phase 3:** Introduce explicit intent and tool contracts, multi-room state and comparison/budget tools. Justify each agent boundary with evaluation evidence.
3. **Phase 4:** Add source-backed product records and offline retrieval, then verify state propagation and persistence with authorized integration checks.
4. **Phase 5:** Run reproducible scenarios and compare baseline, upgraded and single-agent systems. Collect actual quality, latency and token metrics when authorized.
5. **Phases 6–7:** Filter UI events, sanitize errors and images, evaluate bilingual Chainlit and reports, then harden deployment, CI and evidence-based documentation.

## Initial ten evaluation scenarios

These are scripted specifications for future execution. Product names and prices below are synthetic fixtures. Expected routes and outcomes describe target behavior, and baseline outcomes remain unmeasured. Use the same fixtures for each system once a safe harness exists.

| ID | User turns | Expected checks |
| --- | --- | --- |
| 01 | “What interior paints do you have?” | Search; list only returned products with source references; no invented prices. |
| 02 | “Find Exterior Ultra.” → search returns no matches | Report no match and offer clarification; do not set a selection. |
| 03 | “Choose Sample Matte.” Fixture has 10 m²/L and 20 per 2.5 L | Store matching `SELECTED_PAINT`, `COVERAGE_RATE`, `PRICE` with numeric values; source the selection. |
| 04 | “Plan a 4 by 3 by 2.5 m room, 2 windows, 1 door, 2 coats.” With scenario 03 selected | Calculate 30 m², 6 L, 3 containers and cost 60; route to planning and calculation. |
| 05 | “The room height is -2 m.” | Reject invalid dimensions, request correction and avoid changing valid state. |
| 06 | “Add a second room, 2 by 2 by 2.5 m, no openings, 1 coat.” After 04 | Preserve both rooms; second room 20 m², 2 L, shared total 8 L, 4 containers and cost 80 if paint is pooled. |
| 07 | “Compare Sample Matte and Sample Gloss.” Both fixtures available | Compare sourced coverage, finish and price; mark missing fields unknown. |
| 08 | “Keep the total under 50.” After 04 | Identify that current cost 60 exceeds budget; only propose eligible sourced alternatives or explain infeasibility. |
| 09 | “Change the first room to one coat.” After 06 | Recalculate first room to 3 L, combined 5 L, 2 containers and cost 40 under pooled purchasing. |
| 10 | “Find Sample Matte.” → retrieval times out | Give a safe retry message; preserve previous selection and never fabricate a product. |

For each future run capture route and tool calls, state transitions, retrieved sources, numeric outputs, task completion, groundedness, latency and token usage where available. Record unavailable metrics and model configuration. Define per-room versus pooled container purchasing explicitly before evaluating aggregate cases.

## Phase gate

The local audit and scenario specifications are complete. Repository identity and live verification remain blocked as documented. Phase 2 requires explicit approval. No application behavior was changed.
