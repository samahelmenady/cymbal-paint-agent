"""Deterministic fixture evaluation; this runner does not invoke an LLM."""
import argparse
import json
from pathlib import Path

from paint_agent.retrieval import OfflineCatalogAdapter

SCENARIO_PATH = Path(__file__).resolve().parent / "scenarios" / "initial_10.json"


def load_scenarios(path: str | Path = SCENARIO_PATH):
    suite = json.loads(Path(path).read_text(encoding="utf-8"))
    if suite.get("evaluation_mode") != "mocked_contract_only":
        raise ValueError("Scenario suite must declare mocked_contract_only")
    cases = suite.get("scenarios")
    if not isinstance(cases, list):
        raise ValueError("Scenarios must be a list")
    return cases


def evaluate_scenario(scenario: dict, output: dict):
    expected = scenario["expected"]
    mismatches = [key for key, value in expected.items() if output.get(key) != value]
    return {"id": scenario["id"], "passed": not mismatches, "mismatches": mismatches,
            "evaluation_type": "mocked_contract", "model_routing_evaluated": False}


def run_smoke():
    adapter = OfflineCatalogAdapter()
    outputs = {
        "01_discovery": {"adapter_status": adapter.search("Sample").status,
                          "requires_sources": True, "unsupported_prices": False},
        "02_no_match": {"adapter_status": adapter.search("Exterior Ultra").status,
                        "selection_unchanged": True},
        "10_retrieval_failure": {"adapter_status": "error", "selection_unchanged": True,
                                  "unsupported_claims": False},
    }
    results = []
    for scenario in load_scenarios():
        output = outputs.get(scenario["id"])
        if output is None:
            results.append({"id": scenario["id"], "passed": None,
                            "status": "not_executed", "evaluation_type": "specification_only",
                            "model_routing_evaluated": False})
        else:
            results.append(evaluate_scenario(scenario, output))
    return {"suite": "smoke", "evaluation_type": "mocked_contract",
            "model_routing_evaluated": False, "results": results,
            "passed": sum(result.get("passed") is True for result in results),
            "failed": sum(result.get("passed") is False for result in results),
            "not_executed": sum(result.get("passed") is None for result in results)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=("smoke",), default="smoke")
    parser.add_argument("--backend", choices=("offline",), default="offline")
    args = parser.parse_args()
    report = run_smoke()
    report["backend"] = args.backend
    print(json.dumps(report, indent=2))
    return 1 if report["failed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
