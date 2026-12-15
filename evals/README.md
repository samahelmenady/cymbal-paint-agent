# Offline evaluation

## Scope and honest interpretation

This harness is deterministic and offline. It does **not** run an LLM, perform
model-driven routing, call GCP, measure latency/tokens, or establish product
inventory quality. `mocked_contract` checks validate application/retrieval
contracts only. Ten conversation scripts are preserved as evaluation
specifications; the offline smoke runner executes only three adapter outcomes.
The remaining seven scenario outcomes are explicitly reported as
`not_executed`, rather than simulated as model performance. No quality,
groundedness, or task-completion metric is inferred from these specifications.

The catalog in `data/synthetic_catalog.json` is synthetic, uses `TEST` currency,
and is not live inventory. Do not compare its values to commercial catalog data.

## Reproducible commands

Run from the project root with the existing environment:

```text
.venv/Scripts/python -m pytest tests -q
.venv/Scripts/python -m evals.run --suite smoke --backend offline
```

The pytest suite contains unit, mocked integration/contract and regression
checks. It blocks external network connections while allowing Windows loopback
sockets required by asyncio. The smoke command emits JSON with passed, failed,
and not-executed counts. It exercises a successful offline lookup, a no-match
lookup, and a declared retrieval-failure contract; it does not orchestrate agent
conversations.

Scenario definitions and expected outcomes are in
`evals/scenarios/initial_10.json`. Those cases cover discovery, no match,
selection, room math, invalid input, multiple rooms, comparison, budget,
revision, and retrieval failure. They specify intended checks but require an
actual agent orchestration runner to claim execution. Expansion beyond ten is
deferred until it represents distinct testable failure modes; each existing
scenario currently covers distinct workflow behavior, and there is no measured
model baseline to justify a larger generated corpus.

## Results at Phase 4 completion

| Evidence | Actual result |
| --- | --- |
| Phase 1 supplied-source baseline | 16 Python files AST-parsed; isolated coverage/state examples recorded in `docs/PHASE_01_REPORT.md`. No automated tests, conversations, quality, latency, or token measurements. |
| Phase 3 pre-Phase-4 suite | 46 passed, reported in `docs/PHASE_03_REPORT.md`. |
| Phase 4 targeted retrieval/state/harness | 26 passed. |
| Phase 4 legacy planning regression | 25 passed. |
| Phase 4 final complete suite | 80 passed; see `docs/PHASE_04_REPORT.md`. |
| Offline smoke evaluation | Three scenarios are run by contract, seven remain specifications; see `docs/PHASE_04_REPORT.md` for exact observed output. |

The original application behavior was not equivalent to an executable end-to-end
baseline: at audit time there was no test harness or deterministic product
catalog, and agent/model routing was not observed. Accordingly no numerical
before/after quality comparison is claimed. Model-driven evaluation and
single-agent comparison require a separately authorized model, fixed model
settings, reviewed catalog fixture, repeated runs, and cost/latency capture.

## Groundedness rubric for future human review

For each actual conversation, reviewers should mark each product/price/coverage
claim as supported by a returned record and source, explicitly unknown, or
unsupported. Record source IDs, selection-state consistency, tool arguments and
outputs, calculation accuracy, task completion, language, run/model/data version,
and failure recovery. Unsupported factual claims fail the groundedness check.
Do not aggregate subjective reviewer scores as deterministic unit-test metrics.

Live GCP/model evaluations are opt-in and are not implemented or run here.
No credentials, live inventory, or model outputs are included in this harness.
