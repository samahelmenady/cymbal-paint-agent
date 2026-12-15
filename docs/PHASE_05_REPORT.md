# Phase 05 Report — Testing & Evaluation

## Outcome and scope

Phase 5 added reproducible scenario definitions and an offline evaluation
runner, retained the existing tests and extended them with retrieval, state,
integration, and regression coverage. No model or cloud evaluation was run. No
simulated metric is presented as model performance. The original backup under
`backups/pre_phase_02` remains unchanged. No dependencies were installed.

## Test organization and coverage

- Existing `tests/test_foundation.py` and `tests/test_planning.py` continue to
  cover calculations, state tools, ADK schemas/topology, routing contracts,
  deterministic planning, comparison, budgets and colors.
- `tests/test_retrieval.py` covers record validation, empty/invalid/mixed results,
  mock failures and limits, Vertex wrapper timeouts/retries, and synthetic
  catalog loading/search.
- `tests/test_state.py` covers selection consistency, failed atomic updates,
  migration/reset, malformed room state, user state isolation, and room updates.
- `tests/integration/test_retrieval_contract.py` uses only local fixture
  adapters to check parity and disallow selection without verified price.
- `tests/test_regression_phase4.py` exercises no-match/no-selection, product
  update association, and invalid selection preserving state.
- `tests/test_evaluation_harness.py` validates the ten scripts and labels
  harness output as mocked contract evaluation, not model routing.
- `evals/scenarios/initial_10.json` contains all ten initial scripts from the
  master plan: discovery, no match, selection, room estimate, invalid
  dimensions, multi-room, comparison, budget, revision, and retrieval failure.

The scripts are executable specifications, not ten executed conversations.
The smoke runner runs three adapter contract outcomes (discovery, no match,
and a declared retrieval-failure contract); the other seven explicitly report
`not_executed`. Expansion to 50–100 cases was deferred because there is no
orchestration runner or measured model baseline to support meaningful
conversation cases. The initial ten remain distinct workflow specs; generating
more would create fixtures without execution evidence.

## Exact verification results

Executed from the project root, using the existing `.venv/Scripts/python`:

| Command | Result |
| --- | --- |
| `.venv/Scripts/python -m pytest tests -q` | **77 passed in 0.22s** |
| `.venv/Scripts/python -m evals.run --suite smoke --backend offline` | Exit 0; **3 passed, 0 failed, 7 not executed**; evaluation type `mocked_contract`; `model_routing_evaluated: false` |
| `.venv/Scripts/python -m compileall -q paint_agent chainlit_ui evals tests` | Passed |
| `.venv/Scripts/python -m pip check` | `No broken requirements found.` |

The project had 46 passing tests at the Phase 3 gate. The final count of 77
preserves the previous suites and adds 31 passing tests. No test was removed.
An interim full-suite run exposed an adapter round-trip expectation that
incorrectly discarded the synthetic marker; the test was corrected to compare
contract records including provenance. The final full-suite run passed.

The attempted whole-tree AST one-liner timed out because recursive discovery
included `.venv`; it produced no output and is not counted as a successful
check. Scoped `compileall` passed for application, UI, evaluation, and tests.

## Baseline comparison and limitations

Phase 1 preserved source-level baseline observations but had no test suite,
conversation runner, model outputs, live catalog, or recorded routing. Phase 3
reported 46 deterministic/mock tests. The upgraded local suite now reports 77
passing tests. Those counts describe different test inventories and are not a
comparative product-quality metric.

No equivalent original-baseline versus upgraded model conversation was
possible without an authorized model and catalog. No single-agent tool-calling
baseline was implemented or run. Routing behavior is tested through deterministic
route contracts and ADK declarations, not model decisions. No actual task
completion, model groundedness, answer quality, latency, token use, cost,
variance, or cloud retrieval measurement is claimed. Subjective groundedness
review guidance is in `evals/README.md`; live checks remain opt-in and were not
implemented or run.

## Commands and reproducibility

See `evals/README.md` for commands, fixture descriptions, groundedness rubric,
measurement boundaries, and scenario execution status. Synthetic fixture data
lives in `data/synthetic_catalog.json` and uses TEST currency. The pytest
network guard prevents external connections while permitting local loopback
required by Windows asyncio.

## Phase 5 completion and remaining blockers

Automated unit, integration, and regression coverage passes locally, and all ten
initial scripted conversation specifications are recorded. The smoke runner
proves offline adapter contracts only. Actual Vertex SDK normalization, ADK
session persistence, model-driven routing, scenario orchestration, comparative
model evaluation, and live metrics remain blocked on authorized fixtures,
credentials/model access, and appropriate explicit approval. Seven scenario
specifications remain not executed. No Phase 6 work was started.
