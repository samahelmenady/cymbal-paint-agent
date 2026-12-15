import json

from evals.run import evaluate_scenario, load_scenarios


def test_all_initial_scenarios_have_checkable_expectations():
    scenarios = load_scenarios()
    assert len(scenarios) == 10
    assert len({case["id"] for case in scenarios}) == 10
    assert all(case["turns"] and case["expected"] for case in scenarios)


def test_mocked_orchestration_evaluation_is_not_model_routing():
    scenario = {"id": "unit-01", "turns": ["find matte"],
                "expected": {"adapter_status": "ok", "selected_product_id": "sample-matte"}}
    output = {"adapter_status": "ok", "selected_product_id": "sample-matte"}
    result = evaluate_scenario(scenario, output)
    assert result["passed"]
    assert result["evaluation_type"] == "mocked_contract"
    assert result["model_routing_evaluated"] is False


def test_failed_scenario_reports_mismatch():
    scenario = {"id": "unit-02", "turns": ["find unknown"],
                "expected": {"adapter_status": "empty"}}
    result = evaluate_scenario(scenario, {"adapter_status": "error"})
    assert not result["passed"]
    assert result["mismatches"] == ["adapter_status"]
