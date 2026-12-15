import pytest
from paint_agent.tools.calculations import paint_coverage_calculator as area, estimate_paint_cost as cost
from paint_agent.tools import set_session_value
from types import SimpleNamespace

def test_area():
    assert area(2.5,4,3,2,1)["square_meters"] == 30

@pytest.mark.parametrize("args", [(-2,4,3,0,0),(2.5,1,1,10,10),(2,3,4,-1,0),(2,3,4,0.5,0)])
def test_invalid_area(args):
    with pytest.raises(ValueError): area(*args)

def test_cost():
    assert cost(50,2,10,20) == {"litres":10,"container_count":4,"total_cost":80}

@pytest.mark.parametrize("args", [(1,0,10,20),(1,2,0,20),(1,2,10,-1),(float("nan"),2,10,20)])
def test_invalid_cost(args):
    with pytest.raises(ValueError): cost(*args)

def test_boundary():
    assert cost(25.00001,1,10,20)["container_count"] == 2

def test_state():
    context=SimpleNamespace(state={})
    assert set_session_value(context,"OTHER","x")["status"]=="error"
    assert context.state == {}

def test_atomic_selection():
    from paint_agent.tools import select_paint
    context=SimpleNamespace(state={"SELECTED_PAINT":"old"})
    invalid={"product_id":"new","name":"new","coverage_rate":0,
             "container_litres":2.5,"price":20,"currency":"TEST","source_id":"fixture:new"}
    assert select_paint(context,invalid)["status"]=="error"
    assert context.state == {"SELECTED_PAINT":"old"}
    valid={"product_id":"new","name":"new","coverage_rate":10,
           "container_litres":2.5,"price":20,"currency":"TEST","source_id":"fixture:new"}
    assert select_paint(context,valid)["status"]=="ok"

def test_agent_models():
    from paint_agent.agent import root_agent
    from paint_agent.config import MODEL
    assert root_agent.model == MODEL
    assert root_agent.sub_agents[0].model == MODEL

def test_custom_openings():
    assert area(2,3,4,1,1,2,3)["square_meters"] == 23

def test_zero_area():
    assert cost(0,2,10,20)["container_count"] == 0

def test_missing_state():
    from paint_agent.tools import get_paint_details
    assert get_paint_details(SimpleNamespace(state={}))["status"] == "error"

def test_selection_invalidates_previous_numbers():
    context = SimpleNamespace(state={"SELECTED_PAINT":"old","PRICE":20,"COVERAGE_RATE":10})
    set_session_value(context,"SELECTED_PAINT","new")
    assert context.state["PRICE"] is None

def test_logging_omits_text(caplog):
    import logging
    from paint_agent.callback_logging import log_model_response
    with caplog.at_level(logging.INFO):
        log_model_response(SimpleNamespace(agent_name="test"), SimpleNamespace(text="private content"))
    assert "private content" not in caplog.text
    assert "model_response" in caplog.text

def test_model_registry():
    from google.adk.models.registry import LLMRegistry
    from paint_agent.config import MODEL
    assert LLMRegistry.resolve(MODEL) is not None

def test_model_override(monkeypatch):
    import importlib
    from paint_agent import config
    monkeypatch.setenv("MODEL", "gemini-test-model")
    importlib.reload(config)
    assert config.MODEL == "gemini-test-model"
    monkeypatch.delenv("MODEL")
    importlib.reload(config)
