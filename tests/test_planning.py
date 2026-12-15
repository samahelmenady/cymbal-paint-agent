from types import SimpleNamespace
import pytest
from paint_agent.tools.planning import *

@pytest.mark.parametrize("intent,expected",[("discover","search_agent"),("plan","room_planner_agent"),
    ("revise","room_planner_agent"),("budget","product_selector"),("color","product_selector")])
def test_routes(intent,expected):
    assert route_request(intent)["agent"] == expected

def test_ambiguous():
    assert route_request("unknown")["status"] == "clarify"

def test_multiroom(context):
    save_room(context,"first",4,3,2.5,2,1,2)
    save_room(context,"second",2,2,2.5,0,0,1)
    result=estimate_rooms(context)
    assert result["litres"] == 8
    assert result["total_cost"] == 80

def test_preview(context):
    save_room(context,"first",4,3,2.5,2,1,2)
    assert what_if_coats(context,"first",1)["litres"] == 3
    assert context.state["ROOMS"]["first"]["coats"] == 2

def test_invalid_room_preserves_state(context):
    before=dict(context.state)
    assert save_room(context,"bad",-4,3,2,0,0,2)["status"] == "error"
    assert before == context.state

def test_missing_product():
    assert estimate_rooms(SimpleNamespace(state={}))["status"] == "error"

def products():
    return [{"name":"A","coverage":10,"price":20,"source":"fixture-a","currency":"TEST","colors":["white"]},
            {"name":"B","coverage":10,"price":10,"source":"fixture-b","currency":"TEST","colors":["blue"]}]

def test_comparison():
    assert compare_products(products(),30,2)["products"][0]["name"] == "B"

def test_budget():
    result=optimize_budget(products(),30,2,50)
    assert [p["name"] for p in result["choices"]] == ["B"]

def test_budget_infeasible():
    assert not optimize_budget(products(),30,2,1)["feasible"]

def test_missing_source():
    assert compare_products([{"name":"A"}],30,2)["status"] == "error"

def test_colors():
    assert consult_colors(products(),"BLUE")["choices"][0]["name"] == "B"

def test_unknown_preview(context):
    assert what_if_coats(context,"missing",2)["status"] == "error"

def test_adk_topology():
    from paint_agent.agent import root_agent
    planner=root_agent.sub_agents[0]
    assert planner.name == "room_planner_agent"
    assert planner.sub_agents[0].name == "coverage_calculator_agent"
    assert save_room in planner.tools

def test_adk_tool_execution(context):
    import asyncio
    from google.adk.tools import FunctionTool
    tool=FunctionTool(save_room)
    result=asyncio.run(tool.run_async(args={"name":"ADK room","length":4,"width":3,
        "height":2.5,"windows":2,"doors":1,"coats":2},tool_context=context))
    assert result["status"] == "ok"
    assert estimate_rooms(context)["total_cost"] == 60

@pytest.mark.parametrize("function",[save_room,estimate_rooms,what_if_coats,compare_products,
                                    optimize_budget,consult_colors,route_request])
def test_tool_schema(function):
    from google.adk.tools import FunctionTool
    assert FunctionTool(function)._get_declaration().name == function.__name__
